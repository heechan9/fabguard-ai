import os
import platform
import sys
import unittest
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn

from .experiment import read_bounded

OUT = Path(os.environ.get("SECOM_RESULTS", "results"))


CSV_LIMIT = 1024**2


def table(path):
    return pd.read_csv(BytesIO(read_bounded(path, CSV_LIMIT)))


def check_environment():
    reference = ("linux", "3.12.16", "2.3.5", "2.2.3", "1.8.0")
    actual = (
        sys.platform,
        platform.python_version(),
        np.__version__,
        pd.__version__,
        sklearn.__version__,
    )
    if actual != reference:
        raise RuntimeError(
            "CSV byte verification requires the reference environment "
            f"(OS, Python, NumPy, pandas, scikit-learn) {reference}, found {actual}"
        )


class Evidence(unittest.TestCase):
    def test_legacy(self):
        v = table(Path(__file__).with_name("prior.csv")).merge(
            table(OUT / "models.csv"),
            on=["start", "lag", "model", "replicate"],
            validate="1:1",
        )
        self.assertEqual(len(v), 60)
        self.assertTrue((v.hits_x == v.hits_y).all() and (v.ap_x == v.ap_y).all())

    def test_data(self):
        t = table(OUT / "cohorts.csv")
        self.assertEqual(len(t), 27)
        self.assertEqual(t.eligible.sum(), 22)
        self.assertEqual(t[t.eligible == 0].fail.sum(), 27)
        a = table(OUT / "details.csv")
        self.assertEqual(len(a), 22 * 3 * 41 * 3)
        keys = ["phase", "start", "lag", "seed", "mode", "run"]
        b = a.merge(a[a.policy == "rank"][keys + ["hits"]], on=keys, validate="m:1")
        self.assertTrue((b.hits_x == b.hits_y + b.gained - b.lost).all())
        self.assertEqual(a[a["mode"] == "clean"].moved.max(), 0)
        self.assertLessEqual(a[a.policy == "uncertain"].swaps.max(), 1)
        self.assertTrue(a[a["mode"] == "scatter"]["flags"].eq(0).all())

    def test_pairs(self):
        a = table(OUT / "allocation.csv")
        self.assertEqual(len(a), 30)
        self.assertTrue((a.base + a.gain - a.loss == a.new).all())
        self.assertTrue(
            a.first_budget.between(8, 12).all() and a.wait_hours.gt(0).all()
        )

    def test_details(self):
        a = table(OUT / "fallback.csv")
        self.assertEqual(len(a), 369)
        self.assertEqual(
            a.query("mode=='clean'").groupby("phase").hits.sum().tolist(), [3, 3]
        )

    def test_alignment(self):
        q = table(OUT / "sequential.csv")
        keys = ["start", "lag", "seed"]
        b = q.merge(table(OUT / "allocation.csv"), on=keys, validate="1:1")
        self.assertEqual(len(b), 30)
        self.assertTrue((b.frozen == b.base).all() and (b.delayed == b.new).all())
        self.assertTrue((q.frozen + q.gain - q.loss == q.now).all())
        t = (
            table(OUT / "models.csv")
            .query('model=="RF360"')
            .rename(columns={"replicate": "seed"})
        )
        for j in (0, 100):
            z = q.assign(start=q.start + j).merge(t, on=keys, validate="1:1")
            self.assertEqual(len(z), 30)
            self.assertTrue(
                (z.hits == z["first_hits" if j == 0 else "second_refreshed"]).all()
            )

    def test_all_snapshots(self):
        check_environment()
        expected = {
            "allocation.csv": "ff1a49aaa42ed838fbfbf99cd048c825d630dc2271e02da30f30f56bdb7b9d4b",
            "cohorts.csv": "def2e86c825cc4964c2e56c5fed84fc581f5c1886a1a1fd34e04817587f7bc70",
            "details.csv": "79464dc70f9c3fe2b6502865edf5627bd4a9d1aed8f6025db09c062a417047d2",
            "fallback.csv": "8998aa9ea4d80d6b4cf006df36b13809aa6f95cc4529d7bd23e83b3640e17984",
            "models.csv": "5fb3a4a154bc0ba160c87b16c44fa3d6c19c2af06d37a6377596a2bbdac36d07",
            "prediction.csv": "1ca2f9f35edd46269eae5c854358a1ee63122e1019cef70dd7e36281148b9904",
            "selection.csv": "a7c40918c60d79a43344093311f9fee93b6662013ddce3d4a3c4398a2340ea58",
            "sequential.csv": "89cb9a5fda4eaf264ed2d6f9db0a90844783ea2ac1744063dc87f05b999f3468",
        }
        for name, digest in expected.items():
            with self.subTest(name=name):
                self.assertEqual(
                    sha256(read_bounded(OUT / name, CSV_LIMIT)).hexdigest(), digest
                )


if __name__ == "__main__":
    unittest.main()

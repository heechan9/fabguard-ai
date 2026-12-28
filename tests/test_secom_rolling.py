import os
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd

from fabguard.config import ExperimentConfig
from fabguard.modeling import build_pipeline, candidates
from research.secom_rolling import experiment, replay, verify
from research.secom_rolling.allocation import reallocate
from research.secom_rolling.fallback import score
from research.secom_rolling.replay import (
    available,
    choose,
    delta,
    trainable,
    transform,
)


class Audit(unittest.TestCase):
    def test_gate(self):
        self.assertFalse(trainable([1] * 99))
        self.assertFalse(trainable([0, 1] + [1] * 97))
        self.assertFalse(trainable([1] * 100))
        self.assertTrue(trainable([0, 1] * 50))
        t = pd.Timestamp("2025-01-31")
        a = pd.Series([t - pd.Timedelta(days=i) for i in (31, 30, 29, 0, -1)])
        self.assertEqual(
            available(a, t, 30).tolist(), [True, False, False, False, False]
        )

    def test_ranks(self):
        s = np.ones(100)
        ids = np.arange(100)[::-1]
        u = np.zeros(100)
        self.assertEqual(choose(s, ids, u).tolist(), list(range(99, 89, -1)))
        u[80] = 1
        u[79] = 2
        self.assertEqual(choose(s, ids, u)[-1], 80)
        with self.assertRaises(ValueError):
            choose(s, np.ones(100))
        with self.assertRaises(ValueError):
            choose(s, ids, s * np.nan)
        with self.assertRaises(ValueError):
            choose(s * np.inf, ids)

    def test_switch(self):
        y = np.r_[np.ones(10), np.zeros(90)]
        self.assertEqual(delta(y, range(10), range(1, 11)), (9, 0, 1, 1))

    def test_frozen_pairs(self):
        for j in range(50):
            s = np.random.default_rng(j).integers(0, 100, 200)
            base, new = reallocate(s, np.arange(200))
            self.assertTrue(8 <= sum(int(i < 100) for i in new) <= 12)
            self.assertLessEqual(len(base - new), 2)
            opt = max(
                sum(sorted(s[:100], reverse=True)[:n])
                + sum(sorted(s[100:], reverse=True)[: 20 - n])
                for n in range(8, 13)
            )
            self.assertEqual(s[list(new)].sum(), opt)

    def test_flag(self):
        cfg = ExperimentConfig()
        tr = pd.DataFrame(
            {"x": np.arange(100, dtype=float), "y": np.arange(100, dtype=float) ** 2}
        )
        for missing in (False, True):
            if missing:
                tr.loc[0, "x"] = np.nan
            m = build_pipeline(candidates(cfg)[0], cfg).fit(tr, np.arange(100) % 2)
            test = pd.concat([tr, tr], ignore_index=True)
            test.iloc[:100, 0] = np.nan
            a, n = transform(m, test)
            self.assertEqual(n.tolist(), [int(missing), 0])
            self.assertEqual(int((a[:200] != a[200:]).sum()), 100 if missing else 0)
            self.assertTrue(np.all(a[:100, 0] == tr.x.median()))

    def test_fallback(self):
        train = pd.DataFrame(np.arange(100)[:, None] + np.arange(25))
        test = train.iloc[:2].copy()
        test.iloc[1] = 10000
        s, _ = score(train, test)
        self.assertGreater(s[1], s[0])
        self.assertAlmostEqual(s[0], 1)

    def test_causality(self):
        from research.secom_rolling.experiment import available
        from research.secom_rolling.sequential import sequential

        ids = np.arange(200)
        s = np.linspace(1, 0, 200)
        first = sequential(s[:100], ids[:100])
        s[100:] = np.inf
        self.assertEqual(sequential(s[:100], ids[:100]), first)
        self.assertEqual(len(first), 12)
        s[8:100] = 0.1
        self.assertEqual(len(sequential(s[:100], ids[:100])), 8)
        t = pd.Timestamp("2026-12-28")
        self.assertEqual(
            available(
                pd.Series([t - pd.Timedelta(days=7), t - pd.Timedelta(days=8)]), t, 7
            ).tolist(),
            [False, True],
        )

    def test_start_excludes_labels_and_future_scores(self):
        """Exercise the actual runner, including both fit cutoffs, without SECOM."""
        from unittest.mock import patch

        from research.secom_rolling import sequential as seq

        data = pd.DataFrame(
            {
                "timestamp": pd.date_range("2020-01-01", periods=475, freq="D"),
                "label": np.arange(475) % 2,
                "sample_id": np.arange(475),
                "feature_000": np.arange(475),
            }
        )
        seen = []

        class Probe:
            def set_params(self, **kwargs):
                return self

            def fit(self, x, y):
                seen.append((list(x.index), list(y.index)))
                return self

            def predict_proba(self, x):
                p = x.feature_000.to_numpy() / 1000
                return np.column_stack((1 - p, p))

        with (
            patch.object(seq, "snapshot", return_value=data),
            patch.object(experiment, "build_pipeline", side_effect=lambda *_: Probe()),
        ):
            result = seq.run_pair((None, 275, 7, 0))
            data.loc[375:, "feature_000"] = 0
            data.loc[375:, "label"] = 1
            altered = seq.run_pair((None, 275, 7, 0))
        self.assertEqual(
            seen, [(list(range(n)), list(range(n))) for n in (268, 368, 268, 368)]
        )
        self.assertEqual(result[6:8], altered[6:8])
        self.assertEqual(result[6], 12)
        self.assertNotEqual(result[8], altered[8])

    def test_run_with_early_hold(self):
        from unittest.mock import patch

        from research.secom_rolling import replay

        frame = pd.DataFrame(
            {
                "timestamp": pd.date_range("2020-01-01", periods=375, freq="h"),
                "label": np.arange(375) % 2,
                "sample_id": np.arange(375),
            }
        )
        with patch.object(replay, "snapshot", return_value=frame):
            info, models, rows = replay.task((None, 275, 30))
        self.assertEqual(info, ("early", 275, 30, 0, 0, 50, 0))
        self.assertEqual((models, rows), ([], []))

    def test_input_integrity(self):
        names = {"secom.data", "secom.names", "secom_labels.data"}
        self.assertEqual(set(experiment.OFFICIAL_HASHES), names)
        digests = {name: sha256(name.encode()).hexdigest() for name in names}
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(experiment, "OFFICIAL_HASHES", digests),
        ):
            for bad in sorted(names):
                for name in names:
                    (Path(tmp) / name).write_bytes(
                        b"wrong" if name == bad else name.encode()
                    )
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError) as error:
                        experiment.snapshot(Path(tmp))
                    self.assertEqual(str(error.exception), "source " + bad)

    def test_masks(self):
        from research.secom_rolling.experiment import perturb

        z = pd.DataFrame(np.ones((100, 590)))
        masks = list(perturb(z, 275))
        self.assertEqual(len(masks), 41)
        self.assertTrue(z.notna().all().all())
        self.assertEqual(len({(key, num) for key, num, _ in masks}), 41)
        for kind, _, m in masks[1:]:
            self.assertEqual(m.isna().to_numpy().sum(), 3000)
            if kind == "block":
                self.assertEqual(m.isna().all().sum(), 30)

    def test_shared_forest(self):
        x = pd.DataFrame({"x": np.arange(100)})
        y = pd.Series(np.arange(100) % 2)
        with self.assertRaisesRegex(ValueError, "training alignment"):
            experiment.fit_forest(x, y.iloc[::-1], 0)
        with self.assertRaisesRegex(ValueError, "seed offset"):
            experiment.fit_forest(x, y, 3)
        rf = experiment.fit_forest(x, y, 1).named_steps["model"]
        self.assertEqual(
            (rf.n_estimators, rf.random_state, rf.n_jobs), (360, 20260823, 1)
        )
        self.assertEqual((rf.min_samples_leaf, rf.max_depth), (8, None))

    def test_workers(self):
        with patch.dict(os.environ, clear=False):
            os.environ.pop("WORKERS", None)
            self.assertEqual(replay.worker_count(), 3)
            for raw in ("", "x", "0", "-1"):
                os.environ["WORKERS"] = raw
                with self.assertRaisesRegex(ValueError, "WORKERS"):
                    replay.worker_count()
            for raw, wanted in (("1", 1), ("2", 2), ("3", 3), ("4", 3), ("100", 3)):
                os.environ["WORKERS"] = raw
                self.assertEqual(replay.worker_count(), wanted)

    def test_publish(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table.csv"

            def interrupt(staged, **kwargs):
                staged.write_bytes(b"partial")
                self.assertFalse(path.exists())
                raise OSError("interrupted")

            frame = pd.DataFrame({"hits": [1]})
            with (
                patch.object(frame, "to_csv", side_effect=interrupt),
                self.assertRaisesRegex(OSError, "interrupted"),
            ):
                experiment.publish(frame, path)
            self.assertFalse(path.exists())
            experiment.publish(frame, path)
            with self.assertRaises(FileExistsError):
                experiment.publish(frame * 2, path)
            self.assertEqual(path.read_bytes(), b"hits\n1\n")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_environment_drift(self):
        pinned = {
            "os": "linux",
            "python": "3.12.16",
            "numpy": "2.3.5",
            "pandas": "2.2.3",
            "sklearn": "1.8.0",
        }

        def check(os, python, numpy, pandas, sklearn):
            with patch.multiple(
                verify,
                sys=SimpleNamespace(platform=os),
                platform=SimpleNamespace(python_version=lambda: python),
                np=SimpleNamespace(__version__=numpy),
                pd=SimpleNamespace(__version__=pandas),
                sklearn=SimpleNamespace(__version__=sklearn),
            ):
                verify.check_environment()

        check(**pinned)
        for key in pinned:
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(RuntimeError, "reference environment"),
            ):
                check(**{**pinned, key: "other"})

    def test_read_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_bytes(b"test")
            self.assertEqual(experiment.read_bounded(path, 4), b"test")
            with self.assertRaisesRegex(ValueError, "too large"):
                experiment.read_bounded(path, 3)
            with self.assertRaisesRegex(ValueError, "regular"):
                experiment.read_bounded(path.parent, 4)
            with path.open("wb") as stream:
                stream.truncate(verify.CSV_LIMIT + 1)
            with self.assertRaisesRegex(ValueError, "too large"):
                verify.table(path)

    @unittest.skipUnless(os.name == "posix", "POSIX file types")
    def test_reject_links_and_pipes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data"
            path.write_bytes(b"test")
            link = path.with_name("link")
            link.symlink_to(path)
            pipe = path.with_name("pipe")
            os.mkfifo(pipe)
            for target in (pipe, link):
                with self.assertRaisesRegex(ValueError, "regular"):
                    experiment.read_bounded(target, 4)

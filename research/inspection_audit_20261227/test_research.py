import json
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

from maps import rank, unrestricted, held_out
from replay import available, summarize

HERE = Path(__file__).parent


class ResearchChecks(unittest.TestCase):
    def test_label_at_cutoff_excluded(self):
        df = pd.DataFrame({"timestamp": pd.date_range("2020-01-01", periods=3)})
        self.assertEqual(available(df, pd.Timestamp("2020-01-09"), 7).tolist(), [True, False, False])

    def test_tie_and_swap(self):
        batch = pd.DataFrame({"sample_id": ["b", "a"], "label": [1, 0]})
        row = summarize(batch, np.array([1., 1.]), np.array([1., 0.]), 1)
        self.assertEqual((row["rf"], row["blend"], row["gained"], row["lost"]), (0, 1, 1, 0))

    def test_same_lot(self):
        groups = {held_out("lot" + str(i)) for i in range(1, 51)}
        self.assertEqual(groups, {True, False})

    def test_spread_and_missing_bounds(self):
        df = pd.DataFrame(dict(lot=["A", "A"]+["B"]*18, wafer=[1, 2]+list(range(1, 19)),
                               rate=np.arange(20, 0, -1)/20, pattern=["", "", "Loc"]+["none"]*17))
        self.assertEqual(rank(df, 2, True).index.tolist(), [0, 2])
        stats = unrestricted(df)
        self.assertEqual((stats["lower"], stats["upper"]), (0, 1))

    def test_all_windows_paired(self):
        rows = pd.read_csv(HERE / "windows.csv")
        self.assertEqual(len(rows), 24)
        self.assertTrue((rows.rf + rows.gained == rows.blend + rows.lost).all())
        groups = rows.groupby(["lag_days", "mask_pct"])
        self.assertEqual(len(groups), 6)
        for _, block in groups:
            self.assertEqual(block.start.tolist(), [775, 875, 975, 1075])
            self.assertEqual((block.budget.sum(), block.fail.sum()), (40, 13))

    def test_lot_counts(self):
        s = json.loads((HERE / "lot_results.json").read_text())
        self.assertEqual(s["reserved_lots"] + s["eval_lots"], s["lots"])
        self.assertEqual(s["eval_labeled"] - s["repeated_removed"], s["eligible"])
        self.assertEqual(s["eligible"] // 10, s["budget"])
        for key in ["rate", "spread", "pool"]:
            self.assertEqual(sum(s[key]["by_pattern"].values()), s[key]["hits"])


if __name__ == "__main__":
    unittest.main()

import hashlib
import json
import tempfile
from unittest.mock import patch
import maps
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

    def test_blend_tie(self):
        batch = pd.DataFrame({"sample_id": ["b", "a"], "label": [1, 0]})
        row = summarize(batch, np.array([1., 0.]), np.array([0., 1.]), 1)
        self.assertEqual((row["rf"], row["blend"], row["lost"]), (1, 0, 1))

    def test_same_lot(self):
        keys = ["lot2", "lot1", "lot2", "lot3", "lot1"]
        self.assertEqual(list(map(held_out, keys)), [True, False, True, True, False])

    def test_reader_to_audit(self):
        # Tiny stream of the pinned layout's data opcodes, never executable.
        def field(blob):
            return b"U" + bytes([len(blob)]) + blob

        n = 20
        raw = bytearray(589)
        raw.extend(np.array([20]*n + list(range(1, 11))*2, dtype="<f8").tobytes())
        offset = len(raw)
        for i in range(n):
            raw.extend(b"\x88" + field(bytes([2])*(n-i) + bytes([1])*i))
        for lot in ["lot2"]*10 + ["lot3"]*10:
            raw.extend(field(lot.encode("utf-32-le")))
        for tag in ["Test"]*n + ["none"]*10 + ["Loc"]*10:
            raw.extend(b"\x89" + field(tag.encode("utf-32-le")))
        raw.extend(b".")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.bin"
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                maps.extract(path)
            with patch.multiple(maps, EXPECTED=hashlib.sha256(raw).hexdigest(),
                                N=n, LOT_COUNT=2, LABELED=n, NEGATIVES=10, MAP_OFFSET=offset):
                frame = maps.extract(path)
                self.assertEqual(frame.rate.iloc[10], 0.5)
                result = maps.audit(frame)
                self.assertEqual((result["rate"]["hits"], result["spread"]["hits"]), (0, 1))
                self.assertEqual(result["all_maps_sensitivity"]["lower"], 1)
                frame.loc[1, "wafer"] = 1
                with self.assertRaises(ValueError):
                    maps.audit(frame)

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
        expected = [
            ["0000", "0000", "1100", "1100", "0000", "0000"],
            ["1111", "2121", "1100", "1100", "0101", "1100"],
            ["0000", "0000", "0000", "0000", "1010", "1010"],
            ["0000", "0000", "2110", "1010", "0000", "0000"]]
        ordered = rows.sort_values(["start", "lag_days", "mask_pct"])
        codes = ordered[["rf", "blend", "lost", "gained"]].astype(str).agg("".join, axis=1)
        self.assertEqual(codes.tolist(), sum(expected, []))
        groups = rows.groupby(["lag_days", "mask_pct"])
        self.assertEqual(len(groups), 6)
        for _, block in groups:
            self.assertEqual(block.start.tolist(), [775, 875, 975, 1075])
            self.assertEqual((block.budget.sum(), block.fail.sum()), (40, 13))

    def test_stress(self):
        runs = pd.read_csv(HERE / "mask_runs.csv")
        self.assertEqual(len(runs), 60)
        self.assertTrue((runs.rf + runs.gained == runs.blend + runs.lost).all())
        for lag, values in [(0, (5, 3, 12)), (7, (0, 1, 19)), (30, (4, 9, 7))]:
            part = runs[runs.lag_days == lag]
            self.assertEqual(part.mask_run.tolist(), list(range(20)))
            change = part.blend - part.rf
            self.assertEqual(((change > 0).sum(), (change == 0).sum(), (change < 0).sum()), values)

    def test_lot_counts(self):
        s = json.loads((HERE / "lot_results.json").read_text())
        self.assertEqual(s["reserved_lots"] + s["eval_lots"], s["lots"])
        self.assertEqual(s["eval_labeled"] - s["repeated_removed"], s["eligible"])
        self.assertEqual(s["eligible"] // 10, s["budget"])
        self.assertEqual([s[name]["hits"] for name in ("pool", "rate", "spread")],
                         [4556, 1436, 1681])
        self.assertEqual((s["lots_losing"], s["worst"], s["budget"]), (156, -18, 3263))
        for name, limits in [("all_labels_sensitivity", (-7873, 7379)),
                             ("all_maps_sensitivity", (-10471, 9913))]:
            row = s[name]
            self.assertEqual((row["lower"], row["upper"]), limits)
            self.assertEqual(row["rate_unknown"] - row["both_unknown"], row["rate_only_unknown"])
            self.assertEqual(row["spread_unknown"] - row["both_unknown"], row["spread_only_unknown"])
        for key in ["rate", "spread", "pool"]:
            self.assertEqual(sum(s[key]["by_pattern"].values()), s[key]["hits"])


if __name__ == "__main__":
    unittest.main()

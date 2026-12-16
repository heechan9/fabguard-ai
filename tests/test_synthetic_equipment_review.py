"""Public examples only. No runtime imports or benchmark speed thresholds."""
import importlib.util
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from tempfile import TemporaryDirectory


spec = importlib.util.spec_from_file_location(
    "synthetic_equipment_review",
    Path(__file__).resolve().parents[1] / "scripts" / "synthetic_equipment_review.py",
)
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.plan = demo.Window("tool-1", 10, 20, 5)
        self.approved = replace(self.plan, known_at=10)

    def test_half_open_interval(self):
        for now, expected in ((9, "ALERT"), (10, "PLANNED_STOP"),
                              (19, "PLANNED_STOP"), (20, "ALERT")):
            self.assertEqual(demo.gap_review("tool-1", now, self.plan, self.approved), expected)

    def test_neither_source_can_suppress_alone(self):
        for missing in (None, {}, replace(self.plan, known_at=16)):
            with self.subTest(missing=missing):
                self.assertEqual(demo.gap_review("tool-1", 15, self.plan, missing), "ALERT")
                self.assertEqual(demo.gap_review("tool-1", 15, missing, self.approved), "ALERT")

    def test_overlap_alone_is_insufficient(self):
        for change in ({"start": 11}, {"end": 21}, {"asset": "tool-2"}):
            self.assertEqual(demo.gap_review("tool-1", 15, self.plan,
                                             replace(self.approved, **change)), "ALERT")

    def test_invalid_times(self):
        for w in (demo.Window("x", 20, 10, 1), demo.Window("x", 1, 20, True),
                  demo.Window("x", 1.0, 20, 1)):
            self.assertEqual(demo.gap_review("x", 15, w, w), "ALERT")
        self.assertEqual(demo.gap_review("tool-1", 15.0, self.plan, self.approved), "ALERT")


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.study = demo.Study()
        self.first = self.study.observe("x", 10, 1)

    def test_duplicate_does_not_issue_another_receipt(self):
        self.assertIs(self.study.observe("x", 10, 1), self.first)
        self.assertEqual(self.study.observe("x", 11, 1).number, 2)

    def test_late_dispute_is_local_and_preserves_original(self):
        other_time = self.study.observe("x", 11, 1)
        other_asset = self.study.observe("y", 10, 1)
        disputed = self.study.observe("x", 10, 2)
        self.assertEqual(self.first.original, "RECORDED")
        self.assertEqual(disputed.original, "HOLD")
        with self.assertRaises(FrozenInstanceError):
            self.first.original = "HOLD"
        for item in (self.first, disputed, self.study.observe("x", 10, 1)):
            self.assertEqual(self.study.review(item), ("HOLD", "CONFLICT"))
        for item in (other_time, other_asset):
            self.assertEqual(self.study.review(item), ("CURRENT", "MATCH"))

    def test_return_to_same_model_rejects_old_receipt(self):
        self.assertEqual(self.study.review(self.first), ("CURRENT", "MATCH"))
        for model in ("B", "A"):
            self.study.activate(model)
            for _ in range(2):
                self.assertEqual(self.study.review(self.first), ("HOLD", "STALE"))
        replay = self.study.observe("x", 10, 1)
        self.assertEqual(self.study.review(replay), ("HOLD", "STALE"))
        new = self.study.observe("x", 12, 1)
        self.assertEqual(new.generation, 3)
        self.assertEqual(self.study.review(new), ("CURRENT", "MATCH"))

    def test_same_name_reactivation_is_a_new_generation(self):
        self.study.activate("A")
        self.assertEqual(self.study.review(self.first), ("HOLD", "STALE"))

    def test_equal_looking_foreign_receipt_cannot_be_used(self):
        foreign = demo.Study().observe("x", 10, 1)
        self.assertEqual(foreign, self.first)
        for item in (None, foreign, replace(self.first, value=8)):
            self.assertEqual(self.study.review(item), ("HOLD", "UNKNOWN"))

    def test_invalid_data_cannot_change_the_current_record(self):
        for value in (True, 1.0, None):
            with self.assertRaises(ValueError):
                self.study.observe("x", 10, value)
        with self.assertRaises(ValueError):
            self.study.activate("")
        self.assertEqual(self.study.review(self.first), ("CURRENT", "MATCH"))


class HistoryTests(unittest.TestCase):
    def test_latest_by_time_then_sequence_and_not_arrival(self):
        rows = [(i, i, 3, i) for i in range(8)] + [(8, 0, 3, 0), (9, 0, 1, 7)]
        expected = [(3, 8, 0)] + [(3, i, i) for i in range(1, 8)]
        self.assertEqual(demo.newest(rows), expected)
        with TemporaryDirectory() as folder:
            for indexed in (False, True):
                demo.measure(Path(folder) / f"{indexed}.db", rows, indexed, expected)

    def test_detects_incorrect_reference(self):
        with TemporaryDirectory() as folder, self.assertRaisesRegex(RuntimeError, "latest-row"):
            demo.measure(Path(folder) / "test.db", demo.trace(32), True, [])

    def test_fixed_inputs_and_two_layouts(self):
        result = demo.compare(512)
        self.assertEqual(result["input_sha256"],
                         "b88d316ff328d513e71e183dd479c92727b3e3d1fd2a4d5ea4cffb238ea53086")
        for kind in ("plain", "indexed"):
            self.assertGreater(result[kind]["bytes"], 0)
            self.assertGreaterEqual(result[kind]["median_8_reads_us"], 0)

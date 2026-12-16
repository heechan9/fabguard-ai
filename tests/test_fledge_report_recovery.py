"""Public, synthetic failure cases for the JSON journal. No OS lock emulation."""
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fabguard.integrations.fledge_operations import JsonStateStore, StateStoreError


FILES = ("report.json", "dead_letters.json", "alerts.json")


def snapshot(root):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.iterdir() if p.is_file()}


def read_bundle(store):
    """Example cooperating reader. Never combine files while delivery is pending."""
    root = store.path.parent
    try:
        with store.exclusive():
            if store.pending_path.exists():
                return None
            report, rejected, alerts = [
                json.loads((root / name).read_text(encoding="utf-8")) for name in FILES
            ]
            if (not isinstance(report, dict)
                    or not isinstance(report.get("accepted"), list)
                    or not isinstance(rejected, list) or not isinstance(alerts, list)
                    or report.get("dead_letters") != rejected or report.get("alerts") != alerts):
                return None
            return report
    except (OSError, StateStoreError, ValueError):
        return None


def example(tag, minute):
    sample = f"sample-{tag}"
    stamp = f"2025-01-01T00:{minute:02d}:00+00:00"
    report = {
        "accepted": [{"sample_id": sample}],
        "dead_letters": [{"reason": f"rejected-{tag}"}],
        "alerts": [{"type": f"alert-{tag}"}],
    }
    return {sample: stamp}, report


class ReportRecoveryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = JsonStateStore(self.root / "state.json")
        old, self.first = example("a", 1)
        new, self.second = example("b", 2)
        self.before = {"seen": old}
        self.after = {"seen": {**old, **new}}
        with self.store.exclusive():
            self.store.commit_report(self.before, self.first)

    def check_failure(self, target):
        original = snapshot(self.root)
        replace = os.replace

        def fail_at_destination(src, dst):
            if dst == self.root / target:
                self.assertEqual(src, self.root / (target + ".tmp"))
                raise PermissionError("synthetic replacement failure")
            replace(src, dst)

        with patch("os.replace", side_effect=fail_at_destination):
            with self.assertRaisesRegex(PermissionError, "synthetic replacement"):
                with self.store.exclusive():
                    self.store.commit_report(self.after, self.second)

        restarted = JsonStateStore(self.store.path)
        self.assertEqual(restarted.load(), self.before)
        self.assertTrue(restarted.pending_path.exists())
        self.assertIsNone(read_bundle(restarted))
        failed = snapshot(self.root)
        # Verify which writes actually succeeded. The directory can contain mixed files.
        order = (*FILES, "state.json")
        for i, name in enumerate(order):
            self.assertEqual(failed[name] != original[name], i < order.index(target), name)

        with self.assertRaises(StateStoreError):
            with restarted.exclusive():
                restarted.commit_report(self.before, self.first)
        self.assertEqual(snapshot(self.root), failed)

        self.assertEqual(restarted.recover_pending(), self.second)
        self.assertFalse(restarted.pending_path.exists())
        self.assertEqual(read_bundle(restarted), self.second)
        self.assertEqual(restarted.load(), self.after)
        recovered = snapshot(self.root)
        self.assertEqual(set(recovered), set(order))
        self.assertIsNone(JsonStateStore(self.store.path).recover_pending())
        self.assertEqual(snapshot(self.root), recovered)

    def test_before_first_report_file(self):
        self.check_failure("report.json")

    def test_after_first_report_file(self):
        self.check_failure("dead_letters.json")

    def test_after_second_report_file(self):
        self.check_failure("alerts.json")

    def test_before_state_commit(self):
        self.check_failure("state.json")

    def test_reader_holds_on_mismatched_alerts(self):
        self.assertEqual(read_bundle(self.store), self.first)
        (self.root / "alerts.json").write_text("[]", encoding="utf-8")
        self.assertIsNone(read_bundle(self.store))

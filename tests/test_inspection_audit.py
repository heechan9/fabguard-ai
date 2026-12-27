"""Run the offline fixture checks in CI, without requiring either raw dataset."""
from pathlib import Path
import os
import subprocess
import sys
import unittest


class InspectionAuditTests(unittest.TestCase):
    def test_public_fixtures(self):
        root = Path(__file__).resolve().parents[1]
        script = root / "research" / "inspection_audit_20261227" / "test_research.py"
        result = subprocess.run(
            [sys.executable, str(script), "-v"],
            cwd=root, env={**os.environ, "PYTHONPATH": str(root / "src")},
            capture_output=True, text=True, timeout=90, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("test_reader_to_audit", result.stderr)
        self.assertIn("test_generated_replay", result.stderr)
        self.assertNotIn("skipped=", result.stderr)

"""Run the isolated development study's synthetic checks without importing its settings."""

import subprocess
import sys
import unittest
from pathlib import Path


class DevelopmentDiagnosticsTest(unittest.TestCase):
    def test_synthetic_contracts(self):
        folder = Path(__file__).resolve().parents[1] / "research" / "secom_diagnostics"
        subprocess.run(
            [sys.executable, "-B", "checks.py", "synthetic"],
            cwd=folder,
            check=True,
            timeout=120,
        )

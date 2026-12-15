"""Keep the default CI jobs free of persisted GitHub credentials."""
import unittest
from pathlib import Path

import yaml

from tests.test_korean_font_setup import StrictWorkflowLoader


class CheckoutSecurityTest(unittest.TestCase):
    def test_ci_checkouts_disable_credential_persistence(self):
        path = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
        workflow = yaml.load(path.read_text(encoding="utf-8"), Loader=StrictWorkflowLoader)
        for name in ("test", "robot-extra"):
            with self.subTest(job=name):
                steps = workflow["jobs"][name]["steps"]
                checkouts = [step for step in steps if step.get("uses", "").startswith("actions/checkout@")]
                self.assertTrue(checkouts)
                for checkout in checkouts:
                    self.assertIs(checkout["with"]["persist-credentials"], False)

"""Invented inputs for the paired inspection checks."""

import unittest
from dataclasses import replace
from unittest.mock import patch

from research import synthetic_model_comparison as module

from research.synthetic_model_comparison import Comparison, Run, compare


class TestComparison(unittest.TestCase):
    def setUp(self):
        self.x = ("dawn", "amber")
        self.y = ("dawn", "blue")
        self.z = ("noon", "amber")
        self.old = Run("toy", dict(a=2, b=2, c=9, d=1, e=8), ("b", "c", "e"))
        self.new = Run("toy", dict(a=4, b=1, c=0, d=1, e=0), ("d", "c", "a"))
        self.args = dict(
            membership=dict(a=self.x, b=self.x, c=self.y, d=self.z, e=self.z),
            ties=dict(a="k", b="h", c="m", d="p", e="r"),
            quotas={self.x: 1, self.y: 1, self.z: 1},
            budget=3, fingerprint="toy", baseline=self.old,
            candidate=self.new,
            labels=dict(a=1, b=0, c=0, d=1, e=1),
        )

    def test_two_rounds_count_one_lot(self):
        self.assertEqual(compare(**self.args), Comparison(1, 2, 2, 1, 1, 1, 0, 0, 0, 0))

    def test_exchange_lots_with_no_net_gain(self):
        args = dict(self.args, labels=dict(a=1, b=0, c=0, d=0, e=1))
        args["membership"] = dict(args["membership"], d=("noon", "lime"), e=("noon", "lime"))
        args["quotas"] = {self.x: 1, self.y: 1, ("noon", "lime"): 1}
        self.assertEqual(compare(**args), Comparison(1, 1, 1, 1, 1, 1, 1, 1, 0, 0))

    def test_no_positives(self):
        self.assertEqual(compare(**dict(self.args, labels=dict.fromkeys("abcde", 0))),
                         Comparison(0, 0, 0, 0, 0, 0, 0, 0, 0, 0))

    def test_tie_and_only_positive_missed(self):
        args = dict(self.args, candidate=self.old, labels=dict.fromkeys("abcde", 0))
        args["labels"]["a"] = 1
        self.assertEqual(compare(**args), Comparison(0, 0, 0, 0, 0, 0, 0, 0, 1, 1))
        args["baseline"] = replace(self.old, picks=("a", "c", "e"))
        with self.assertRaises(ValueError):
            compare(**args)

    def test_unselected_positive_in_a_detected_lot(self):
        args = dict(self.args, candidate=self.old)
        result = compare(**args)
        self.assertEqual(result.missed_both, 2)
        self.assertEqual(result.missed_lots_both, 0)
        self.assertEqual(result.baseline_hits + result.gained + result.missed_both,
                         sum(args["labels"].values()))

    def test_shared_misses_with_different_picks(self):
        args = dict(self.args, labels=dict(self.args["labels"], f=1, g=1),
                    membership=dict(self.args["membership"], f=self.y, g=self.y),
                    ties=dict(self.args["ties"], f="s", g="t"),
                    baseline=replace(self.old, tiers=dict(self.old.tiers, f=1, g=1)),
                    candidate=replace(self.new, tiers=dict(self.new.tiers, f=-2, g=-1)))
        self.assertEqual(compare(**args), Comparison(1, 2, 2, 1, 1, 1, 0, 0, 2, 1))

    def test_validation_uses_local_copies(self):
        original = module._plan

        def mutate_after_copy(*args):
            for key in ("membership", "ties", "quotas", "labels"):
                self.args[key].clear()
            self.old.tiers.clear()
            self.new.tiers.clear()
            return original(*args)

        with patch.object(module, "_plan", side_effect=mutate_after_copy):
            result = compare(**self.args)
        self.assertEqual(result, Comparison(1, 2, 2, 1, 1, 1, 0, 0, 0, 0))

    def test_reject_malformed_inputs(self):
        for change in [
            dict(baseline=None), dict(labels=[]),
            dict(candidate=replace(self.new, tiers=None)),
            dict(fingerprint="other"), dict(fingerprint=" "),
            dict(baseline=replace(self.old, fingerprint="different")),
            dict(candidate=replace(self.new, fingerprint="different")),
            dict(candidate=replace(self.new, picks=("d", "e", "a"))),
            dict(candidate=replace(self.new, picks=("a", "a", "c"))),
            dict(candidate=replace(self.new, picks=("d", "c", "b"))),
            dict(candidate=replace(self.new, picks=("d", "c", "a", "a"))),
            dict(candidate=replace(self.new, tiers=dict(a=1))),
            dict(candidate=replace(self.new, tiers=dict(self.new.tiers, a=True))),
            dict(candidate=replace(self.new, tiers=dict(self.new.tiers, a=float("nan")))),
            dict(budget=True), dict(budget=2), dict(budget=6),
            dict(quotas={self.x: 1, self.y: 2, self.z: 1}, budget=4),
            dict(quotas={self.x: 1, self.y: 0, self.z: 2}),
            dict(quotas={self.x: 1, self.z: 2}),
            dict(quotas={self.x: 1, self.y: True, self.z: 1}),
            dict(membership=dict(self.args["membership"], a=("dawn", ""))),
            dict(membership={}), dict(ties=dict(self.args["ties"], b="k")),
            dict(ties=dict(self.args["ties"], a="")), dict(ties=dict(a="z")),
            dict(labels=dict(a=1)), dict(labels=dict(self.args["labels"], a=True)),
            dict(labels=dict(self.args["labels"], c=2)),
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(**dict(self.args, **change))


if __name__ == "__main__":
    unittest.main()

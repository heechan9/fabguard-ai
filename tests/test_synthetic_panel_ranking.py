"""Invented cases for paired, quota-constrained inspection checks."""

import unittest
from fractions import Fraction
from itertools import product

from research.synthetic_panel_ranking import (
    Pairs,
    center_by_pool,
    pair_counts,
    verify_budgets,
)


class PanelRankingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            ("a", "sun", "red", "alpha"), ("b", "sun", "red", "alpha"),
            ("c", "sun", "blue", "alpha"), ("d", "sun", "blue", "alpha"),
            ("e", "moon", "red", "alpha"), ("f", "moon", "red", "alpha"),
        ]
        self.values = dict(a=1, b=4, c=8, d=8, e=36, f=32)
        self.labels = dict(a=1, b=0, c=1, d=0, e=1, f=0)
        self.plan = {("sun", "red"): 1, ("sun", "blue"): 1, ("moon", "red"): 1}

    def test_local_median_and_permutation(self):
        expected = dict(a=Fraction(-3, 2), b=Fraction(3, 2), c=0, d=0, e=2, f=-2)
        self.assertEqual(center_by_pool(self.rows[::-1], self.values), expected)
        shifted = dict(self.values, e=-10, f=-14)
        self.assertEqual(center_by_pool(self.rows, shifted), expected)
        self.assertEqual(center_by_pool(self.rows[:1], {"a": 1.5}), {"a": 0})

    def test_even_median_near_float_limit(self):
        values = {"a": 1e308, "b": 1e308}
        self.assertEqual(center_by_pool(self.rows[:2], values), {"a": 0, "b": 0})

    def test_eligible_pairs_only(self):
        same, other = pair_counts(self.rows, self.labels, self.values)
        self.assertEqual((same, other), (Pairs(3, 3), Pairs(2, 2)))
        self.assertEqual(same.rate, Fraction(1, 2))
        self.assertEqual(pair_counts(self.rows[::-1], self.labels, self.values), (same, other))

    def test_high_cross_lot_rate_can_hide_low_local_rate(self):
        rows = self.rows[:4] + [
            ("g", "sun", "blue", "alpha"), ("h", "sun", "red", "alpha")
        ]
        y = dict(a=1, b=0, c=1, d=0, g=1, h=0)
        t = dict(a=0, b=1, c=7, d=8, g=6, h=2)
        same, other = pair_counts(rows, y, t)
        self.assertEqual((same.rate, other.rate), (0, Fraction(4, 5)))

    def test_pair_partition_all_label_patterns(self):
        for flags in product((0, 1), repeat=len(self.rows)):
            y = dict(zip("abcdef", flags))
            a, b = pair_counts(self.rows, y, self.values)
            x, z = sum(flags[:4]), sum(flags[4:])
            self.assertEqual(a.count + b.count, x * (4 - x) + z * (2 - z))
            rev = pair_counts(self.rows, y, {i: -s for i, s in self.values.items()})
            for result, inverted in zip((a, b), rev):
                self.assertEqual(result.twice_wins + inverted.twice_wins, 2 * result.count)
                self.assertEqual(result.rate is None, result.count == 0)

    def test_mixed_split_is_rejected_before_any_calculation(self):
        mixed = self.rows.copy()
        mixed[1] = ("b", "sun", "red", "beta")
        for rows in (mixed, mixed[::-1]):
            with self.assertRaisesRegex(ValueError, "mixed evaluation splits"):
                center_by_pool(rows, self.values)
            with self.assertRaisesRegex(ValueError, "mixed evaluation splits"):
                pair_counts(rows, self.labels, self.values)
            with self.assertRaisesRegex(ValueError, "mixed evaluation splits"):
                verify_budgets(rows, self.plan, 3, ("a", "d", "f"), ("b", "c", "e"))
        beta = [(i, r, lot, "beta") for i, r, lot, _ in self.rows]
        self.assertEqual(pair_counts(beta, self.labels, self.values),
                         pair_counts(self.rows, self.labels, self.values))

    def test_missing_or_blank_split(self):
        for row in [("a", "sun", "red"), ("a", "sun", "red", " ")]:
            with self.assertRaises(ValueError):
                center_by_pool([row], {"a": 1})

    def test_same_round_totals_can_hide_a_lot_swap(self):
        valid, skewed = ("a", "c", "e"), ("a", "b", "e")
        for old, new in [(valid, skewed), (skewed, valid), (skewed, skewed)]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                verify_budgets(self.rows, self.plan, 3, old, new)

    def test_equal_budget_can_hide_a_round_swap(self):
        verify_budgets(self.rows, self.plan, 3, ("a", "d", "e"), ("b", "c", "f"))
        for picks in [("a", "b", "c"), ("c", "e", "f"), ("a", "c", "a"),
                      ("a", "d", "other"), ("c", "f"), "acf"]:
            for old, new in [(picks, ("a", "c", "f")), (("a", "c", "f"), picks)]:
                with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                    verify_budgets(self.rows, self.plan, 3, old, new)

    def test_zero_quota_with_correct_total_and_matching_selections(self):
        # Both selections follow the plan, but one lot receives no inspections.
        plan = {("sun", "red"): 0, ("sun", "blue"): 2, ("moon", "red"): 1}
        with self.assertRaisesRegex(ValueError, "infeasible quota"):
            verify_budgets(self.rows, plan, 3, ("c", "d", "e"), ("c", "d", "f"))

    def test_invalid_plans(self):
        for quota in (True, 3):
            plan = self.plan.copy()
            plan[("sun", "red")] = quota
            with self.subTest(quota=quota), self.assertRaisesRegex(ValueError, "infeasible quota"):
                verify_budgets(self.rows, plan, sum(plan.values()), ("a", "d", "f"), ("b", "c", "e"))
        wrong = self.plan.copy()
        wrong[("other", "blue")] = wrong.pop(("sun", "blue"))
        with self.assertRaisesRegex(ValueError, "every round and lot needs a quota"):
            verify_budgets(self.rows, wrong, 3, ("a", "d", "f"), ("b", "c", "e"))
        with self.assertRaisesRegex(ValueError, "incorrect total budget"):
            verify_budgets(self.rows, self.plan, 4, ("a", "d", "f"), ("b", "c", "e"))

    def test_reject_bad_data(self):
        for value in [True, float("nan"), float("inf"), "1", None]:
            with self.assertRaises(ValueError):
                center_by_pool(self.rows, dict(self.values, f=value))
        for rows in [[], self.rows + [self.rows[0]], [("a", "p", " ", "alpha")]]:
            with self.assertRaises(ValueError):
                center_by_pool(rows, self.values)
        for bad in [dict(self.labels, g=0), {"a": 1}, dict(self.labels, a=True),
                    dict(self.labels, a=2)]:
            with self.assertRaises(ValueError):
                pair_counts(self.rows, bad, self.values)
        with self.assertRaises(ValueError):
            pair_counts(self.rows, self.labels, dict(self.values, d=0.5))


if __name__ == "__main__":
    unittest.main()

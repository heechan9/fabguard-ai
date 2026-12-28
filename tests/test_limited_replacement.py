"""Synthetic examples for the membership bound. No data files required."""

import unittest
from itertools import combinations, permutations

from research.limited_replacement import limited_selection


class LimitedReplacementTests(unittest.TestCase):
    def test_preserves_shared_tail_and_orders_additions(self):
        result = limited_selection(
            iter([11, 12, 13, 14, 15, 16, 17, 18]),
            iter([18, 16, 17, 14, 12, 15, 13, 11]),
            budget=4,
            max_changes=2,
        )
        self.assertEqual(result, (11, 14, 18, 16))

    def test_one_change_can_lose_one_positive(self):
        original = (1, 2, 3, 4)
        changed = limited_selection(original, (3, 1, 2, 4), budget=2, max_changes=1)
        self.assertEqual(changed, (1, 3))
        positives = {2}
        self.assertEqual(len(positives.intersection(original[:2])), 1)
        self.assertEqual(len(positives.intersection(changed)), 0)

    def test_empty_and_full_lists(self):
        self.assertEqual(limited_selection([], [], budget=0, max_changes=0), ())
        self.assertEqual(
            limited_selection([4, 9], [9, 4], budget=2, max_changes=2), (4, 9)
        )

    def test_bad_counts(self):
        for budget, limit in [
            (True, 1),
            (1, False),
            (1.0, 0),
            (-1, 0),
            (3, 1),
            (1, -1),
            (1, 2),
            (1, 0.5),
        ]:
            with (
                self.subTest(budget=budget, limit=limit),
                self.assertRaises(ValueError),
            ):
                limited_selection([4, 9], [9, 4], budget=budget, max_changes=limit)

    def test_validation_includes_the_unselected_suffix(self):
        for bad in [(1, 1), (1, 2, 2), (1, 3), (1,), (1, 2.0), (True, 2)]:
            for left, right in [(bad, (1, 2)), ((1, 2), bad)]:
                with (
                    self.subTest(left=left, right=right),
                    self.assertRaises(ValueError),
                ):
                    limited_selection(left, right, budget=1, max_changes=0)

    def test_all_relative_orders_budgets_limits_and_label_sets(self):
        base = (2, 7, 1, 5)
        labels = [set(c) for n in range(5) for c in combinations(base, n)]
        for prop in permutations(base):
            for k in range(5):
                before, wanted = set(base[:k]), set(prop[:k])
                for limit in range(k + 1):
                    result = limited_selection(base, prop, budget=k, max_changes=limit)
                    actual = set(result)
                    n = min(limit, len(wanted - before))
                    self.assertEqual(len(result), k)
                    self.assertEqual(len(actual), k)
                    self.assertTrue((before & wanted) <= actual <= (before | wanted))
                    self.assertEqual(len(actual - before), n)
                    self.assertEqual(len(before - actual), n)
                    self.assertEqual(
                        list(result[k - n :]),
                        [x for x in prop[:k] if x not in before][:n],
                    )
                    self.assertEqual(
                        result[: k - n], tuple(x for x in base[:k] if x in actual)
                    )
                    keep = [x for x in base[:k] if x not in wanted]
                    self.assertEqual(
                        [x for x in result if x not in wanted], keep[: len(keep) - n]
                    )
                    for positives in labels:
                        delta = len(actual & positives) - len(before & positives)
                        self.assertLessEqual(abs(delta), n)

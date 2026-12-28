"""Synthetic contract tests. Run python -m unittest discover -s tests -p test_inspection_feedback.py."""

import unittest
from dataclasses import replace
from itertools import combinations, permutations, product

from research.inspection_feedback.policy import Item, Plan, Report


class TestFeedback(unittest.TestCase):
    def setUp(self):
        # Ranking is 1a, 2a, 3b, 4c, 5a, 6b, 7c, 8d, 9d.
        items = tuple(Item(i, g, 0.5) for i, g in enumerate("aabcabcdd", 1))
        self.plan = Plan("demo", items[::-1], 6, 3, 10)
        self.results = tuple(Report("demo", i, 9, i != 1) for i in (1, 3, 4))

    def test_ties_and_order_with_two_positive_groups(self):
        for seq in permutations(self.results):
            d = self.plan.decide(seq)
            self.assertTrue(d.complete)
            self.assertEqual(d.first, (1, 3, 4))
            self.assertEqual(d.second, (6, 7, 2))
        self.assertEqual(self.plan.decide(()).second, (2, 5, 6))
        self.assertEqual(
            self.plan.decide(
                tuple(replace(x, failed=False) for x in self.results)
            ).second,
            (2, 5, 6),
        )

    def test_scores_before_keys(self):
        plan = replace(
            self.plan,
            items=tuple(
                replace(x, score=0.9) if x.key in (9, 8) else x for x in self.plan.items
            ),
        )
        self.assertEqual(plan.first_round(), (8, 1, 3))
        self.assertEqual(plan.decide(()).second, (9, 2, 4))

    def test_missing_or_late_has_no_influence(self):
        expected = self.plan.decide(())
        self.assertFalse(expected.complete)
        for missing in range(3):
            for labels in product((False, True), repeat=3):
                reports = tuple(
                    replace(x, failed=y) for x, y in zip(self.results, labels)
                )
                rest = reports[:missing] + reports[missing + 1 :]
                self.assertEqual(self.plan.decide(rest), expected)
                for when in (10, 11):
                    self.assertEqual(
                        self.plan.decide(
                            rest + (replace(reports[missing], available=when),)
                        ),
                        expected,
                    )
                self.assertTrue(self.plan.decide(reports).complete)

    def test_all_masks_against_independent_order(self):
        # Enumerate every possible feedback vector for a fixed, hand-ranked fixture.
        for mask in product((False, True), repeat=3):
            result = self.plan.decide(
                tuple(replace(x, failed=y) for x, y in zip(self.results, mask))
            )
            preferred = [i for i, g in ((2, 0), (5, 0), (6, 1), (7, 2)) if mask[g]]
            order = preferred + [i for i in (2, 5, 6, 7, 8, 9) if i not in preferred]
            self.assertEqual(result.second, tuple(order[:3]))
            self.assertEqual(len(set(result.first + result.second)), 6)

    def test_budgets_and_all_remaining_items(self):
        for k in range(4, 10):
            d = replace(self.plan, budget=k).decide(self.results)
            self.assertEqual(len(d.first), 3)
            self.assertEqual(len(d.second), k - 3)
            self.assertEqual(len(set(d.first + d.second)), k)

    def test_bad_reports(self):
        r = self.results[0]
        for change in (
            {"key": True},
            {"key": 2},
            {"batch": "other"},
            {"available": -1},
            {"available": True},
            {"failed": 1},
            {"failed": None},
        ):
            with self.assertRaises(ValueError):
                self.plan.decide((replace(r, **change),))
        with self.assertRaises(ValueError):
            self.plan.decide(self.results + (r,))

    def test_bad_plans(self):
        items = self.plan.items
        invalid = [
            {"quota": 0},
            {"budget": 3},
            {"budget": 10},
            {"quota": 5},
            {"budget": True},
            {"deadline": 0},
            {"items": items + (items[0],)},
            {"batch": " "},
        ]
        for value in (float("inf"), float("nan"), True):
            invalid.append({"items": (replace(items[0], score=value),) + items[1:]})
        for change in invalid:
            with self.assertRaises(ValueError):
                replace(self.plan, **change)

    def test_mixed_group_counterexample(self):
        # The single signal in group B attracts follow-ups, but only A has more defects.
        p = Plan(
            "counter", tuple(Item(i, str(i // 12), 0.0) for i in range(120)), 12, 6, 5
        )
        bad = set(range(1, 12)) | {12}
        reports = tuple(
            Report("counter", i, 4, i in bad) for i in (0, 12, 24, 36, 48, 60)
        )
        timely = p.decide(reports)
        delayed = p.decide(())
        self.assertEqual(timely.second, tuple(range(13, 19)))
        self.assertEqual(delayed.second, tuple(range(1, 7)))
        self.assertEqual(len(bad.intersection(timely.first + timely.second)), 1)
        self.assertEqual(len(bad.intersection(delayed.first + delayed.second)), 7)

    def test_permutation_invariance_and_singleton_group(self):
        p = Plan(
            "tiny",
            tuple(
                Item(k, g, s)
                for k, g, s in [
                    (1, "a", 0.9),
                    (2, "b", 0.8),
                    (3, "b", 0.7),
                    (4, "c", 0.6),
                ]
            ),
            3,
            2,
            3,
        )
        results = (Report("tiny", 1, 1, True), Report("tiny", 2, 2, False))
        for items in permutations(p.items):
            self.assertEqual(replace(p, items=items).decide(results).second, (3,))

    def test_incomplete_subsets(self):
        for n in range(3):
            for subset in combinations(self.results, n):
                self.assertEqual(self.plan.decide(subset), self.plan.decide(()))

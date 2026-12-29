"""Only fabricated lots and labels. Run from the repository root."""

import itertools
import unittest

from research.synthetic_lot_coverage import allocate, compare_ranks, validate_selection


class CoverageTests(unittest.TestCase):
    def test_capped_priority_and_ties(self):
        cap = {"c": 4, "a": 1, "b": 4}
        weight = {"b": 6, "c": 6, "a": 100}
        self.assertEqual(allocate(cap, weight, 6), {"a": 1, "b": 3, "c": 2})
        self.assertEqual(allocate(cap, weight, 9), cap)

    def test_highest_averages(self):
        cap = {"l": 7, "h": 7}
        self.assertEqual(allocate(cap, {"h": 5, "l": 2}, 5), {"h": 3, "l": 2})
        self.assertEqual(allocate(cap, {"l": 10**30 + 1, "h": 10**30}, 3),
                         {"h": 1, "l": 2})

    def test_small_feasible_budgets(self):
        for sizes in itertools.product(range(1, 5), repeat=3):
            cap = dict(zip("xyz", sizes))
            weight = {"x": 5, "y": 3, "z": 1}
            prev = {k: 1 for k in cap}
            for budget in range(3, sum(sizes) + 1):
                got = allocate(cap, weight, budget)
                self.assertEqual(set(got), set(cap))
                self.assertEqual(sum(got.values()), budget)
                self.assertTrue(all(prev[k] <= got[k] <= cap[k] for k in cap))
                self.assertEqual(got, allocate(dict(reversed(list(cap.items()))), weight, budget))
                prev = got

    def test_fail_closed(self):
        cap = {"a": 2, "b": 1}
        for b in (True, 2.0, 0, 1, 4):
            with self.assertRaises(ValueError):
                allocate(cap, cap, b)
        for invalid in ({}, {"a": 1}, {"a": 1, "b": 0}, {"a": False, "b": 1},
                        {"a": 1, "b": 1.5}, {"a": 1, "b": -1}):
            with self.assertRaises(ValueError):
                allocate(cap, invalid, 2)
            with self.assertRaises(ValueError):
                allocate(invalid, cap, 2)

    def test_selection_catches_missed_lots_and_duplicates(self):
        group = {"u": "a", "v": "a", "w": "b"}
        q = {"a": 1, "b": 1}
        validate_selection(group, q, ["u", "w"], 2)
        for bad in (["u", "v"], ["w", "w"], ["u", "z"], ["u"], "uw"):
            with self.assertRaises(ValueError):
                validate_selection(group, q, bad, 2)
        for wrong in ({"a": 2}, {"a": 2, "b": 0}, {"a": 1, "b": True},
                      {"a": 1, "c": 1}, {"a": 2, "b": 1}):
            with self.assertRaises(ValueError):
                validate_selection(group, wrong, ["u", "w"], 2)

    def test_one_per_lot_can_still_miss_a_positive(self):
        group = {"u": "a", "v": "a", "w": "b"}
        y = {"v": 1, "w": 0, "u": 0}
        chosen = ["u", "w"]
        validate_selection(group, {"a": 1, "b": 1}, chosen, 2)
        self.assertEqual(sum(y[x] for x in chosen), 0)
        self.assertEqual(compare_ranks(group, y, {"v": 1, "w": 0, "u": 2}), (0, 1))

    def test_pair_totals_ignore_cross_lot_comparisons(self):
        g = {"a": "L", "b": "L", "c": "L", "d": "R", "e": "R"}
        t = dict(zip(g, [3, 2, 2, 7, 8]))
        y = dict(zip(g, [1, 1, 0, 1, 0]))
        self.assertEqual(compare_ranks(g, y, t), (3, 3))
        self.assertEqual(compare_ranks(g, dict.fromkeys(g, 0), t), (0, 0))
        for bits in itertools.product((0, 1), repeat=len(g)):
            lab = dict(zip(g, bits))
            pairs = [(i, j) for i in g for j in g if g[i] == g[j] and lab[i] > lab[j]]
            expected = sum(2 if t[i] > t[j] else int(t[i] == t[j]) for i, j in pairs)
            self.assertEqual(compare_ranks(g, lab, t), (expected, len(pairs)))

    def test_bad_rank_inputs(self):
        for group, labels, tiers in (({"u": ""}, {"u": 0}, {"u": 1}),
                                     ({"u": "x"}, {"u": True}, {"u": 1}),
                                     ({"u": "x"}, {"u": 0}, {"z": 1}),
                                     ({"u": "x"}, {"u": 0}, {"u": 1.5})):
            with self.assertRaises(ValueError):
                compare_ranks(group, labels, tiers)

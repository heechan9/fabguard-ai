"""Compare a greedy scan against an independent feasible-subset oracle."""

import unittest
from itertools import combinations, permutations, product
from pathlib import Path
from runpy import run_path

_SOURCE = Path(__file__).resolve().parents[1] / "research" / "synthetic_group_quota.py"
choose = run_path(str(_SOURCE), run_name="research.synthetic_group_quota")["preserve_counts"]


class TestGroupQuota(unittest.TestCase):
    def test_exhaustive_two_groups(self):
        ids = tuple(range(4))
        for labels in product((-8, 7), repeat=len(ids)):
            def counts(rows):
                return sorted(labels[i] for i in rows)

            for k in range(len(ids) + 1):
                for original in combinations(ids, k):
                    wanted = counts(original)
                    for priority in permutations(ids):
                        expected = next(s for s in combinations(priority, k) if counts(s) == wanted)
                        self.assertEqual(choose(labels, original, priority), expected)
                        self.assertEqual(choose(labels, original[::-1], priority), expected)

    def test_zero_and_multiple_groups(self):
        self.assertEqual(choose((), (), ()), ())
        self.assertEqual(choose((8, 4, 3, 8), (0, 1), (2, 3, 1, 0)), (3, 1))
        self.assertEqual(choose((0, 1), (), (1, 0)), ())

    def test_invalid_ids_and_incomplete_orders(self):
        for bad in [(0, 0), (-1,), (2,), (True,), (1.0,), [0], None]:
            with self.assertRaises(ValueError):
                choose((5, 5), bad, (0, 1))
        for bad in [(0,), (1, 0, 0), (0, 2), (False, 1), (0, 1.0), [0, 1], None]:
            with self.assertRaises(ValueError):
                choose((5, 5), (), bad)
        for bad in [(True,), (3.0,), [9], None]:
            with self.assertRaises(ValueError):
                choose(bad, (), (0,))

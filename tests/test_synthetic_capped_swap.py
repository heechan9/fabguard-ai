"""Verify tiny synthetic cases against an independent exhaustive oracle."""
import unittest
from itertools import combinations, permutations

from pathlib import Path
from runpy import run_path

# Load only this sibling exercise, independently of cwd and pytest's import path.
_SOURCE = Path(__file__).resolve().parents[1] / "research" / "synthetic_capped_swap.py"
capped_roster = run_path(str(_SOURCE), run_name="research.synthetic_capped_swap")["capped_roster"]


class TestCappedRoster(unittest.TestCase):
    def test_exhaustive_rank_priority(self):
        original = (7, 11, -3, 0, 2)
        for proposal in permutations(original):
            for seats in range(len(original) + 1):
                base = set(original[:seats])
                subsets = list(combinations(proposal, seats))
                for limit in range(seats + 1):
                    feasible = (s for s in subsets if len(set(s) - base) <= limit)
                    # Combinations preserve proposed order, so the first feasible
                    # tuple is the lexicographically best attainable rank sequence.
                    expected = frozenset(next(feasible))
                    actual = capped_roster(original, proposal, seats, limit)
                    self.assertIsInstance(actual, frozenset)
                    self.assertEqual(actual, expected)

    def test_zero_and_full_turnover(self):
        self.assertEqual(capped_roster((), (), 0, 0), frozenset())
        old = (1, 2, 3, 4)
        new = (3, 4, 2, 1)
        self.assertEqual(capped_roster(old, new, 2, 0), {1, 2})
        self.assertEqual(capped_roster(old, new, 2, 1), {2, 3})
        self.assertEqual(capped_roster(old, new, 2, 2), {3, 4})

    def test_pool_integrity_even_outside_selected_rows(self):
        for bad in ((1, 2, 2), (1, 3), (1,), (1, 2, 3), (True, 2), (1, 2.0), [1, 2]):
            for left, right in ((bad, (1, 2)), ((1, 2), bad)):
                with self.assertRaises(ValueError):
                    capped_roster(left, right, 1, 0)

    def test_invalid_counts(self):
        for k, cap in [(0, -1), (-1, 0), (2, 3), (3, 1), (True, 0),
                       (1, False), (1.0, 1), (2, 1.0)]:
            with self.assertRaises(ValueError):
                capped_roster((2, 1), (1, 2), k, cap)

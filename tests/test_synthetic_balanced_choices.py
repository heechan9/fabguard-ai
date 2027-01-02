"""Compare a small grouped selection example with all feasible subsets."""

import unittest
from itertools import combinations, product
from pathlib import Path
from runpy import run_path

FILE = (
    Path(__file__).resolve().parents[1] / "research" / "synthetic_balanced_choices.py"
)
choose = run_path(str(FILE))["choose"]


def exhaustive(rows, limit):
    best = (0, 0, 0, ())
    for n in range(1, len(rows) + 1):
        for subset in combinations(rows, n):
            ids, groups, units, gains = zip(*subset)
            if len(set(groups)) < n or sum(units) != 0:
                continue
            moved = sum(abs(v) for v in units) // 2
            if moved <= limit:
                best = min(best, (-sum(gains), moved, n, tuple(sorted(ids))))
    return best[-1]


class TestBalancedChoices(unittest.TestCase):
    def test_small_pools(self):
        for units in product((-2, -1, 1, 2), repeat=4):
            for gains in product((-1, 2), repeat=4):
                rows = tuple(zip((9, -2, 5, 1), (0, 1, 0, 2), units, gains))
                for limit in (1, 2, 3):
                    expected = exhaustive(rows, limit)
                    self.assertEqual(choose(rows, limit), expected)
                    self.assertEqual(choose(rows[::-1], limit), expected)

    def test_exclusivity_and_balance(self):
        rows = ((1, 0, 2, 10), (2, 0, -2, 6), (3, 1, -1, -1))
        self.assertEqual(choose(rows, 2), ())
        self.assertEqual(choose(rows + ((4, 2, -1, -1),), 2), (1, 3, 4))

    def test_ties(self):
        rows = ((3, 1, -2, 0), (4, 2, 2, 5), (1, 2, 1, 2), (2, 3, 1, 3))
        self.assertEqual(choose(rows, 2), (3, 4))
        self.assertEqual(choose(rows + ((0, 2, 2, 5),), 2), (0, 3))
        self.assertEqual(choose(rows + ((6, 1, -1, 2),), 2), (2, 6))

    def test_no_change(self):
        rows = ((0, 0, 1, 1), (1, 1, -1, -1))
        self.assertEqual(choose(rows, 1), ())
        self.assertEqual(choose(rows, 0), ())
        self.assertEqual(choose((), 3), ())

    def test_invalid_tail_even_at_zero_limit(self):
        first = ((0, 1, 3, 4),)
        for bad in ((0, 2, -3, 2), (1, 2, 0, 4), (2, 1, 3, True), (4,), [1, 1, 1, 1]):
            with self.assertRaises(ValueError):
                choose(first + (bad,), 0)
        for limit in (False, 1.0, -1):
            with self.assertRaises(ValueError):
                choose(first, limit)
        with self.assertRaises(ValueError):
            choose(list(first), 2)


if __name__ == "__main__":
    unittest.main()

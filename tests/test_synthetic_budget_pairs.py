"""Synthetic quota transfers: independent exhaustive and boundary checks."""

from itertools import product
from pathlib import Path
from runpy import run_path
import unittest


FILE = Path(__file__).resolve().parents[1] / "research" / "synthetic_budget_pairs.py"
pairs = run_path(str(FILE))["budget_pairs"]


def reference(rows, limit):
    moves = []
    while len(moves) < limit:
        options = [
            ((n, -a, m, -b), (a, b))
            for a, n, start, end in rows if start - end == 1 and end > 0
            for b, m, initial, final in rows if (initial, final) == (0, 1)
        ]
        if not options:
            break
        move = max(options)[1]
        moves.append(move)
        rows = tuple(row for row in rows if row[0] not in move)
    return tuple(moves)


class TestBudgetPairs(unittest.TestCase):
    def test_small_pools(self):
        states = [(n, i, j) for n in range(3) for i in range(n + 1) for j in range(n + 1)]
        for case in product(states, repeat=3):
            rows = tuple((key, *state) for key, state in zip((4, -1, 0), case))
            for limit in (0, 1, 3):
                self.assertEqual(pairs(rows, limit), reference(rows, limit))
                self.assertEqual(pairs(rows[::-1], limit), pairs(rows, limit))

    def test_priority_and_budget(self):
        rows = ((8, 5, 3, 2), (3, 2, 2, 1), (0, 5, 2, 1), (9, 7, 0, 1),
                (6, 7, 0, 1), (-3, 1, 0, 1), (2, 9, 3, 1), (7, 8, 0, 2))
        self.assertEqual(pairs(rows, 2), ((0, 6), (8, 9)))
        self.assertEqual(pairs(rows, 8), ((0, 6), (8, 9), (3, -3)))
        for limit in range(5):
            used = [k for move in pairs(rows, limit) for k in move]
            self.assertEqual(len(set(used)), len(used))
            self.assertEqual(sum(v if i in used else u for i, _, u, v in rows),
                             sum(r[2] for r in rows))

    def test_no_eligible_pair(self):
        self.assertEqual(pairs((), 2), ())
        self.assertEqual(pairs(((1, 4, 1, 0), (2, 3, 0, 1)), 2), ())

    def test_reject_even_when_limit_zero(self):
        good = (1, 3, 2, 1)
        valid_prefix = (good, (2, 4, 0, 1))
        for tail in ((3, 1, 2, 1), (3, 2, 0, 3), (3, 3, 0, True), [3, 3, 1, 0]):
            for limit in (0, 1):
                with self.assertRaises(ValueError):
                    pairs(valid_prefix + (tail,), limit)
        for rows in ([], None, (good, good), ([],), ((1, 2),), ((1, -1, 0, 0),)):
            with self.assertRaises(ValueError):
                pairs(rows, 0)
        for field in range(4):
            for value in (True, 1.0, None, "x"):
                with self.assertRaises(ValueError):
                    pairs((good[:field] + (value,) + good[field + 1:],), 0)
        for row in ((1, 1, 2, 1), (1, 1, 1, 2), (1, 2, -1, 1), (1, 2, 1, -1)):
            with self.assertRaises(ValueError):
                pairs((row,), 0)
        for limit in (True, -1, 0.0, "1"):
            with self.assertRaises(ValueError):
                pairs((good,), limit)

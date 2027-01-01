"""Synthetic exchanges compared to a repeated exhaustive pair search."""

from itertools import product
from pathlib import Path
from runpy import run_path
import unittest

FILE = Path(__file__).resolve().parents[1] / "research" / "synthetic_rank_exchange.py"
exchange = run_path(str(FILE))["exchanges"]


def reference(rows, limit, margin):
    chosen = []
    while len(chosen) < limit:
        possible = [
            (y - x, a, b)
            for a, i, x in rows
            if i == 1
            for b, j, y in rows
            if j == 0 and y - x > margin
        ]
        if not possible:
            break
        _, a, b = max(possible, key=lambda pair: (pair[0], -pair[1], -pair[2]))
        chosen.append((a, b))
        rows = tuple(r for r in rows if r[0] not in (a, b))
    return tuple(chosen)


class RankExchangeTest(unittest.TestCase):
    def test_exhaustive(self):
        states = tuple(product((0, 1), (-1, 0, 1)))
        for case in product(states, repeat=4):
            rows = tuple((k, i, v) for k, (i, v) in zip((4, 0, -5, 2), case))
            for limit, margin in product((0, 1, 5), (0, 1, 2)):
                expected = reference(rows, limit, margin)
                self.assertEqual(exchange(rows, limit, margin), expected)
                self.assertEqual(exchange(rows[::-1], limit, margin), expected)

    def test_largest_positive_gain(self):
        rows = ((4, 1, -1), (0, 1, 1), (-5, 0, 0), (2, 0, 1))
        self.assertEqual(reference(rows, 1, 0), ((4, 2),))
        self.assertEqual(exchange(rows, 1, 0), ((4, 2),))

    def test_boundary(self):
        self.assertEqual(exchange((), 5), ())
        rows = ((1, 1, -4), (2, 0, 9), (3, 0, 8), (4, 1, 7))
        self.assertEqual(exchange(rows, 2), ((1, 2), (4, 3)))
        self.assertEqual(exchange(rows, 2, 1), ((1, 2),))
        self.assertEqual(exchange(rows, 2, 13), ())

    def test_invalid_arguments(self):
        for value in (True, -1, None, 1.0, "1"):
            with self.assertRaises(ValueError):
                exchange((), value)
            with self.assertRaises(ValueError):
                exchange((), 1, value)
        for rows in ([], None, "x"):
            with self.assertRaises(ValueError):
                exchange(rows, 1)

    def test_duplicate_ids_across_and_within_sides(self):
        for first, second in product((0, 1), repeat=2):
            duplicate = ((7, first, -5), (7, second, 8))
            with self.assertRaises(ValueError):
                exchange(duplicate, 1)

    def test_trailing_invalid(self):
        prefix = ((1, 1, 0), (2, 0, 1))
        tails = [(1, 0, 1), (3, 2, 1), (3, -1, 0), [3, 0, 1], (3, 1)]
        for col, value in product(range(3), (True, "1", None, 1.0)):
            item = (3, 0, 1)
            tails.append(item[:col] + (value,) + item[col + 1 :])
        for t, n in product(tails, (0, 1)):
            with self.assertRaises(ValueError):
                exchange(prefix + (t,), n)

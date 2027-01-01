"""Exhaustive small-order checks and boundary cases for one exchange."""

from itertools import permutations, product
from pathlib import Path
from runpy import run_path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "synthetic_one_exchange.py"
choose = run_path(str(MODULE), run_name="research.synthetic_one_exchange")["one_exchange"]


def oracle(base, left, right, k, lock):
    choices = []
    for i, j in product(range(lock, k), range(k, len(base))):
        diff = [seq.index(base[i]) - seq.index(base[j]) for seq in (left, right)]
        if all(value > 0 for value in diff):
            choices.append((min(diff), -j, i))
    if not choices:
        return base[:k]
    _, neg_j, i = max(choices)
    return base[:i] + base[i + 1:k] + (base[-neg_j],)


class TestOneExchange(unittest.TestCase):
    def test_exhaustive(self):
        order = (51, 0, -4, 3)
        for left, right in product(permutations(order), repeat=2):
            for k in range(5):
                for frozen in range(k + 1):
                    expected = oracle(order, left, right, k, frozen)
                    self.assertEqual(choose(order, left, right, k, frozen), expected)
                    self.assertEqual(choose(order, right, left, k, frozen), expected)

    def test_ties_and_locks(self):
        base = (8, 2, 3, 6, 0, -1)
        a = (6, 0, 3, 2, 8, -1)
        b = (0, 6, 2, 3, 8, -1)
        self.assertEqual(choose(base, a, b, 3, 0), (2, 3, 6))
        self.assertEqual(choose(base, a, b, 3, 1), (8, 2, 6))
        self.assertEqual(choose(base, a, b, 3, 3), base[:3])
        self.assertEqual(choose((), (), (), 0, 0), ())

    def test_invalid_pools(self):
        good = (4, 0)
        for bad in [(0, 0), (4,), (4, 0, 1), (4, False), (4.0, 0), [4, 0], None]:
            for pos in range(3):
                args = [good] * 3
                args[pos] = bad
                with self.assertRaises(ValueError):
                    choose(*args, 1, 0)

    def test_invalid_counts(self):
        g = (1, 2)
        for k, f in [(1, -1), (1, 2), (3, 0), (True, 0), (1, False), (1.0, 0), (1, 0.0)]:
            with self.assertRaises(ValueError):
                choose(g, g, g, k, f)

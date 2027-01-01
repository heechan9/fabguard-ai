"""Exhaustive tiny orders and a step-by-step swap oracle."""

import unittest
from itertools import permutations
from pathlib import Path
from runpy import run_path

_SOURCE = Path(__file__).resolve().parents[1] / "research" / "synthetic_shared_choices.py"
choose = run_path(str(_SOURCE), run_name="research.synthetic_shared_choices")["shared_choices"]


def oracle(base, first, second, k, lock):
    ref = set(base[:k])
    prefix = set(base[:lock])
    left, right = [[i for i in seq if i not in prefix] for seq in (first, second)]
    a, b = set(left[:k-lock]), set(right[:k-lock])
    add = (a & b) - ref
    drop = ref - prefix - a - b
    while add and drop:
        incoming = min(add, key=lambda i: (max(left.index(i), right.index(i)), base.index(i)))
        outgoing = max(drop, key=lambda i: (min(left.index(i), right.index(i)), base.index(i)))
        ref.remove(outgoing)
        ref.add(incoming)
        add.remove(incoming)
        drop.remove(outgoing)
    return tuple(i for i in base if i in ref)


class TestSharedChoices(unittest.TestCase):
    def test_tiny_orders(self):
        base = (12, 1, -4, 7)
        for a in permutations(base):
            for b in permutations(base):
                for k in range(len(base) + 1):
                    for lock in range(k + 1):
                        actual = choose(base, a, b, k, lock)
                        self.assertEqual(actual, oracle(base, a, b, k, lock))
                        self.assertEqual(actual, choose(base, b, a, k, lock))

    def test_partial_exchange_and_ties(self):
        base = (8, 4, 0, 2, -3, 7, 9)
        left = (2, -3, 4, 7, 9, 8, 0)
        right = (-3, 2, 0, 7, 9, 4, 8)
        self.assertEqual(choose(base, left, right, 3, 0), (4, 0, 2))
        self.assertEqual(choose(base, base, right, 3, 0), base[:3])
        self.assertEqual(choose((), (), (), 0, 0), ())

    def test_removal_priority_and_baseline_tie(self):
        base = (0, 1, 2, 3, 4, 5, 6)
        left = (3, 4, 5, 0, 1, 2, 6)
        right = (3, 6, 5, 1, 0, 2, 4)
        self.assertEqual(choose(base, left, right, 3, 0), (0, 3, 5))
        right = (3, 6, 5, 2, 1, 0, 4)
        self.assertEqual(choose(base, left, right, 3, 0), (0, 3, 5))

    def test_invalid_inputs_even_when_locked(self):
        good = (0, 1)
        for bad in [(0,), (1, 1), (0, 2), [0, 1], (0, True), (0.0, 1), None]:
            for pos in range(3):
                args = [good, good, good]
                args[pos] = bad
                with self.assertRaises(ValueError):
                    choose(*args, 1, 1)
        for k, lock in [(3, 1), (2, 3), (-1, 0), (1, -1), (True, 1), (2, False), (2.0, 0)]:
            with self.assertRaises(ValueError):
                choose(good, good, good, k, lock)

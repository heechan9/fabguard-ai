"""Compare small integer bundles with independent subset enumeration."""

from itertools import combinations, product
from pathlib import Path
from runpy import run_path
import unittest

FILE = Path(__file__).resolve().parents[1] / "research" / "synthetic_exact_bundles.py"
choose = run_path(str(FILE))["exact_bundles"]


def reference(rows, target):
    matches = []
    for count in range(len(rows) + 1):
        for subset in combinations(rows, count):
            if sum(row[1] for row in subset) == target:
                ids = tuple(sorted(row[0] for row in subset))
                matches.append((sum(row[2] for row in subset), count, ids))
    return min(matches)[2] if matches else None


class ExactBundlesTest(unittest.TestCase):
    def test_small_pools(self):
        states = tuple(product((1, 2, 3), (0, 1, 3)))
        for case in product(states, repeat=3):
            rows = tuple((k, n, c) for k, (n, c) in zip((7, -1, 4), case))
            for target in range(11):
                answer = reference(rows, target)
                self.assertEqual(choose(rows, target), answer)
                self.assertEqual(choose(rows[::-1], target), answer)

    def test_no_reuse_and_no_partial_fill(self):
        self.assertEqual(choose((), 0), ())
        self.assertIsNone(choose((), 1))
        self.assertIsNone(choose(((1, 2, 0),), 4))
        self.assertEqual(choose(((0, 1, 9), (1, 1, 0)), 2), (0, 1))
        self.assertEqual(choose(((5, 2, 3), (3, 3, 5), (4, 1, 9)), 3), (3,))

    def test_cost_then_count_then_ids(self):
        rows = ((-2, 1, 1), (3, 1, 1), (4, 2, 2), (1, 2, 2))
        self.assertEqual(choose(rows, 2), (1,))
        self.assertEqual(choose(rows + ((8, 1, 0),), 2), (-2, 8))
        self.assertEqual(choose(rows, 3), (-2, 1))

    def test_bad_inputs_even_after_exact_match(self):
        good = (1, 1, 1)
        for bad in ([], None, 2, (good, good), (good, good[:2])):
            with self.assertRaises(ValueError):
                choose(bad, 0)
        for t in (-1, False, 1.0, "1", None):
            with self.assertRaises(ValueError):
                choose((good,), t)
        tails = [(2, 0, 0), (2, -1, 2), (2, 1, -1), [2, 1, 0], (1, 2, 3)]
        for i in range(3):
            for value in (True, 1.0, "1", None):
                tails.append((2, 1, 1)[:i] + (value,) + (2, 1, 1)[i + 1 :])
        for tail in tails:
            for target in (0, 1):
                with self.assertRaises(ValueError):
                    choose((good, tail), target)

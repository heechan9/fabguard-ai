"""Small-pool oracle, ties and input validation for the standalone exercise."""
import unittest
from itertools import permutations
from pathlib import Path
from runpy import run_path

_SOURCE = Path(__file__).resolve().parents[1] / "research" / "synthetic_rank_sum.py"
rank_sum = run_path(str(_SOURCE), run_name="research.synthetic_rank_sum")["rank_sum"]


class TestRankSum(unittest.TestCase):
    def test_exhaustive_oracle(self):
        # Fix the first ranking by relabeling. Compare to successive minima.
        first = (9, -4, 2, 0)
        for second in permutations(first):
            for priority in permutations(first):
                remaining = set(first)
                expected = []
                while remaining:
                    item = min(remaining, key=lambda v: (
                        first.index(v) + second.index(v), priority.index(v)
                    ))
                    remaining.remove(item)
                    expected.append(item)
                for seats in range(len(first) + 1):
                    actual = rank_sum(first, second, priority, seats)
                    self.assertEqual(actual, tuple(expected[:seats]))
                    self.assertEqual(actual, rank_sum(second, first, priority, seats))

    def test_complete_reversal_and_empty(self):
        self.assertEqual(rank_sum((), (), (), 0), ())
        a = (8, 1, 0)
        self.assertEqual(rank_sum(a, a[::-1], (1, 8, 0), 2), (1, 8))

    def test_validate_full_pool_before_selecting(self):
        good = (1, 2)
        for bad in [(1,), (1, 2, 2), (1, 3), (1, 2.0), (True, 2), [1, 2]]:
            for index in range(3):
                args = [good, good, good]
                args[index] = bad
                with self.assertRaises(ValueError):
                    rank_sum(*args, 0)

    def test_invalid_capacity(self):
        for n in (-1, 3, 1.0, True):
            with self.assertRaises(ValueError):
                rank_sum((0, 1), (1, 0), (1, 0), n)

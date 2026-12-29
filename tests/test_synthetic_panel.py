"""Invented panels only. CPython 3.12.16, standard library. No randomness.

    python -m unittest discover -s tests -p test_synthetic_panel.py -v
    python -O -m unittest discover -s tests -p test_synthetic_panel.py -v

Fixture SHA-256 for the full test source starting at "import sys" on its
own line through the final newline, UTF-8 with LF line endings:
7238dfc8e74035acdf8d55c7cc737d91bccf61982e506154111d57d170a6b37f
"""
import sys
import unittest
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path

from research.synthetic_panel import Recovery, mask_panel, score_panel, select_panel


class TestSource(unittest.TestCase):
    def test_fixture_digest(self):
        raw = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
        head, marker, rest = raw.partition(b"\nimport sys\n")
        self.assertTrue(marker)
        recorded = head.splitlines()[-2].decode("ascii")
        self.assertEqual(sha256(marker[1:] + rest).hexdigest(), recorded)


class TestSelection(unittest.TestCase):
    def test_nearest_anchor_and_ranked_tie(self):
        points = [(9, [0]), (2, [10]), (4, [11]), (7, [5]), (1, [-5])]
        self.assertEqual(select_panel(iter(points), keep=2), (9, 2, 7))
        self.assertEqual(select_panel(points, keep=4), (9, 2, 4, 7, 1))

    def test_exhaustive_scalar_oracle(self):
        for values in product((-2, 0, 3), repeat=5):
            for keep in range(1, len(values)):
                keys = (9, 8, 5, 6, 1)
                gaps = [min(abs(x - y) for y in values[:keep]) for x in values[keep:]]
                expected = (*keys[:keep], keys[keep + gaps.index(max(gaps))])
                self.assertEqual(select_panel(zip(keys, ([v] for v in values)), keep=keep), expected)

    def test_ineligible_inputs(self):
        for points in (
            [(0, [1]), (0, [2])],
            [(True, [1]), (2, [0])],
            [(1, []), (2, [])],
            [(1, [1, 2]), (2, [0])],
            [(1, [-1e308]), (2, [1e308])],
        ):
            with self.assertRaises(ValueError):
                select_panel(points, keep=1)
        for keep in (True, 1.0, -1, 0, 2):
            with self.assertRaises(ValueError):
                select_panel([(1, [1]), (2, [0])], keep=keep)


class TestRecovery(unittest.TestCase):
    def test_summary_requires_consistent_values(self):
        for args in (
            (False, 0, 0), (1.0, 0, 0), (0, 0, 0), (-1, 0, 0),
            (1, float("nan"), 1), (2, 0, float("inf")), (3, -1, 1),
            (2, 1, -1), (1, 2, 1), (2, 0.1, 1), (1, 0.5, 1),
            (2, 0, 5e-324), (1, True, 1),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Recovery(*args)
        self.assertEqual(Recovery(3, 1 / 3, 1), Recovery(3, Fraction(1, 3), 1))
        self.assertEqual(Recovery(1, 0, 0).mean_fraction, 0)
        self.assertEqual(Recovery(2, 5e-324, 5e-324).worst_fraction, 5e-324)

    def test_hidden_truth_does_not_set_scale(self):
        row = [2, 4, 100, None, 6, 12]
        masked = mask_panel(row, start=2, stop=4)
        self.assertEqual(masked, (2, 4, None, None, 6, 12))
        changed = [2, 4, -30, 32, 6, 12]
        self.assertEqual(masked, mask_panel(changed, start=2, stop=4))
        self.assertEqual(score_panel(row, iter([90, 40]), start=2, stop=4), Recovery(1, 1, 1))

    def test_end_to_end(self):
        pool = [(80, [0, 0]), (3, [0, 1]), (2, [8, 9])]
        curves = {80: [0, 1, 2], 3: [1, 2, 3], 2: [2, 6, 4]}
        results = []
        for key in select_panel(pool, keep=1):
            row = curves[key]
            a, hidden, b = mask_panel(row, start=1, stop=2)
            self.assertIsNone(hidden)
            results.append(score_panel(row, [(a + b) / 2], start=1, stop=2))
        self.assertEqual(results, [Recovery(1, 0, 0), Recovery(1, 1.5, 1.5)])

    def test_no_scores_for_unknown_or_unbounded_trials(self):
        for row in ([0, None, 1], [4, 9, 4], [None, 7, 8], [0, 1, None]):
            with self.assertRaises(ValueError):
                score_panel(row, [4], start=1, stop=2)
        for estimates in ([], [2, 3]):
            with self.assertRaisesRegex(ValueError, "estimate count"):
                score_panel([0, 1, 3], iter(estimates), start=1, stop=2)
            with self.assertRaisesRegex(ValueError, "estimate count"):
                score_panel([0, 1, 3], estimates, start=1, stop=2)
        for left, right in ((0, 1), (1, 3), (1, 1), (True, 2), (1, 2.0)):
            with self.assertRaises(ValueError):
                mask_panel([0, 1, 3], start=left, stop=right)

    def test_missing_target_differs_from_missing_prediction(self):
        with self.assertRaisesRegex(ValueError, "no observed targets"):
            score_panel([0, None, 1], [0], start=1, stop=2)
        with self.assertRaisesRegex(ValueError, "estimate count"):
            score_panel([0, 1, None, 2], [1], start=1, stop=3)

    def test_nonzero_underflow_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "underflow"):
            select_panel([(1, [0]), (2, [0]), (3, [Fraction(1, 10**400)])], keep=1)
        with self.assertRaisesRegex(ValueError, "underflow"):
            score_panel([0, 1e-308, 1e308], [0], start=1, stop=2)
        with self.assertRaisesRegex(ValueError, "underflow"):
            score_panel([0, 5e-324, 0, 1], [0, 0], start=1, stop=3)

    def test_opposite_extremes_have_finite_scaled_error(self):
        for sign in (-1, 1):
            top = sign * 1e308
            result = score_panel([top, top, 0], [-top], start=1, stop=2)
            self.assertEqual(result, Recovery(1, 2, 2))

    def test_repeated_finite_extreme(self):
        top = sys.float_info.max
        for value in (top, 0.0, sys.float_info.min):
            row = [0, value, value, value, 1]
            result = score_panel(row, [0, 0, 0], start=1, stop=4)
            self.assertEqual(result, Recovery(3, value, value))

    def test_invalid_numbers_and_overflow(self):
        for value in (float("nan"), float("inf"), True, 10**500, "1"):
            with self.assertRaises(ValueError):
                select_panel([(1, [0]), (2, [value])], keep=1)
            with self.assertRaises(ValueError):
                score_panel([0, 1, 2], [value], start=1, stop=2)
            with self.assertRaises(ValueError):
                score_panel([0, value, 2], [1], start=1, stop=2)
        for row in ([-1e308, 1, 1e308], [0, 1e308, 1e-308]):
            with self.assertRaises(ValueError):
                score_panel(row, [0], start=1, stop=2)

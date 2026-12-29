"""Synthetic fixtures only. From the repository root run

python -m unittest discover -s tests -p test_signal_guards.py
python -O -m unittest discover -s tests -p test_signal_guards.py

The digest pins all fixture literals and assertions together. Recompute it
after reviewing changes. It is a regression check, not an authenticity claim.
"""

import hashlib
import math
import unittest
from pathlib import Path

from research.signal_guards import core_gap, excursion, spread

FIXTURE_SHA256 = "4f49af74a95ff6c6a50e735aa1738b8ee748bf0da81134fa59cef7923086dd20"


class TestFixtureSource(unittest.TestCase):
    def test_fixture_source(self):
        # read_text normalizes LF and CRLF. Hash the entire test class to EOF.
        source = Path(__file__).read_text(encoding="utf-8")
        start = source.index("\nclass TestSignalGuards(")
        body = source[start:].strip().encode("utf-8")
        self.assertEqual(hashlib.sha256(body).hexdigest(), FIXTURE_SHA256)


class TestSignalGuards(unittest.TestCase):
    def test_boundaries(self):
        for x in (1.0, 2.0, 3.0):
            self.assertEqual(excursion(x, 1, 3), 0)
        for x in (math.nextafter(1, 0), math.nextafter(3, 4)):
            self.assertGreater(excursion(x, 1, 3), 0)
        self.assertEqual(excursion(-1, 1, 3), 1)
        self.assertEqual(excursion(4, 1, 3), 0.5)

    def test_invalid_intervals(self):
        for args in (
            (1, 1, 1),
            (3, 2, 1),
            (math.nan, 0, 1),
            (True, 0, 2),
            (1, 0, math.inf),
            (0, -1e308, 1e308),
            (2**60 + 1, 1, 2),
            (-math.ulp(0.0), 0.0, 1e308),
        ):
            self.assertRaises(ValueError, excursion, *args)

    def test_representable_output_despite_large_intermediates(self):
        self.assertEqual(excursion(1.5e308, -1.5e308, -0.75e308), 3)
        self.assertEqual(excursion(-1.5e308, 0.75e308, 1.5e308), 3)
        self.assertEqual(core_gap([0] * 6 + [1] * 6, [1e308] * 12), 0)
        self.assertEqual(
            core_gap([0] * 6 + [1] * 6, [0.5e308] * 6 + [1e308] * 6), 0.5e308
        )
        self.assertRaises(
            ValueError, core_gap, [0] * 6 + [1] * 6, [-1e308] * 6 + [1e308] * 6
        )

    def test_rounding_and_underflow(self):
        self.assertEqual(excursion(2, 0, 3), 0)
        self.assertEqual(excursion(5, 0, 3), 2 / 3)
        tiny = math.ulp(0.0)
        self.assertRaises(
            ValueError, core_gap, [0] * 5 + [1] * 6, [0] * 8 + [tiny, 0, 0]
        )

    def test_grid_edges_do_not_meet(self):
        # Cyclic padding could join the short runs at opposite ends.
        states = [0] * 3 + [1] * 5 + [0] * 3
        for shift in range(-2, 3):
            self.assertIsNone(core_gap(states, list(range(len(states))), shift))

    def test_unknown_does_not_complete_off(self):
        states = [0, 0, -1, 0, 0] + [1] * 5
        self.assertIsNone(core_gap(states, [1] * 10))

    def test_no_wrap(self):
        # The only centers are indices 2 and 7. Compare levels[7+j] - levels[2+j].
        states = [0] * 5 + [1] * 5
        levels = [1, 3, 4, 5, 6, 7, 11, 16, 22, 29]
        self.assertEqual(
            [core_gap(states, levels, j) for j in range(-2, 3)], [6, 8, 12, 17, 23]
        )

    def test_short_unknown_or_absent(self):
        for states in ([], [0] * 9, [1] * 4 + [0] * 6, [0] * 5 + [1, 1, -1, 1, 1]):
            self.assertIsNone(core_gap(states, [1] * len(states)))

    def test_medians(self):
        # Off levels [1, 3] center on 2. On levels [4, 6, 100] center on 6.
        states = [0] * 6 + [1] * 7
        self.assertEqual(core_gap(states, [1, 1, 1, 3, 1, 1, 0, 0, 4, 6, 100, 0, 0]), 4)

    def test_invalid_traces(self):
        for args in (
            ([1], [], 0),
            ([True], [0], 0),
            ([2], [3], 0),
            ([0], [math.inf], 0),
            ([], [], 3),
            ([], [], -3),
            ([], [], True),
        ):
            self.assertRaises(ValueError, core_gap, *args)

    def test_fixed_quota(self):
        rows = [("a", "X"), ("b", "X"), ("c", "Y"), ("d", "X"), ("e", "Z")]
        for k in range(1, 6):
            self.assertEqual(spread(rows, k), list("acebd")[:k])

    def test_validate_even_unused_suffix(self):
        for last in [("a", "Y"), ("b", " "), ("", "X"), ("b", " X"), ("b", 0)]:
            self.assertRaises(ValueError, spread, [("a", "X"), last], 1)
        self.assertRaises(ValueError, spread, ["ab"], 1)
        for k in (0, True, 2):
            self.assertRaises(ValueError, spread, [("a", "X")], k)

"""Only invented examples, no external inputs or random numbers. CPython 3.12.16.

    python -m unittest discover -s tests -p test_paired_sources.py
    python -O -m unittest discover -s tests -p test_paired_sources.py

SHA-256 of the test body starting at the first import through the final LF
(UTF-8, CRLF normalized to LF):
31395b7176226580422a061df07de55c291b5411171390faae8f9a85ca1bfed1
"""
import sys
import unittest
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
from pathlib import Path

from research.paired_sources import compare_sources


class TestPairedSources(unittest.TestCase):
    def test_source_digest(self):
        raw = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
        head, marker, rest = raw.partition(b"\nimport sys\n")
        self.assertTrue(marker)
        self.assertEqual(sha256(marker[1:] + rest).hexdigest(), head.splitlines()[-2].decode("ascii"))

    def test_weighting_reversal_for_unequal_replication(self):
        # The first group has more repeats. The first source has more groups.
        rows = [
            ("west", "oak", "aa", "u", 6, 2),
            ("west", "oak", "bb", "v", 5, 1),
            ("west", "elm", "cc", "w", 1, 2),
            ("east", "ash", "dd", "x", 1, 6),
        ]
        expected = {"case": Fraction(-1, 2), "group": Fraction(2, 3), "source": Fraction(7, 4)}
        for order in permutations(rows):
            self.assertEqual(compare_sources(iter(order)), expected)

    def test_case_and_input_aliases_are_global(self):
        base = ("a", "one", "r", "f", 1, 1)
        for other in (
            base, ("b", "two", "r", "g", 1, 2), ("b", "two", "s", "f", 2, 1)
        ):
            with self.assertRaisesRegex(ValueError, "repeated"):
                compare_sources([base, other])

    def test_group_cannot_cross_sources(self):
        with self.assertRaisesRegex(ValueError, "multiple sources"):
            compare_sources([("a", "one", "r", "f", 1, 1), ("b", "one", "s", "g", 0, 1)])

    def test_invalid_token_in_every_position(self):
        for index in range(4):
            for bad in ("", " ", " x", "x\n", None, False, "a/b", "."):
                row = ["a", "one", "r", "f", 1, 1]
                row[index] = bad
                with self.assertRaisesRegex(ValueError, "identity"):
                    compare_sources([row])

    def test_invalid_losses_on_both_sides(self):
        for bad in (float("nan"), float("inf"), -1, None, True, "1", 10**500, 2**55 + 1):
            for losses in ((bad, 0), (0, bad)):
                with self.assertRaisesRegex(ValueError, "loss"):
                    compare_sources([("a", "one", "r", "f", *losses)])

    def test_empty_and_malformed_input(self):
        with self.assertRaisesRegex(ValueError, "no paired"):
            compare_sources(iter(()))
        for row in (("a", "one", "r", "f", 2), ("a", "one", "r", "f", 2, 1, 4)):
            with self.assertRaises(ValueError):
                compare_sources([row])

    def test_extreme_values_no_rounding_to_zero(self):
        hi = sys.float_info.max
        lo = float.fromhex("0x1p-1074")
        rows = [("a", "one", "r", "f", 0, hi), ("a", "one", "s", "g", hi, 0),
                ("a", "one", "t", "h", 0, lo)]
        self.assertEqual(compare_sources(rows), dict.fromkeys(("case", "group", "source"), Fraction(lo) / 3))

    def test_single_pair_sign(self):
        row = ("a", "one", "r", "f", 2, 0)
        self.assertEqual(compare_sources([row]), {"case": -2, "group": -2, "source": -2})

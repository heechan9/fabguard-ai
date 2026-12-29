"""Only invented examples, no external inputs or random numbers. CPython 3.12.16.

    python -m unittest discover -s tests -p test_paired_sources.py
    python -O -m unittest discover -s tests -p test_paired_sources.py

SHA-256 of the test body starting at the first import through the final LF
(UTF-8, CRLF normalized to LF):
764b5accc1599b09deef90fd008b6d13b99fa8e90248099ad28c285c152db2af
"""
import sys
import unittest
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
from pathlib import Path

from research.paired_sources import Pair, compare_sources


class TestPairedSources(unittest.TestCase):
    def test_source_digest(self):
        raw = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
        head, marker, rest = raw.partition(b"\nimport sys\n")
        self.assertTrue(marker)
        self.assertEqual(sha256(marker[1:] + rest).hexdigest(), head.splitlines()[-2].decode("ascii"))

    def test_keyword_binding_and_sign(self):
        with self.assertRaises(TypeError):
            Pair("a", "one", "r", "f", 2, 0)
        with self.assertRaisesRegex(ValueError, "named Pair"):
            compare_sources([("a", "one", "r", "f", 2, 0)])
        row = Pair(candidate=0, baseline=2, group="one", case="r", fingerprint="f", source="a")
        self.assertEqual(compare_sources([row]), {"case": -2, "group": -2, "source": -2})
        opposite = replace(row, candidate=2, baseline=0)
        self.assertEqual(compare_sources([opposite]), {"case": 2, "group": 2, "source": 2})

    def test_weighting_reversal_for_unequal_replication(self):
        rows = [
            Pair(source="west", group="oak", case="aa", fingerprint="u", baseline=6, candidate=2),
            Pair(source="west", group="oak", case="bb", fingerprint="v", baseline=5, candidate=1),
            Pair(source="west", group="elm", case="cc", fingerprint="w", baseline=1, candidate=2),
            Pair(source="east", group="ash", case="dd", fingerprint="x", baseline=1, candidate=6),
        ]
        expected = {"case": Fraction(-1, 2), "group": Fraction(2, 3), "source": Fraction(7, 4)}
        for order in permutations(rows):
            self.assertEqual(compare_sources(iter(order)), expected)

    def setUp(self):
        self.base = Pair(source="a", group="one", case="r", fingerprint="f", baseline=1, candidate=1)

    def test_case_and_input_aliases_are_global(self):
        fresh = replace(self.base, source="b", group="two", case="s", fingerprint="g")
        for other in (self.base, replace(fresh, case="r"), replace(fresh, fingerprint="f")):
            with self.assertRaisesRegex(ValueError, "repeated"):
                compare_sources([self.base, other])

    def test_group_cannot_cross_sources(self):
        other = replace(self.base, source="b", case="s", fingerprint="g")
        with self.assertRaisesRegex(ValueError, "multiple sources"):
            compare_sources([self.base, other])

    def test_invalid_token_in_every_position(self):
        for field in ("source", "group", "case", "fingerprint"):
            for bad in ("", " ", " x", "x\n", None, False, "a/b", "."):
                with self.assertRaisesRegex(ValueError, "identity"):
                    replace(self.base, **{field: bad})

    def test_invalid_losses_on_both_sides(self):
        for bad in (float("nan"), float("inf"), -1, None, True, "1", 10**500, 2**55 + 1):
            for field in ("baseline", "candidate"):
                with self.assertRaisesRegex(ValueError, "loss"):
                    replace(self.base, **{field: bad})

    def test_empty_and_malformed_input(self):
        with self.assertRaisesRegex(ValueError, "no paired"):
            compare_sources(iter(()))
        for row in (("a", "one", "r", "f", 2), ("a", "one", "r", "f", 2, 1, 4)):
            with self.assertRaisesRegex(ValueError, "named Pair"):
                compare_sources([row])

    def test_extreme_values_no_rounding_to_zero(self):
        hi = sys.float_info.max
        lo = float.fromhex("0x1p-1074")
        rows = [replace(self.base, baseline=0, candidate=hi),
                replace(self.base, case="s", fingerprint="g", baseline=hi, candidate=0),
                replace(self.base, case="t", fingerprint="h", baseline=0, candidate=lo)]
        expected = dict.fromkeys(("case", "group", "source"), Fraction(lo) / 3)
        self.assertEqual(compare_sources(rows), expected)

    def test_single_pair_sign(self):
        row = replace(self.base, baseline=2, candidate=0)
        self.assertEqual(compare_sources([row]), {"case": -2, "group": -2, "source": -2})

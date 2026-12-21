import unittest
from fractions import Fraction

from inspection_mix import Counts, EXAMPLES, compare


class InspectionMix(unittest.TestCase):
    def test_reversal(self):
        result = compare(EXAMPLES["reversal"])
        self.assertEqual(result["overall_change"], Fraction(1, 5))
        self.assertEqual(result["changes"], dict(A=Fraction(-1, 15), B=Fraction(-1, 15)))
        self.assertTrue(result["strict_reversal"])

    def test_reverse_direction(self):
        reverse = {k: (b, a) for k, (a, b) in EXAMPLES["reversal"].items()}
        self.assertTrue(compare(reverse)["strict_reversal"])

    def test_zero_is_undefined(self):
        result = compare(EXAMPLES["zero"])
        self.assertFalse(result["strict_reversal"])
        self.assertEqual(result["opposite"], ["A"])
        self.assertEqual(result["zero_inspections"], ["B"])
        self.assertIsNone(result["changes"]["B"])

    def test_tie_is_defined(self):
        result = compare(EXAMPLES["tie"])
        self.assertFalse(result["strict_reversal"])
        self.assertEqual(result["ties"], ["A"])
        self.assertEqual(result["opposite"], ["B"])

    def test_overall_tie(self):
        a, b = Counts(2, 5), Counts(3, 5)
        result = compare({"A": (a, b), "B": (b, a)})
        self.assertEqual(result["opposite"], [])
        self.assertEqual(result["overall_change"], 0)

    def test_unrounded_rates(self):
        a, b = Counts(10000, 20001), Counts(10001, 20001)
        self.assertEqual(compare({"A": (a, b)})["ties"], [])

    def test_invalid_counts_and_budgets(self):
        for pair in [(Counts(0, 0), Counts(0, 0)), (Counts(1, 2), Counts(1, 3)),
                     (Counts(2, 1), Counts(0, 1)), (Counts(True, 1), Counts(0, 1))]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                compare({"A": pair})


if __name__ == "__main__":
    unittest.main()

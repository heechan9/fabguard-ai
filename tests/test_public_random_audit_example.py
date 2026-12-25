"""Fictional finite-population audit, independent of any operating model."""
from fractions import Fraction
from itertools import combinations
import unittest


def fictional_estimate(roster, priority, audit, receipts, cutoff):
    """Exact, toy-only HT estimate; undefined for absent or delayed evidence."""
    if type(cutoff) is not int or cutoff < 0 or not roster:
        raise ValueError("invalid cutoff or population")
    r, p, a = set(roster), set(priority), set(audit)
    if len(r) != len(roster) or len(p) != len(priority) or len(a) != len(audit):
        raise ValueError("duplicate decision key")
    if not p <= r or not a <= r - p:
        raise ValueError("invalid selected roster")
    selected = p | a
    seen = {}
    for key, label, arrival in receipts:
        if key not in selected or key in seen or type(label) is not int or label not in (0, 1):
            raise ValueError("invalid receipt")
        if type(arrival) is not int or arrival < 0:
            raise ValueError("invalid arrival")
        seen[key] = (label, arrival)
    if any(key not in seen or seen[key][1] > cutoff for key in selected):
        return None
    if not a and p != r:
        return None
    certainty = sum(seen[key][0] for key in p)
    return Fraction(certainty) + (Fraction(len(r-p), len(a)) * sum(seen[key][0] for key in a) if a else 0)


class PublicRandomAuditExample(unittest.TestCase):
    def test_exact_expectation(self):
        r = tuple("ABCDE")
        y = dict(zip(r, (1,0,1,1,0)))
        estimates = [fictional_estimate(r, ("A",), draw, [(k,y[k],0) for k in ("A",)+draw], 0)
                     for draw in combinations("BCDE", 2)]
        self.assertEqual(sum(estimates)/len(estimates), sum(y.values()))

    def test_perfect_rank_counterexample(self):
        # In a six-unit toy batch only the displaced second priority is positive.
        y = dict(zip("ABCDEF", (0,1,0,0,0,0)))
        draws = list(combinations("BCDEF", 1))
        self.assertEqual(Fraction(sum(y[a[0]] for a in draws), len(draws)), Fraction(1,5))
        self.assertEqual(y["A"]+y["B"], 1)

    def test_no_probability_outside_ranking(self):
        self.assertIsNone(fictional_estimate("ABC", "A", (), [("A",1,0)], 0))

    def test_pending_not_negative(self):
        self.assertIsNone(fictional_estimate("ABC", "A", "B", [("A",0,0),("B",1,3)], 2))
        self.assertEqual(fictional_estimate("ABC", "A", "B", [("A",0,0),("B",1,3)], 3), 2)

    def test_missing_receipt(self):
        self.assertIsNone(fictional_estimate("ABC", "A", "B", [("A",0,0)], 3))

    def test_duplicate_receipt(self):
        with self.assertRaises(ValueError):
            fictional_estimate("ABC", "A", "B", [("A",0,0),("A",1,1)], 3)

    def test_unselected_receipt(self):
        with self.assertRaises(ValueError):
            fictional_estimate("ABC", "A", "B", [("A",0,0),("C",1,0)], 3)

    def test_full_inspection(self):
        self.assertEqual(fictional_estimate("AB", "AB", (), [("A",0,0),("B",1,0)], 0), 1)

    def test_bad_cutoff(self):
        with self.assertRaises(ValueError):
            fictional_estimate("ABC", "A", "B", [], True)

    def test_overlap_and_bad_labels(self):
        with self.assertRaises(ValueError):
            fictional_estimate("AB", "A", "A", [], 0)
        with self.assertRaises(ValueError):
            fictional_estimate("ABC", "A", "B", [("A",True,0)], 0)


if __name__ == "__main__":
    unittest.main()

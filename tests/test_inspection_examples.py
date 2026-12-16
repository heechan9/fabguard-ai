"""Small, executable reference examples. No trained model or external observations."""
import json
import unittest
from collections import Counter
from fractions import Fraction
from itertools import combinations


def proportion(hits, denominator):
    if not 0 <= hits <= denominator:
        raise ValueError("inconsistent counts")
    return Fraction(hits, denominator) if denominator else None


def estimate_total(top, sample, remaining):
    """All top rows inspected. Sample drawn uniformly without replacement from the rest."""
    if not 0 < len(sample) <= remaining:
        return None
    if any(type(y) is not int or y not in (0, 1) for y in (*top, *sample)):
        return None
    return sum(top) + Fraction(remaining * sum(sample), len(sample))


def prefer_candidate(current, candidate, outcomes, cutoff):
    """Paired top-k illustration. Each outcome is (time confirmed, binary label)."""
    keys = set(current) | set(candidate)
    if (not current or len(current) != len(candidate)
            or len(set(current)) != len(current) or len(set(candidate)) != len(candidate)):
        return False
    visible = {}
    for key in keys:
        confirmed, value = outcomes.get(key, (None, None))
        if confirmed is None or confirmed > cutoff or type(value) is not int or value not in (0, 1):
            return False
        visible[key] = value
    return sum(visible[k] for k in candidate) > sum(visible[k] for k in current)


def valid_plan(windows, quotas):
    """Each ID represents a distinct inspection unit across the entire plan."""
    if not quotas or len(windows) != len(quotas):
        return False
    ids = [key for window in windows for key in window]
    return (all(len(window) == limit for window, limit in zip(windows, quotas))
            and len(ids) == len(set(ids)))


def unique_voltage(points, target):
    """Piecewise linear sweep of integer (mV, nA) points. Return exact mV or None."""
    roots = set()
    for (v0, i0), (v1, i1) in zip(points, points[1:]):
        if min(i0, i1) <= target <= max(i0, i1):
            if i0 == i1:
                return None
            roots.add(v0 + Fraction((target - i0) * (v1 - v0), i1 - i0))
    return next(iter(roots)) if len(roots) == 1 else None


def sweep_gap(up, down, target):
    a, b = unique_voltage(up, target), unique_voltage(down, target)
    return None if a is None or b is None else b - a


class InspectionExamples(unittest.TestCase):
    def test_two_denominators(self):
        marked = {1, 3, 5, 7, 9}
        selected = {1, 2, 3, 4}
        hits = len(selected & marked)
        self.assertEqual(proportion(hits, len(selected)), Fraction(1, 2))
        self.assertEqual(proportion(hits, len(marked)), Fraction(2, 5))
        self.assertIsNone(proportion(0, 0))
        self.assertEqual(proportion(0, 4), 0)

    def test_enumerate_every_sample_by_position(self):
        top = (1, 0)
        rest = (1, 1, 0, 0, 0, 0, 0, 0)
        totals = Counter(estimate_total(top, pair, len(rest))
                         for pair in combinations(rest, 2))
        self.assertEqual(totals, {1: 15, 5: 12, 9: 1})
        self.assertEqual(sum(k * n for k, n in totals.items()) / sum(totals.values()),
                         sum(top) + sum(rest))

    def test_unconfirmed_or_no_random_coverage(self):
        self.assertIsNone(estimate_total((1, 0), (), 8))
        self.assertIsNone(estimate_total((1, 0), (None, 0), 8))
        self.assertIsNone(estimate_total((1, None), (1, 0), 8))

    def test_review_uses_only_confirmed_outcomes(self):
        old, new = ("a", "b"), ("a", "c")
        for future in (0, 1):
            labels = {"a": (1, 1), "b": (2, 0), "c": (4, future)}
            self.assertFalse(prefer_candidate(old, new, labels, 3))
            self.assertEqual(prefer_candidate(old, new, labels, 4), future == 1)
        labels = {"a": (1, 1), "b": (2, 0), "c": (4, 1)}
        self.assertFalse(prefer_candidate(old, new, {"a": (1, 1), "b": (2, 0)}, 4))
        self.assertFalse(prefer_candidate(old, new, {**labels, "c": (2, None)}, 4))
        self.assertFalse(prefer_candidate(old, ("c", "c"), labels, 4))
        self.assertFalse(prefer_candidate(old, ("c",), labels, 4))
        self.assertFalse(prefer_candidate(new, old, labels, 4))

    def test_total_alone_is_insufficient(self):
        quotas = (2, 2)
        self.assertTrue(valid_plan([["a", "b"], ["c", "d"]], quotas))
        self.assertFalse(valid_plan([["a", "b", "c"], ["d"]], quotas))
        self.assertFalse(valid_plan([["a", "b"], ["b", "d"]], quotas))

    def test_counter_type_before_duplicate_check(self):
        # A single timestamp. Invalid readings stay in the audit trail only.
        for values in ([1.0, 1, 1], [1, 1.0, 1]):
            accepted, rejected, repeats = [], [], 0
            for value in json.loads(json.dumps(values)):
                if type(value) is not int:
                    rejected.append(value)
                elif value in accepted:
                    repeats += 1
                else:
                    accepted.append(value)
            self.assertEqual((len(accepted), len(rejected), repeats), (1, 1, 1))
            self.assertIs(type(accepted[0]), int)
            self.assertIs(type(rejected[0]), float)
        self.assertEqual(len(set([1, 1.0])), 1)  # ordinary numeric sensor

    def test_unique_crossings_only(self):
        up = [(100, 1), (200, 2), (300, 3)]
        down = [(370, 3), (270, 2), (170, 1)]
        self.assertEqual(sweep_gap(up, down, 2), 70)
        self.assertEqual(sweep_gap(up, [(300, 3), (240, 1)], 2), 70)
        self.assertIsNone(sweep_gap(up, down, 4))
        self.assertIsNone(sweep_gap(up, [(300, 2), (200, 2)], 2))
        self.assertIsNone(sweep_gap([(0, 1), (100, 3), (200, 1)], down, 2))

"""All rosters, points and labels below are invented."""
import itertools
import unittest
from fractions import Fraction

from research.synthetic_window_control import audit, first_hits, priority


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.pool = ("oak", "ash", "elm", "fir")
        self.parts = (("oak", (0, -1)), ("ash", (6, 0)), ("elm", (0, 4)), ("fir", (-2, 3)))
        self.labels = (("oak", 0), ("ash", 1), ("elm", 0))

    def test_recompute_winner_and_same_expected_control(self):
        for weights, proposal, hit in [
            ((1, 1), ("ash", "oak", "elm"), 1),
            ((1, 2), ("elm", "oak", "ash"), 0),
            ((0, 1), ("elm", "oak", "ash"), 0),
            ((1, 0), ("ash", "oak", "elm"), 1),
        ]:
            self.assertEqual(first_hits(self.pool, 3, self.parts, weights, proposal, self.labels),
                             (hit, Fraction(1, 2)))

    def test_outside_winner_and_original_winner_stay(self):
        for winner in ("fir", "oak"):
            values = {**dict(self.parts), winner: (10, 20)}
            self.assertEqual(first_hits(self.pool, 3, tuple(values.items()), (1, 1), self.pool[:3],
                                        self.labels), (0, Fraction(0)))

    def test_order_and_exact_tie(self):
        vals = {key: (2**70,) for key in self.pool}
        self.assertEqual(priority(self.pool, 3, tuple(vals.items()), (1,)), ("ash", "oak", "elm"))
        vals["elm"] = (2**70+1,)
        self.assertEqual(priority(self.pool, 3, tuple(vals.items()), (1,)), ("elm", "oak", "ash"))

    def test_no_quota_or_identity_transfer(self):
        for proposal in [("ash", "oak"), ("ash", "oak", "elm", "fir"),
                         ("ash", "oak", "fir"), ("ash", "elm", "oak"),
                         ("elm", "oak", "ash"), ("ash", "ash", "elm")]:
            with self.assertRaises(ValueError):
                audit(self.pool, 3, self.parts, (1, 1), proposal)

    def test_singleton(self):
        self.assertEqual(first_hits(self.pool, 1, self.parts, (1, 1), ("oak",),
                                    (("oak", 1),)), (1, Fraction(1)))

    def test_invalid_pool_or_budget(self):
        for quota in (True, 0, -1, 5, 1.0):
            with self.assertRaises(ValueError):
                priority(self.pool, quota, self.parts, (1, 1))
        for pool in [(), ["oak"], ("oak", "oak"), ("",), (" oak",), (5,)]:
            with self.assertRaises(ValueError):
                priority(pool, 1, tuple((key, (1,)) for key in pool), (1,))

    def test_bad_dimensions_or_values(self):
        for weights in [(), (0, 0), (-1, 1), (False, 1), (1,), (1, 1, 1), (1.0, 1)]:
            with self.assertRaises(ValueError):
                priority(self.pool, 2, self.parts, weights)
        for points in [{**dict(self.parts), "elm": (True, 1)}, {**dict(self.parts), "elm": (0,)},
                       {**dict(self.parts), "extra": (7, 6)}, {"oak": (0, 0)}]:
            with self.assertRaises(ValueError):
                priority(self.pool, 2, tuple(points.items()), (1, 1))

    def test_outcomes_are_checked(self):
        for bad in [dict(self.labels, ash=True), dict(self.labels, ash=2),
                    dict(self.labels, fir=0), {"oak": 0, "ash": 1}]:
            with self.assertRaises(ValueError):
                first_hits(self.pool, 3, self.parts, (1, 1), ("ash", "oak", "elm"), tuple(bad.items()))

    def test_reject_mutable_weights_with_valid_dimensions(self):
        with self.assertRaises(ValueError):
            priority(self.pool, 3, self.parts, [1, 1])

    def test_reject_mutable_score_row_with_valid_dimensions(self):
        with self.assertRaises(ValueError):
            priority(self.pool, 3, tuple({**dict(self.parts), "ash": [6, 0]}.items()), (1, 1))

    def test_immutable_records_and_unique_keys(self):
        for bad in (dict(self.parts), list(self.parts), self.parts + self.parts[:1],
                    (list(self.parts[0]),) + self.parts[1:],
                    (("oak", (0, -1), 0),) + self.parts[1:]):
            with self.assertRaises(ValueError):
                priority(self.pool, 3, bad, (1, 1))
        for bad in (dict(self.labels), list(self.labels), self.labels + self.labels[:1],
                    (["oak", 0],) + self.labels[1:]):
            with self.assertRaises(ValueError):
                first_hits(self.pool, 3, self.parts, (1, 1), ("ash", "oak", "elm"), bad)

    def test_order_of_input_rows_is_irrelevant(self):
        hit = first_hits(self.pool, 3, self.parts[::-1], (1, 1),
                         ("ash", "oak", "elm"), self.labels[::-1])
        self.assertEqual(hit, (1, Fraction(1, 2)))

    def test_wrong_roster_with_unchanged_row_count(self):
        other = (("maple", (0, -1)),) + self.parts[1:]
        with self.assertRaises(ValueError):
            priority(self.pool, 3, other, (1, 1))
        with self.assertRaises(ValueError):
            priority(self.pool + ("oak",), 3, self.parts, (1, 1))
        with self.assertRaises(ValueError):
            first_hits(self.pool, 3, self.parts, (1, 1), ("ash", "oak", "elm"),
                       (("fir", 0),) + self.labels[1:])

    def test_enumerate_all_binary_assignments(self):
        for k in range(2, len(self.pool)+1):
            selected = self.pool[:k]
            for target in selected[1:]:
                values = {key: (int(key == target),) for key in self.pool}
                order = (target,) + tuple(i for i in selected if i != target)
                for bits in itertools.product((0, 1), repeat=k):
                    labels = dict(zip(selected, bits, strict=True))
                    got, expected = first_hits(self.pool, k, tuple(values.items()), (1,), order, tuple(labels.items()))
                    self.assertEqual(got, labels[target])
                    self.assertEqual(expected, sum(Fraction(labels[i], k-1) for i in selected[1:]))

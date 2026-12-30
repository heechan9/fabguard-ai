"""Invented candidates for the offline order audit."""
from dataclasses import replace
from itertools import permutations
import unittest

from research.synthetic_first_priority import Counts, SlotPlan, count_hits, validate_order


class FirstPriorityTests(unittest.TestCase):
    def setUp(self):
        self.early = SlotPlan(0, "red", ("a", "b", "c", "d"), 3, "c", ("c", "a", "b"))
        self.late = SlotPlan(2, "red", ("e", "f"), 2, "f", ("e", "f"))
        self.other = SlotPlan(0, "blue", ("a", "z"), 1, "z", ("a",))
        self.run = (self.late, self.other, self.early)
        self.flags = {
            ("red", "c"): 0, ("red", "a"): 1, ("red", "b"): 0,
            ("red", "e"): 1, ("red", "f"): 1, ("blue", "a"): 1,
        }

    def test_earliest_is_chronological_and_names_are_local(self):
        for ledger in permutations(self.run):
            self.assertEqual(count_hits(ledger, 6, self.flags), Counts(6, 4, 1, 2, 2))

    def test_repeated_positive_heads_count_once_per_lot(self):
        flags = {**self.flags, ("red", "c"): 1}
        self.assertEqual(count_hits(self.run, 6, flags), Counts(6, 5, 2, 3, 2))

    def test_later_hit_cannot_rewrite_the_earliest_result(self):
        flags = dict.fromkeys(self.flags, 0)
        flags["red", "e"] = 1
        self.assertEqual(count_hits(self.run, 6, flags), Counts(6, 1, 0, 1, 1))

    def test_all_orders_for_a_small_pool(self):
        pool = self.early.pool
        for quota in range(1, len(pool) + 1):
            for nominee in pool:
                base = pool[:quota]
                expected = tuple(sorted(base, key=lambda item: item != nominee))
                for observed in permutations(pool, quota):
                    row = replace(self.early, seats=quota, nominee=nominee, observed=observed)
                    if observed == expected:
                        self.assertEqual(validate_order((row,), quota), (row,))
                    else:
                        with self.assertRaises(ValueError):
                            validate_order((row,), quota)

    def test_no_later_promotion(self):
        with self.assertRaises(ValueError):
            validate_order((replace(self.late, observed=("f", "e")), self.early), 5)

    def test_same_total_hides_lot_transfer(self):
        fewer = replace(self.early, observed=("c", "a"))
        extra = replace(self.other, observed=("a", "z"))
        with self.assertRaises(ValueError):
            validate_order((fewer, extra), 4)

    def test_no_duplicate_cell_or_candidate(self):
        another = replace(self.late, round_no=0)
        reused = replace(self.late, pool=("d", "f"), observed=("d", "f"))
        for row in (another, reused):
            with self.assertRaises(ValueError):
                validate_order((row, self.early), 5)

    def test_malformed_schedules(self):
        for change in (
            dict(seats=True), dict(seats=0), dict(seats=5), dict(round_no=-1),
            dict(round_no=False), dict(lot=" "), dict(nominee="missing"),
            dict(pool=("a", "b", "c", "c")), dict(pool=("a", "b", "c", " ")),
            dict(observed=("c", "a", "a")), dict(observed=["c", "a", "b"]),
        ):
            with self.assertRaises(ValueError):
                validate_order((replace(self.early, **change),), 3)

    def test_singleton_and_budget(self):
        row = SlotPlan(1, "green", ("x",), 1, "x", ("x",))
        self.assertEqual(count_hits((row,), 1, {("green", "x"): 0}), Counts(1, 0, 0, 0, 0))
        for bad in (True, 0, 2, 1.0):
            with self.assertRaises(ValueError):
                validate_order((row,), bad)

    def test_missing_extra_or_invalid_outcomes(self):
        partial = self.flags.copy()
        partial.pop(("red", "b"))
        for flags in (partial, {**self.flags, ("red", "d"): 0},
                      {**self.flags, ("red", "a"): True}, {**self.flags, ("red", "a"): 2}):
            with self.assertRaises(ValueError):
                count_hits(self.run, 6, flags)


if __name__ == "__main__":
    unittest.main()

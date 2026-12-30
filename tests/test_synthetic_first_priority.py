"""Invented candidates for the offline order audit."""
from dataclasses import replace
from itertools import permutations
import unittest

from research.synthetic_first_priority import Allocation, Counts, SlotPlan, count_hits, validate_order


class FirstPriorityTests(unittest.TestCase):
    def setUp(self):
        self.early = SlotPlan(0, "red", ("a", "b", "c", "d"), 3, "c", ("c", "a", "b"))
        self.late = SlotPlan(2, "red", ("e", "f"), 2, "f", ("e", "f"))
        self.other = SlotPlan(0, "blue", ("a", "z"), 1, "z", ("a",))
        self.run = (self.late, self.other, self.early)
        self.red = (Allocation(0, "red", 3), Allocation(2, "red", 2))
        self.frozen = self.red + (Allocation(0, "blue", 1),)
        self.flags = {
            ("red", "c"): 0, ("red", "a"): 1, ("red", "b"): 0,
            ("red", "e"): 1, ("red", "f"): 1, ("blue", "a"): 1,
        }

    def test_earliest_is_chronological_and_names_are_local(self):
        for ledger in permutations(self.run):
            result = count_hits(ledger, 6, self.flags, frozen=self.frozen)
            self.assertEqual(result, Counts(6, 4, 1, 2, 2))

    def test_repeated_positive_heads_count_once_per_lot(self):
        flags = {**self.flags, ("red", "c"): 1}
        result = count_hits(self.run, 6, flags, frozen=self.frozen)
        self.assertEqual(result, Counts(6, 5, 2, 3, 2))

    def test_later_hit_cannot_rewrite_the_earliest_result(self):
        flags = dict.fromkeys(self.flags, 0)
        flags["red", "e"] = 1
        result = count_hits(self.run, 6, flags, frozen=self.frozen)
        self.assertEqual(result, Counts(6, 1, 0, 1, 1))

    def test_all_orders_for_a_small_pool(self):
        pool = self.early.pool
        for quota in range(1, len(pool) + 1):
            frozen = (Allocation(0, "red", quota),)
            for nominee in pool:
                base = pool[:quota]
                expected = tuple(sorted(base, key=lambda item: item != nominee))
                for observed in permutations(pool, quota):
                    row = replace(self.early, seats=quota, nominee=nominee, observed=observed)
                    if observed == expected:
                        self.assertEqual(validate_order((row,), quota, frozen=frozen), (row,))
                    else:
                        with self.assertRaises(ValueError):
                            validate_order((row,), quota, frozen=frozen)

    def test_no_later_promotion(self):
        with self.assertRaises(ValueError):
            validate_order((replace(self.late, observed=("f", "e")), self.early), 5, frozen=self.red)

    def test_same_total_hides_lot_transfer(self):
        # Both reported quotas and observed sequences agree with each other.
        # Only the independent allocation distinguishes these two schedules.
        fewer = replace(self.early, seats=2, observed=("a", "b"))
        extra = replace(self.other, seats=2, observed=("z", "a"))
        moved = (fewer, extra)
        original = (Allocation(0, "red", 3), Allocation(0, "blue", 1))
        different = (Allocation(0, "red", 2), Allocation(0, "blue", 2))
        self.assertEqual(validate_order(moved, 4, frozen=different), (extra, fewer))
        with self.assertRaisesRegex(ValueError, "reallocated"):
            validate_order(moved, 4, frozen=original)

    def test_mismatched_observation_lengths(self):
        fewer = replace(self.early, observed=("c", "a"))
        extra = replace(self.other, observed=("a", "z"))
        with self.assertRaises(ValueError):
            validate_order((fewer, extra, self.late), 6, frozen=self.frozen)

    def test_same_lot_total_hides_round_transfer(self):
        bigger = replace(self.early, seats=4, observed=("c", "a", "b", "d"))
        smaller = replace(self.late, seats=1, observed=("e",))
        revised = (Allocation(0, "red", 4), Allocation(2, "red", 1))
        moved = (bigger, smaller)
        self.assertEqual(validate_order(moved, 5, frozen=revised), moved)
        with self.assertRaisesRegex(ValueError, "reallocated"):
            validate_order(moved, 5, frozen=self.red)

    def test_unselected_nominee_never_supplies_the_first_outcome(self):
        row = SlotPlan(0, "red", ("a", "b", "c", "d"), 3, "d", ("a", "b", "c"))
        result = count_hits((row, self.late, self.other), 6, self.flags, frozen=self.frozen)
        self.assertEqual(result, Counts(6, 4, 2, 3, 2))

    def test_counts_do_not_certify_nomination_provenance(self):
        result = count_hits(self.run, 6, self.flags, frozen=self.frozen)
        self.assertIs(result.nomination_provenance_verified, False)

    def test_missing_duplicate_or_invalid_allocations(self):
        for frozen, reason in (
            ((), "missing independent quota manifest"),
            (self.frozen + self.red, "duplicate allocation"),
            (self.red + (Allocation(0, "blue", True),), "invalid allocation size"),
            (self.red + (Allocation(0, "green", 1),), "unexpected run cell"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                validate_order(self.run, 6, frozen=frozen)
        with self.assertRaisesRegex(ValueError, "missing allocated"):
            validate_order((self.early, self.late), 6, frozen=self.frozen)
        with self.assertRaisesRegex(ValueError, "^duplicate run cell$"):
            validate_order(self.run + (self.early,), 6, frozen=self.frozen)

    def test_repeated_cell_with_disjoint_valid_candidates(self):
        frozen = (Allocation(0, "red", 3),)
        another = SlotPlan(0, "red", ("u", "v", "w"), 3, "u", ("u", "v", "w"))
        for cell in (self.early, another):
            self.assertEqual(validate_order((cell,), 3, frozen=frozen), (cell,))
        # The second cell also matches the quota. No repeated item can mask
        # a regression in the (round, lot) uniqueness check.
        with self.assertRaisesRegex(ValueError, "^duplicate run cell$"):
            validate_order((self.early, another), 3, frozen=frozen)

    def test_reused_candidate_in_different_rounds(self):
        reused = replace(self.late, pool=("d", "f"), nominee="d", observed=("d", "f"))
        self.assertEqual(validate_order((reused,), 2, frozen=self.red[1:]), (reused,))
        with self.assertRaisesRegex(ValueError, "repeated item"):
            validate_order((reused, self.early), 5, frozen=self.red)

    def test_quota_exceeds_pool_even_if_manifest_agrees(self):
        row = SlotPlan(0, "red", ("a", "b", "c", "d"), 5, "c", ("c", "a", "b", "d"))
        with self.assertRaisesRegex(ValueError, "^invalid allocation$"):
            validate_order((row,), 5, frozen=(Allocation(0, "red", 5),))

    def test_unknown_nominee_with_otherwise_correct_order(self):
        row = SlotPlan(0, "red", ("a", "b", "c", "d"), 3, "missing", ("a", "b", "c"))
        with self.assertRaisesRegex(ValueError, "^unknown nominee$"):
            validate_order((row,), 3, frozen=self.red[:1])

    def test_malformed_schedules(self):
        for change, reason in (
            (dict(seats=True), "invalid allocation"),
            (dict(seats=0), "invalid allocation"),
            (dict(round_no=-1), "expected a nonnegative round number"),
            (dict(round_no=False), "expected a nonnegative round number"),
            (dict(lot=" "), "invalid plan or lot"),
            (dict(pool=("a", "b", "c", "c")), "duplicate candidate"),
            (dict(pool=("a", "b", "c", " ")), "expected immutable item names"),
            (dict(observed=("c", "a", "a")), "wrong head, tail, membership or quota"),
            (dict(observed=["c", "a", "b"]), "invalid inspection sequence"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                validate_order((replace(self.early, **change),), 3, frozen=self.red[:1])

    def test_singleton_and_budget(self):
        row = SlotPlan(1, "green", ("x",), 1, "x", ("x",))
        frozen = (Allocation(1, "green", 1),)
        result = count_hits((row,), 1, {("green", "x"): 0}, frozen=frozen)
        self.assertEqual(result, Counts(1, 0, 0, 0, 0))
        for bad in (True, 0, 2, 1.0):
            with self.assertRaises(ValueError):
                validate_order((row,), bad, frozen=frozen)

    def test_missing_extra_or_invalid_outcomes(self):
        partial = self.flags.copy()
        partial.pop(("red", "b"))
        for flags in (partial, {**self.flags, ("red", "d"): 0},
                      {**self.flags, ("red", "a"): True}, {**self.flags, ("red", "a"): 2}):
            with self.assertRaises(ValueError):
                count_hits(self.run, 6, flags, frozen=self.frozen)


if __name__ == "__main__":
    unittest.main()

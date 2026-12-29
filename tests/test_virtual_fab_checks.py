"""Deterministic, invented examples only. Run from the repository root.

python -m unittest discover -s tests -p test_virtual_fab_checks.py
python -O -m unittest discover -s tests -p test_virtual_fab_checks.py
"""

import unittest
from dataclasses import replace
from fractions import Fraction

from research.virtual_fab_checks import (
    Comparison,
    Counts,
    DelayFlags,
    Flow,
    LedgerEntry,
    Limits,
    PlannedLot,
    Point,
    PointKey,
    Visit,
    check_point,
    compare_flows,
    delay_flags,
)


class TestDelays(unittest.TestCase):
    def setUp(self):
        self.visit = Visit("run", "lot", "pass", "etch", "trim", "blue", 100, 108, 125)
        self.limits = Limits("etch", "trim", "blue", 90, 12, 10)

    def flags(self, visit=None, limits=None, now=125, continuous=True):
        return delay_flags(
            visit or self.visit, limits or self.limits, as_of=now, uninterrupted=continuous
        )

    def test_strict_boundary_and_overlap(self):
        for duration in range(1, 17):
            with self.subTest(duration=duration):
                v = replace(self.visit, finish=100 + duration)
                self.assertEqual(self.flags(v), DelayFlags(duration > 12, duration > 10))

    def test_nominal_envelope_and_delayed_copy(self):
        # The same observed duration can arise with or without a delay.
        for nominal in range(6, 11):
            original = replace(self.visit, finish=100 + nominal)
            delayed = replace(self.visit, finish=100 + nominal + 3)
            self.assertEqual(self.flags(original), DelayFlags(False, False))
            self.assertEqual(self.flags(delayed).augmented, nominal + 3 > 10)
        self.assertEqual(self.flags(replace(self.visit, finish=109)), DelayFlags(False, False))

    def test_no_ceiling_or_looser_ceiling_preserves_spc(self):
        for upper in (None, 15):
            limits = replace(self.limits, nominal_upper=upper)
            for duration in (11, 12, 13):
                value = self.flags(replace(self.visit, finish=100 + duration), limits)
                self.assertEqual(value, DelayFlags(duration > 12, duration > 12))

    def test_holds_are_distinct_from_negative_decisions(self):
        for visit in (
            replace(self.visit, finish=None, received=None),
            replace(self.visit, received=None),
            replace(self.visit, received=126),
        ):
            self.assertIsNone(self.flags(visit))
        for status in (False, None, 1, "ok"):
            self.assertIsNone(self.flags(continuous=status))
        for frozen in (100, 101):
            self.assertIsNone(self.flags(limits=replace(self.limits, frozen_at=frozen)))
        self.assertIsNone(self.flags(now=124))
        self.assertEqual(self.flags(now=125), DelayFlags(False, False))

    def test_different_process_cannot_borrow_limits(self):
        for field in ("tool", "step", "recipe"):
            with self.assertRaises(ValueError):
                self.flags(limits=replace(self.limits, **{field: "other"}))

    def test_invalid_clocks_and_limits(self):
        for changes in ({"finish": 100}, {"finish": None}, {"received": 107}, {"lot": " "}):
            with self.assertRaises(ValueError):
                replace(self.visit, **changes)
        for bad in (-1, True, 1.5, float("nan"), float("inf"), "1"):
            with self.assertRaises(ValueError):
                self.flags(now=bad)
            with self.assertRaises(ValueError):
                replace(self.limits, spc_upper=bad)
        for key in ("nominal_upper", "spc_upper"):
            with self.assertRaises(ValueError):
                replace(self.limits, **{key: 0})


class TestFlows(unittest.TestCase):
    def setUp(self):
        self.a = PlannedLot("a", 1, "work-a")
        self.b = PlannedLot("b", 2, "work-b")
        self.c = PlannedLot("c", 3, "work-c")
        self.plan = [self.a, self.b, self.c]
        self.left = [Flow(self.a, 8, 30), Flow(self.b, 5, 20), Flow(self.c, 6, 40)]
        self.right = [Flow(self.a, 2, 27), Flow(self.b, 3, 10), Flow(self.c, 7, 36)]

    def compare(self, left, right, plan=None):
        return compare_flows(self.plan if plan is None else plan, left, right, horizon=40)

    def test_paired_median_by_lot_and_origin(self):
        # Schedule savings [3, 10, 4]. Admission savings [-3, 8, 5].
        both = Counts(3, 0, 0)
        self.assertEqual(
            self.compare(self.left, self.right[::-1]), Comparison(both, both, 5, 4)
        )
        self.assertEqual(self.compare(self.right, self.left).from_admission, -5)
        self.assertEqual(self.compare(self.right, self.left).from_schedule, -4)

    def test_even_median_is_exact(self):
        difference = 2**60 + 1
        plan = self.plan[:2]
        left = [Flow(self.a, 2, difference + 3), Flow(self.b, 3, 4)]
        right = [Flow(self.a, 2, 3), Flow(self.b, 3, 4)]
        result = compare_flows(plan, left, right, horizon=difference + 3)
        self.assertEqual(result.from_admission, Fraction(difference, 2))
        self.assertEqual(result.from_schedule, Fraction(difference, 2))

    def test_partial_arm_keeps_whole_denominator_but_no_median(self):
        partial = [self.left[0], Flow(self.b, 40, None), Flow(self.c, None, None)]
        full, incomplete = Counts(3, 0, 0), Counts(1, 1, 1)
        for left, right, a, b in (
            (self.left, partial, full, incomplete),
            (partial, self.right, incomplete, full),
            (partial, partial, incomplete, incomplete),
        ):
            self.assertEqual(self.compare(left, right), Comparison(a, b, None, None))

    def test_both_arms_cannot_silently_drop_the_same_lot(self):
        with self.assertRaises(ValueError):
            self.compare(self.left[:2], self.right[:2])
        for plan in ([], self.plan + [self.a], [replace(self.a, scheduled=41)]):
            with self.assertRaises(ValueError):
                self.compare([], [], plan)

    def test_duplicate_wrong_work_or_time_fails_even_after_an_unfinished_lot(self):
        for bad in (
            self.left[0],
            Flow(replace(self.c, lot="d"), 7, 20),
            Flow(replace(self.c, scheduled=2), 7, 20),
            Flow(replace(self.c, demand="other"), 7, 20),
            Flow(self.c, None, 30),
            Flow(self.c, 2, 30),
            Flow(self.c, 41, None),
            Flow(self.c, 7, 6),
            Flow(self.c, 7, 41),
            Flow(self.c, 7, True),
        ):
            rows = [self.left[0], Flow(self.b, None, None), bad]
            with self.assertRaises(ValueError):
                self.compare(self.left, rows)


class TestPoints(unittest.TestCase):
    def setUp(self):
        ids = ("run", "lot", "second", "coat", "spin", "green")
        self.visit = Visit(*ids, 40, 50, 53)
        key = PointKey(*ids, "wafer", "edge")
        self.entry = LedgerEntry(key, "nm", 54)
        self.point = Point(key, "nm", 45, 55, True, True)

    def check(self, *samples, ledger=None, now=55):
        return check_point(
            self.visit, list(samples), wafer="wafer", site="edge", unit="nm",
            ledger=[self.entry] if ledger is None else ledger, as_of=now,
        )

    def test_ledger_must_prove_the_expected_link(self):
        for field in ("run", "lot", "visit", "tool", "step", "recipe", "wafer", "site"):
            other = replace(self.entry.key, **{field: "other"})
            wrong = replace(self.entry, key=other)
            self.assertEqual(self.check(self.point, ledger=[wrong]), "hold_ledger")
            self.assertEqual(
                self.check(replace(self.point, key=other), ledger=[wrong]), "hold_ledger"
            )
        wrong_unit = replace(self.entry, unit="um")
        self.assertEqual(self.check(self.point, ledger=[wrong_unit]), "hold_ledger")

    def test_exactly_one_dated_visible_ledger_entry(self):
        late = replace(self.entry, received=56)
        for rows in ([], [self.entry, self.entry], [self.entry, replace(late, received=None)]):
            self.assertEqual(self.check(self.point, ledger=rows), "hold_ledger")
        rows = [self.entry, late]
        self.assertEqual(self.check(self.point, ledger=rows), "linked_for_review")
        self.assertEqual(self.check(self.point, ledger=rows, now=56), "hold_ledger")

    def test_late_duplicate_does_not_change_past_decision(self):
        late = replace(self.point, received=56)
        self.assertEqual(self.check(self.point, late), "linked_for_review")
        self.assertEqual(self.check(self.point, late, now=56), "hold_ambiguous")
        self.assertEqual(self.check(self.point, self.point), "hold_ambiguous")

    def test_visit_ledger_and_point_have_separate_clocks(self):
        self.assertEqual(self.check(self.point, now=52), "hold_visit")
        for unavailable in (None, 56):
            entries = [replace(self.entry, received=unavailable)]
            self.assertEqual(self.check(self.point, ledger=entries), "hold_ledger")
        self.assertEqual(self.check(replace(self.point, received=56)), "hold_missing")
        self.assertEqual(self.check(), "hold_missing")

    def test_undated_candidate_cannot_disappear_from_join(self):
        undated = replace(self.point, received=None)
        self.assertEqual(self.check(undated), "hold_undated")
        self.assertEqual(self.check(self.point, undated), "hold_undated")
        self.assertEqual(self.check(undated, self.point), "hold_undated")

    def test_wrong_revisit_tool_wafer_or_site_is_held(self):
        for key in ("run", "lot", "visit", "tool", "step", "recipe", "wafer", "site"):
            wrong = replace(self.point.key, **{key: "other"})
            self.assertEqual(self.check(replace(self.point, key=wrong)), "hold_identity")
        self.assertEqual(self.check(replace(self.point, unit="um")), "hold_unit")

    def test_measurement_window_and_receipt_order(self):
        for at in (40, 50):
            self.assertEqual(self.check(replace(self.point, measured=at)), "linked_for_review")
        for at in (39, 51):
            self.assertEqual(self.check(replace(self.point, measured=at)), "hold_time")
        self.assertEqual(self.check(replace(self.point, received=44)), "hold_time")

    def test_unknown_status_never_grants_a_link(self):
        for key in ("calibration_valid", "point_valid"):
            for value in (False, None, 1, "yes"):
                self.assertEqual(self.check(replace(self.point, **{key: value})), "hold_status")
        with self.assertRaises(ValueError):
            self.check(replace(self.point, received=True))


class TestSyntheticSnapshot(unittest.TestCase):
    def test_delay_is_observable_before_shipping_or_measurement_receipt(self):
        ids = ("trial", "x", "v", "tool", "step", "recipe")
        visit = Visit(*ids, 20, 31, 32)
        limits = Limits("tool", "step", "recipe", 1, 13, 10)
        item = PlannedLot(visit.lot, 2, "work-x")
        key = PointKey(*ids, "w", "center")
        cutoff = 32
        self.assertEqual(
            delay_flags(visit, limits, as_of=cutoff, uninterrupted=True),
            DelayFlags(False, True),
        )
        flows = compare_flows(
            [item], [Flow(item, 5, 30)], [Flow(item, 7, None)], horizon=cutoff
        )
        self.assertEqual(flows.candidate.in_process, 1)
        self.assertIsNone(flows.from_schedule)
        status = check_point(
            visit, [Point(key, "nm", 28, 33, True, True)],
            wafer="w", site="center", unit="nm",
            ledger=[LedgerEntry(key, "nm", 15)], as_of=cutoff,
        )
        self.assertEqual(status, "hold_missing")

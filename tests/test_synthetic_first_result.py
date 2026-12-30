"""Invented examples for a first-result inspection rule."""

import unittest
from itertools import product

from research.synthetic_first_result import (
    Observation, Plan, Receipt, decide, effective_flag, verify_round,
)


class FirstResultTests(unittest.TestCase):
    def setUp(self):
        self.plan = Plan("day", "mint", ("a", "b", "c", "d"), 3, "d", 2, 9)
        self.other = Plan("day", "plum", ("u", "v"), 1, None, 2, 9)
        self.r = Receipt("day", "mint", "a", 4, 6, True)

        self.base = Observation("day", "mint", (), ("a", "b", "c"))
        self.changed = Observation("day", "mint", (self.r,), ("a", "b", "d"))
        self.one = Observation("day", "plum", (), ("u",))

    def test_immutable_round_evidence(self):
        plans = (self.plan, self.other)
        verify_round(plans, (self.one, self.changed), 4)
        for malformed in ([self.changed, self.one], (self.base, self.base),
                          (self.base._replace(round_id="night"), self.one),
                          (self.base._replace(chosen=["a", "b", "c"]), self.one),
                          (self.base._replace(lot="ocean"), self.one),
                          (self.base, None)):
            with self.subTest(rows=malformed), self.assertRaises(ValueError):
                verify_round(plans, malformed, 4)

    def test_arrival_boundaries_and_first_seat_cost(self):
        for done, seen, flag in product(range(12), range(12), (False, True)):
            receipt = self.r._replace(completed=done, received=seen, flagged=flag)
            replace = 2 <= done <= seen < 9 and flag
            self.assertEqual(decide(self.plan, (receipt,)),
                             ("a", "b", "d" if replace else "c"))
        one = self.r._replace(lot="plum", item="u")
        self.assertEqual(decide(self.other, (one,)), ("u",))

    def test_wrong_identity_missing_or_ambiguous(self):
        r = self.r
        wrong = [r._replace(round_id="night"), r._replace(item="b"),
                 r._replace(lot="plum"), r._replace(flagged=1),
                 r._replace(completed=True), r._replace(received=6.0)]
        for inbox in [(), (r, r), (r, r._replace(flagged=False)), None, (None,)] + [
                (row,) for row in wrong]:
            self.assertFalse(effective_flag(self.plan, inbox))
            self.assertEqual(decide(self.plan, inbox), ("a", "b", "c"))

    def test_no_replacement_including_singleton_and_full_pool(self):
        for n in (1, 2, 3, 4):
            p = self.plan._replace(seats=n, alternate=None)
            self.assertEqual(decide(p, (self.r,)), p.priority[:n])

    def test_protected_item_cannot_be_an_alternate(self):
        for n in (1, 2, 3, 4):
            for item in self.plan.priority[:n]:
                with self.subTest(n=n, item=item), self.assertRaisesRegex(ValueError, "alternate"):
                    decide(self.plan._replace(seats=n, alternate=item), (self.r,))
        with self.assertRaisesRegex(ValueError, "alternate"):
            decide(self.other._replace(alternate="v"), ())

    def test_verifier_distinguishes_empty_inbox_from_bad_evidence(self):
        verify_round((self.plan,), (self.base,), 3)
        for bad in (None, [], [self.r], "text", (None,), (self.r._replace(flagged=1),)):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "receipt"):
                verify_round((self.plan,), (self.base._replace(inbox=bad),), 3)

    def test_wrong_scope_or_impossible_time_fails_audit_even_without_a_swap(self):
        base = ("a", "b", "c")
        r = self.r
        for inbox in [(r._replace(round_id="night"),), (r._replace(lot="plum"),),
                      (r._replace(item="c"),), (r._replace(completed=7),),
                      (r._replace(completed=1),), (r, r), (r, r._replace(flagged=False))]:
            with self.subTest(inbox=inbox):
                self.assertEqual(decide(self.plan, inbox), base)
                with self.assertRaisesRegex(ValueError, "receipt"):
                    verify_round((self.plan,), (self.base._replace(inbox=inbox),), 3)

    def test_valid_late_evidence_never_authorizes_a_swap(self):
        for when in (9, 10):
            inbox = (self.r._replace(received=when),)
            verify_round((self.plan,), (self.base._replace(inbox=inbox),), 3)
            with self.assertRaises(ValueError):
                verify_round((self.plan,), (self.changed._replace(inbox=inbox),), 3)

    def test_alternate_cannot_belong_to_a_second_lot(self):
        other = self.other._replace(priority=("d", "v"))
        picks = (self.changed, self.one._replace(chosen=("d",)))
        for plans in [(self.plan, other), (other, self.plan)]:
            with self.assertRaisesRegex(ValueError, "repeated item"):
                verify_round(plans, picks, 4)
        with self.assertRaisesRegex(ValueError, "reused item"):
            verify_round((self.plan, self.other), picks, 4)

    def test_invalid_plan(self):
        for edit in [dict(seats=0), dict(seats=True), dict(seats=5), dict(alternate="b"),
                     dict(alternate="x"), dict(cutoff=2), dict(opened=-1), dict(lot=" "),
                     dict(priority=("a", "b", "d", "d"))]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                decide(self.plan._replace(**edit), ())

    def test_same_total_wrong_lot_or_wrong_switch(self):
        plans = (self.plan, self.other)
        actual = (self.changed, self.one)
        verify_round(plans, actual, 4)
        for left, right in [(("a", "d"), ("u", "v")), (("a", "d", "b"), ("u",)),
                            (("a", "b", "c"), ("u",)), (("a", "b", "d"), ("v",)),
                            (("a", "b", "a"), ("u",))]:
            with self.assertRaises(ValueError):
                verify_round(plans, (self.changed._replace(chosen=left),
                                     self.one._replace(chosen=right)), 4)
        with self.assertRaises(ValueError):
            verify_round(plans, (self.changed._replace(inbox=()), self.one), 4)
        with self.assertRaises(ValueError):
            verify_round(plans, actual, 5)
        with self.assertRaises(ValueError):
            verify_round(plans, (self.changed,), 4)

    def test_round_boundaries(self):
        for other in [self.other._replace(round_id="night"), self.other._replace(lot="mint"),
                      self.other._replace(priority=("c", "v"))]:
            with self.assertRaisesRegex(ValueError, "mixed rounds"):
                verify_round((self.plan, other), (self.base, self.one), 4)


if __name__ == "__main__":
    unittest.main()

import importlib.util
import itertools
import random
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "synthetic_precision_rank_gate",
    Path(__file__).resolve().parents[1] / "scripts" / "synthetic_precision_rank_gate.py",
)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
select = gate.select


class GateTests(unittest.TestCase):
    def run_case(self, scores, lo, hi, k, cap, verified=True):
        calls = []

        def ref(ids):
            calls.extend(ids)
            return [scores[i] for i in ids]

        r = select(len(scores), k, cap, lo, hi, ref, bounds_verified=verified)
        self.assertEqual(r["fp64_count"], len(calls))
        self.assertLessEqual(len(calls), cap)
        self.assertEqual(len(calls), len(set(calls)))
        if r["indices"] is not None:
            self.assertEqual(r["indices"], sorted(range(len(scores)), key=lambda i: (-scores[i], i))[:k])
        else:
            self.assertEqual(r["status"], "hold")
        return r

    def test_disjoint(self):
        self.assertEqual(self.run_case([9,4,1],[8,3,0],[10,5,2],1,1)["indices"],[0])

    def test_ties_inclusive(self):
        self.assertEqual(self.run_case([3,3,1],[3,3,1],[3,3,1],1,2)["indices"],[0])

    def test_budget_hold(self):
        self.assertIsNone(self.run_case([3,3,1],[3,3,1],[3,3,1],1,1)["indices"])

    def test_uncertified_fallback(self):
        self.assertEqual(self.run_case([1,2],None,None,1,2,False)["status"],"full_reference")

    def test_uncertified_hold(self):
        self.assertEqual(self.run_case([1,2],None,None,1,1,False)["fp64_count"],0)

    def test_invalid_interval(self):
        self.assertEqual(self.run_case([1,2],[2,2],[1,3],1,2)["status"],"full_reference")

    def test_nan(self):
        self.assertEqual(self.run_case([1,2],[float("nan"),2],[1,3],1,1)["status"],"hold")

    def test_detected_violation_full(self):
        self.assertEqual(self.run_case([0,2],[3,1],[4,2],1,2)["status"],"full_reference")

    def test_detected_violation_hold(self):
        self.assertEqual(self.run_case([0,2],[3,1],[4,2],1,1)["status"],"hold")

    def test_ref_failure(self):
        def raises(ids):
            raise RuntimeError("reference failed")
        for fn in [lambda ids: [], lambda ids: [float("inf")]*len(ids),
                   lambda ids: [True]*len(ids), raises]:
            r=select(2,1,2,[0,0],[3,3],fn,bounds_verified=True)
            self.assertIsNone(r["indices"])
            self.assertEqual(r["fp64_count"],2)

    def test_invalid_request(self):
        for k in [0,3,True]:
            self.assertEqual(select(2,k,2,[0,0],[3,3],lambda _: [])["status"],"hold")
        self.assertEqual(select(100001,1,1,None,None,lambda _: [])["status"],"hold")

    def test_seeded_valid_intervals(self):
        rng=random.Random(20261209)
        for _ in range(500):
            scores=[rng.randint(-5,5)/2 for _ in range(20)]
            lo=[s-rng.randint(0,4)/2 for s in scores]
            hi=[s+rng.randint(0,4)/2 for s in scores]
            k=rng.randint(1,20);cap=rng.randint(0,20)
            self.run_case(scores,lo,hi,k,cap)

    def test_all_rows(self):
        self.assertEqual(self.run_case([1,3,2],[1,3,2],[1,3,2],3,3)["indices"],[1,2,0])

    def test_uncertified_false_interval(self):
        self.assertEqual(self.run_case([0,9],[0,0],[0,0],1,2,False)["indices"],[1])

    def test_uncertified_truthy_not_true(self):
        self.assertEqual(self.run_case([0,9],[0,0],[0,0],1,1,1)["status"],"hold")

    def test_no_silent_rounding_or_unbounded_iterators(self):
        self.assertIsNone(gate.finite_vector([2**53+1],1))
        self.assertIsNone(gate.finite_vector([10**400],1))
        self.assertIsNone(gate.finite_vector(iter([1]),1))
        self.assertEqual(gate.finite_vector([2**53],1),[float(2**53)])
        self.assertIsNone(select(1,1,1,None,None,lambda _: [2**53+1])["indices"])

    def test_false_certification_of_unscored_row_is_not_detectable(self):
        scores = [1, 9]
        ref = lambda ids: [scores[i] for i in ids]
        # Deliberately lie about row 1. This is a negative control, NOT success
        # of a safety certificate. An unscored bad bound is undetectable here.
        r = select(2,1,1,[1,0],[1,0],ref,bounds_verified=True)
        self.assertEqual(r["indices"],[0])
        self.assertNotEqual(r["indices"],[1])
        self.assertIsNone(select(2,1,1,[1,0],[1,0],ref)["indices"])

    def test_exhaustive_three_row_dyadic_cases(self):
        count = 0
        radii = list(itertools.product((0,1), repeat=3))
        for scores in itertools.product((-1,0,1), repeat=3):
            for left in radii:
                for right in radii:
                    lo = [s-d for s,d in zip(scores,left)]
                    hi = [s+d for s,d in zip(scores,right)]
                    for k in (1,2,3):
                        threshold = sorted(lo,reverse=True)[k-1]
                        eligible = sum(h >= threshold for h in hi)
                        for cap in range(4):
                            r = self.run_case(scores,lo,hi,k,cap)
                            self.assertEqual(r["status"],"interval_reference" if eligible<=cap else "hold")
                            self.assertEqual(r["fp64_count"],eligible if eligible<=cap else 0)
                            count += 1
        self.assertEqual(count,20736)

    def test_toy_example(self):
        r = gate.toy_example()
        self.assertEqual(r["codes"],[4,4,2,1])
        self.assertEqual(r["quantized_top1"],[0])
        self.assertEqual(r["reference_top1"],[1])
        self.assertEqual(r["capacity_two"]["indices"],[1])
        self.assertEqual(r["capacity_two"]["fp64_count"],2)
        self.assertIsNone(r["capacity_one"]["indices"])
        self.assertEqual(r["capacity_one"]["fp64_count"],0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

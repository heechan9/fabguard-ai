"""Fabricated examples and independent exact-arithmetic checks only."""
from fractions import Fraction
from itertools import product
import random
import unittest

from fabguard.integrations.paired_error_evidence import audit_paired_errors


def case(key, group, ref, base, cand):
    return dict(case_id=key, group_id=group, reference=ref,
                baseline=base, candidate=cand)


def plan(rows):
    return [{k: r[k] for k in ("case_id", "group_id")} for r in rows]


def evaluate(rows, roster=None):
    return audit_paired_errors(plan(rows) if roster is None else roster,
                               rows, unit="fictional_ticks")


def frac(d):
    return Fraction(d["numerator"], d["denominator"]) if d is not None else None


class PairedErrorEvidenceTests(unittest.TestCase):
    def test_weighted_mean_hides_group_harm_and_case_harm(self):
        rows = [case("a1", "A", 0, 12, 0), case("a2", "A", 0, 12, 0),
                case("a3", "A", 0, 12, 0), case("b1", "B", 0, 1, 20)]
        out = evaluate(rows)
        total = out["paired_only_total"]
        self.assertEqual(frac(total["baseline_mae"]), Fraction(37,4))
        self.assertEqual(frac(total["candidate_mae"]), 5)
        self.assertEqual(out["paired_only_worsened_mean_groups"], ["B"])
        self.assertEqual((total["improved"], total["worsened"]), (3,1))
        self.assertEqual(total["max_case_worsening"], 19)
        self.assertEqual((total["baseline_max_abs"], total["candidate_max_abs"]), (12,20))
        self.assertEqual(frac(out["complete_roster_group_equal_mae"]["baseline_mae"]), Fraction(13,2))
        self.assertEqual(frac(out["complete_roster_group_equal_mae"]["candidate_mae"]), 10)
        self.assertEqual(out["status"], "HOLD")
        self.assertIs(out["model_input_approved"], False)

    def test_missing_rows_and_partial_pairs_withheld(self):
        full = [case("a","A",0,1,2),case("b","A",0,99,0),case("c","B",0,0,1)]
        observed = [full[0],dict(full[1], candidate=None)]
        out = evaluate(observed, plan(full))
        self.assertFalse(out["declared_roster_complete"])
        self.assertEqual((out["missing_rows"],out["incomplete_rows"]), (1,1))
        self.assertEqual(out["paired_only_total"]["withheld"],2)
        self.assertIsNone(out["complete_roster_group_equal_mae"])
        self.assertIsNone(out["paired_only_by_group"]["B"]["candidate_mae"])
        a,b = (out["paired_only_by_group"][g] for g in ("A","B"))
        self.assertEqual((a["planned"],a["received"],a["paired"],a["missing_rows"],a["incomplete_rows"]),(2,2,1,0,1))
        self.assertEqual((b["planned"],b["received"],b["paired"],b["missing_rows"],b["incomplete_rows"]),(1,0,0,1,0))
        self.assertEqual(a["null_fields"],dict(reference=0,baseline=0,candidate=1))
        self.assertEqual(b["null_fields"],dict(reference=0,baseline=0,candidate=0))
        self.assertEqual(frac(out["paired_only_total"]["baseline_mae"]),1)

    def test_any_missing_field_never_creates_pair(self):
        for field in ("reference","baseline","candidate"):
            with self.subTest(field=field):
                r = case("x","G",1,2,3)
                r[field] = None
                out = evaluate([r])
                self.assertEqual(out["paired_only_total"]["paired"],0)
                self.assertIsNone(out["paired_only_total"]["baseline_max_abs"])
                self.assertIsNone(out["paired_only_total"]["candidate_mae"])
    def test_missing_key_is_malformed_not_null(self):
        r = case("x","G",0,1,2)
        del r["candidate"]
        with self.assertRaises(ValueError):
            evaluate([r])

    def test_duplicates_and_unplanned_rows_rejected(self):
        r = case("x","G",0,1,2)
        for rows, roster in [([r,r],plan([r])), ([r],plan([r,r])),
                             ([dict(r,case_id="y")],plan([r])),
                             ([dict(r,group_id="other")],plan([r]))]:
            with self.subTest(rows=rows,roster=roster):
                with self.assertRaises(ValueError):
                    evaluate(rows,roster)

    def test_unknown_fields_rejected(self):
        r = case("x","G",0,1,2)
        with self.assertRaises(ValueError):
            evaluate([dict(r,extra="x")],plan([r]))
        with self.assertRaises(ValueError):
            evaluate([r],[dict(plan([r])[0],extra="x")])

    def test_units_identifiers_and_numbers_strict(self):
        r = case("x","G",0,1,2)
        for bad in (True,1.0,"1",float("nan"),10**12+1,-10**12-1,[]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    evaluate([dict(r,baseline=bad)],plan([r]))
        for bad in ("", " x", "x\n", [], None, "x"*129):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    audit_paired_errors(plan([r]),[r],unit=bad)
        with self.assertRaises(ValueError):
            evaluate([dict(r,group_id=[])],plan([r]))
        with self.assertRaises(ValueError):
            evaluate([r],[])

    def test_ties_and_signed_values(self):
        o = evaluate([case("x","G",-10,-12,-8)])
        s = o["paired_only_total"]
        self.assertEqual((s["improved"],s["tied"],s["worsened"]),(0,1,0))
        self.assertEqual(s["baseline_abs_sum"],s["candidate_abs_sum"])
        self.assertFalse(o["paired_only_worsened_mean_groups"])

    def test_empty_observation_valid_hold(self):
        o = evaluate([],plan([case("x","G",0,0,0)]))
        self.assertEqual(o["missing_rows"],1)
        self.assertEqual(o["paired_only_total"]["paired"],0)
        self.assertIsNone(o["complete_roster_group_equal_mae"])
        self.assertIn("no_complete_pair",o["reasons"])

    def test_exact_bounds(self):
        n=10**12
        s=evaluate([case("a","G",-n,n,0)])["paired_only_total"]
        self.assertEqual(s["baseline_abs_sum"],2*n)
        self.assertEqual(s["candidate_abs_sum"],n)
        self.assertEqual(s["improved_abs_delta_sum"],n)

    def test_exhaustive_paired_arithmetic(self):
        # Separate algebraic identity: |x-y| = max(x,y)-min(x,y).
        for values in product((-1,0,1),repeat=6):
            a,b,c,d,e,f=values
            rows=[case("a","A",a,b,c),case("b","B",d,e,f)]
            out=evaluate(rows)
            s=out["paired_only_total"]
            base=(max(a,b)-min(a,b),max(d,e)-min(d,e))
            cand=(max(a,c)-min(a,c),max(d,f)-min(d,f))
            self.assertEqual(frac(s["baseline_mae"]),Fraction(sum(base),2))
            self.assertEqual(frac(s["candidate_mae"]),Fraction(sum(cand),2))
            self.assertEqual(s["candidate_abs_sum"]-s["baseline_abs_sum"],
                             s["worsened_abs_delta_sum"]-s["improved_abs_delta_sum"])
            self.assertEqual(s["improved"]+s["tied"]+s["worsened"],2)
            self.assertEqual(s["max_case_worsening"],max(0,cand[0]-base[0],cand[1]-base[1]))
            self.assertEqual(out,evaluate(rows[::-1],plan(rows)[::-1]))

    def test_seeded_roster_conservation_and_unweighted_oracle(self):
        rng=random.Random(67127)
        for _ in range(256):
            rows=[case(str(i),str(rng.randrange(3)),*(rng.randint(-20,20) for _ in range(3))) for i in range(12)]
            roster=plan(rows)
            observed=[dict(r) for r in rows if rng.randrange(4)]
            for r in observed:
                if rng.randrange(4)==0:
                    r[rng.choice(("reference","baseline","candidate"))]=None
            out=evaluate(observed,roster)
            valid=[r for r in observed if all(r[k] is not None for k in ("reference","baseline","candidate"))]
            s=out["paired_only_total"]
            self.assertEqual(s["paired"],len(valid))
            self.assertEqual(s["withheld"],len(roster)-len(valid))
            self.assertEqual(s["withheld"],out["missing_rows"]+out["incomplete_rows"])
            self.assertEqual(s["received"],len(observed))
            for field in ("reference","baseline","candidate"):
                self.assertEqual(s["null_fields"][field],sum(r[field] is None for r in observed))
            self.assertEqual(sum(g["planned"] for g in out["paired_only_by_group"].values()),len(roster))
            self.assertEqual(sum(g["paired"] for g in out["paired_only_by_group"].values()),len(valid))
            for name in ("baseline","candidate"):
                total=sum(max(r[name],r["reference"])-min(r[name],r["reference"]) for r in valid)
                self.assertEqual(s[name+"_abs_sum"],total)
                self.assertEqual(frac(s[name+"_mae"]),Fraction(total,len(valid)) if valid else None)
            self.assertEqual(out,evaluate(observed[::-1],roster[::-1]))
            self.assertEqual(out["declared_roster_complete"],len(valid)==len(roster))

    def test_selective_abstention_and_null_field_overlap(self):
        rows=[case("a","G",0,5,0),case("b","G",0,0,None),case("c","H",None,None,None)]
        out=evaluate(rows)
        total=out["paired_only_total"]
        self.assertEqual(frac(total["baseline_mae"]),5)
        self.assertEqual(frac(total["candidate_mae"]),0)
        self.assertEqual(total["paired"],1)
        self.assertEqual(total["incomplete_rows"],2)
        self.assertEqual(total["null_fields"],{"reference":1,"baseline":1,"candidate":2})
        self.assertIsNone(out["complete_roster_group_equal_mae"])
        self.assertIn("incomplete_planned_pairs",out["reasons"])

    def test_seeded_macro_exact_when_complete(self):
        rng=random.Random(67019)
        for _ in range(128):
            rows=[case(str(i),str(rng.randrange(4)),*(rng.randint(-12,12) for _ in range(3))) for i in range(18)]
            o=evaluate(rows)
            groups={r["group_id"] for r in rows}
            for method in ("baseline","candidate"):
                means=[]
                for g in groups:
                    selected=[r for r in rows if r["group_id"]==g]
                    means.append(Fraction(sum(abs(r["reference"]-r[method]) for r in selected),len(selected)))
                self.assertEqual(frac(o["complete_roster_group_equal_mae"][method+"_mae"]),
                                 sum(means,Fraction())/len(means))

    def test_row_bound(self):
        r=case("x","G",0,0,0)
        with self.assertRaises(ValueError):
            evaluate([r]*1001,plan([r]))

if __name__ == "__main__":
    unittest.main()

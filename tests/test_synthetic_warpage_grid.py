import importlib.util
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np

spec = importlib.util.spec_from_file_location(
    "synthetic_warpage_grid", Path(__file__).resolve().parents[1] / "scripts" / "synthetic_warpage_grid.py"
)
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)
geometry, reconstruct, evaluate_case, iter_rows, run, summarize = (
    benchmark.geometry, benchmark.reconstruct, benchmark.evaluate_case,
    benchmark.iter_rows, benchmark.run, benchmark.summarize,
)

class StressTests(unittest.TestCase):
    def test_clean_no_missing(self):
        rows=list(iter_rows(1,12000,5))
        self.assertEqual(len(rows),180)
        for r in rows:
            if r["noise_um"]==0 and r["missing_fraction"]==0:
                self.assertEqual(r["abs_range_error_um"],0)
                self.assertIsNone(r["missing_rmse_um"])
    def test_no_truth_access(self):
        x,y,xy,D=geometry(5)
        z=x*x+y*y;mask=np.ones(len(z),dtype=bool);mask[[0,3,12]]=False
        obs=np.where(mask,z,np.nan)
        for method in ("nearest_fill","quadratic_fill"):
            a=reconstruct(obs,mask,xy,D,method)
            self.assertTrue(np.array_equal(a[mask],z[mask]))
            self.assertTrue(np.isfinite(a).all())
        self.assertLess(np.max(np.abs(reconstruct(obs,mask,xy,D,"quadratic_fill")-z)),1e-12)
        self.assertIsNone(evaluate_case(z,obs,mask,xy,D,"observed_only")["missing_rmse_um"])
    def test_rank_deficient_holds(self):
        x,y,xy,D=geometry(5);z=x*x;mask=(y==y[0]) | (y==y[5]);obs=np.where(mask,z,np.nan)
        # Ten points on two parallel lines: enough rows, but rank deficient.
        self.assertEqual(int(mask.sum()),10)
        self.assertEqual(evaluate_case(z,obs,mask,xy,D,"quadratic_fill")["status"],"hold")
    def test_determinism_and_pairing(self):
        a=list(iter_rows(2,12000,5));b=list(iter_rows(2,12000,5))
        self.assertEqual(a,b)
        for i in range(0,len(a),3):
            trio=a[i:i+3]
            self.assertEqual(len({(r["seed"],r["shape"],r["noise_um"],r["missing_fraction"],r["mask_pattern"],r["observed_cells"],r["true_range_um"]) for r in trio}),1)
    def test_summary_denominators(self):
        rows=list(iter_rows(2,12000,5));s=summarize(rows)
        self.assertEqual(len(s),180)
        self.assertTrue(all(r["cases"]==2 and r["ok"]+r["hold"]==2 for r in s))
        self.assertTrue(all(r["n_missing_rmse_um"]==0 for r in s if r["method"]=="observed_only" or r["missing_fraction"]==0))
    def test_output_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"smoke";m=run(out,1,12000,5)
            self.assertEqual(m["rows"],180)
            self.assertEqual(m["replay_args"],["--out","NEW_OUTPUT_DIRECTORY","--seeds","1","--seed-start","12000","--side","5"])
            self.assertEqual(set(m["csv_sha256"]),{"warpage_results.csv","warpage_summary.csv"})
            with self.assertRaises(FileExistsError):run(out,1,12000,5)

    def test_incomplete_grid_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"unwritten"
            with patch.object(benchmark,"iter_rows",return_value=iter(())):
                with self.assertRaisesRegex(RuntimeError,"incomplete_or_duplicate_grid"):
                    run(out,1,12000,5)
            self.assertFalse(out.exists())

    def test_unknown_method_holds_even_without_missing_cells(self):
        x,y,xy,D=geometry(5)
        z=x*x+y*y
        for missing in (False, True):
            mask=np.ones(len(z),dtype=bool)
            if missing: mask[0]=False
            obs=np.where(mask,z,np.nan)
            with self.assertRaisesRegex(ValueError,"unknown_method"):
                reconstruct(obs,mask,xy,D,"unknown")
            self.assertEqual(evaluate_case(z,obs,mask,xy,D,"unknown")["status"],"hold")

    def test_nearest_fill_preserves_observed_range(self):
        cases={}
        for r in reversed(list(iter_rows(2,12000,5))):
            key=tuple(r[k] for k in ("seed","shape","noise_um","missing_fraction","mask_pattern"))
            cases.setdefault(key,{})[r["method"]]=r
        self.assertEqual(len(cases),120)
        for methods in cases.values():
            self.assertEqual(set(methods),set(benchmark.METHODS))
            self.assertEqual(methods["nearest_fill"]["estimated_range_um"],
                             methods["observed_only"]["estimated_range_um"])

if __name__=="__main__":unittest.main()

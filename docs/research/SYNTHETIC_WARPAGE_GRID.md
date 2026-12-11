# Synthetic height-grid reconstruction comparison

An optional, offline research example for the FabGuard portfolio. It generates all inputs itself; it neither reads production measurements nor calls the existing risk model, web application or equipment. The quantity being compared is the sampled grid's height range (maximum minus minimum), not a calibrated physical warpage metric or a Deflectometry phase reconstruction.

## Design

- Four artificial shapes: convex, concave, saddle and local bump. Heights are in illustrative synthetic micrometres on a normalized square grid with a fixed reference.
- Three additive Gaussian noise scales: 0, 0.25 and 1.0. Missing fractions are 0%, 10% and 30%, using the floor of the cell count. Nonzero masks are random or spatially clustered; zero missingness is counted once.
- Compare observed-only range, nearest-neighbor fill, and quadratic least-squares fill. Filled methods preserve observed values. Nearest-neighbor fill cannot change the observed range because it only copies existing observed values. Quadratic fill can extrapolate beyond observed extremes and can worsen range error; the generator's three quadratic shapes favor its structural assumption. Local bumps are a contrast, not a comprehensive defect taxonomy.
- Methods share the same generated truth, observed mask, and noisy observations within each case. Reconstruction does not receive the noise-free grid. Ground truth is used to generate measurements and evaluate errors. Unknown methods and rank-deficient reconstruction are withheld; no held cases contribute zero error. Missing-cell RMSE is undefined when no cells are missing or when no reconstruction is attempted.
- The defaults are 100 seed groups, 25×25 cells and 180 condition/method combinations per seed: 18,000 planned rows. Rows within a seed share synthetic inputs and are not independent physical samples. Do not pool them as independent measurements or choose a policy on them and claim independent validation.

### Compare summaries on the same cases

The summary reports per-method means over that method's successful, applicable rows. If methods hold on different cases, those means are not a head-to-head comparison, even when the counts happen to match. For a paired range-error comparison, join the result rows by seed, shape, noise level, missing fraction and mask pattern and keep only cases where all compared methods have an applicable result. Report the matched count and each method's hold count separately. For RMSE, compare only reconstruction methods where that metric applies.

The rank-deficiency test deliberately observes only two grid rows, beyond the generator's 30% missingness limit: enough observations to attempt the fit, but insufficient geometric coverage. It tests the fallback, not the rate of holds in the default sweep.

## Run locally

From the repository root with the existing NumPy dependency installed:

```sh
python -B -m unittest discover -s tests -p test_synthetic_warpage_grid.py -v
python -B scripts/synthetic_warpage_grid.py --out results/synthetic-warpage-example --seeds 100
```

Use a new output directory per run. The script never overwrites an existing directory. It creates the output directory only after grid validation and summary calculation. It writes the CSV files and then a metadata JSON containing source and CSV SHA-256 digests, seeds, grid size, runtime versions and portable replay arguments. The source digest includes the generator and fixed condition definitions. Replace `NEW_OUTPUT_DIRECTORY` in the replay arguments with a fresh local directory. Treat an interrupted run or a directory without complete matching metadata as incomplete; digests do not establish authenticity. Reproducibility across NumPy/BLAS versions may have numerical differences. Generated output is local and is not part of this change.

The targeted tests cover clean observations, paired determinism, exclusion of truth from the reconstruction inputs, preservation of observed values, rank deficiency, summary denominators, no overwrite, unsupported methods, and the observed-range identity for nearest fill. The public repository's existing Python test discovery includes these tests.

## Limitations

This is a bounded synthetic illustration, not an arbitrary-input data adapter, calibrated optical analysis, defect classifier, real-world acceptance threshold, remeasurement policy or production control. It makes no measured manufacturing, latency, yield or cost claims. The example uses the existing project dependency NumPy only; no external datasets, copied training materials, measurements, generated result artifacts or third-party dataset code are included.

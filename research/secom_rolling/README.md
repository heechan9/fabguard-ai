# SECOM rolling inspection replay

This offline experiment asks whether a fixed inspection budget works consistently across two periods of the [UCI SECOM dataset](https://archive.ics.uci.edu/dataset/179/secom) (McCann and Johnston, DOI 10.24432/C54305). The original V1 split, model, saved results and serving code remain unchanged. The last 392 rows are never scored.

## Design

- Use the first 275 of 1,175 time-ordered development rows for warm-up. Evaluate five earlier and four later blocks of 100 records. Sort ties by source sample ID. Each fit uses labels assumed available strictly before block start under a fixed 0, 7 or 30 day delay. These delays are hypothetical. Earlier observations can enter later training sets.
- An exploratory minimum of 100 training records and two classes leaves all five earlier blocks on hold at 30 days. They contain 27 failures. A separate historical feature-only comparator ranks rows by their 95th percentile absolute deviation from past medians divided by past IQR. It captures 3 of 27 with 50 inspections, versus a uniform expectation of 2.7. It misses the first 21 failures.
- Fit three 360-tree forests with seeds 20260822 through 20260824. Compare each first 120 trees, each full forest and regroupings that take the same 120-tree block from every seed. The regroupings reuse trees. Replicates and missingness masks reuse records. Precision summaries are unweighted means of per-block average precision (AP).
- Compare the top ten after block close to keeping nine and using one slot for the highest tree dispersion among ranks 10–20. For a separate ablation, suppress the fitted missingness indicator only for columns entirely absent within a closed block. Retain median imputation. Each of 20 block masks hides 30 columns and each scattered mask targets 3,000 cells. Two end blocks overlap by ten columns. Indices are anonymous. No physical sensor grouping is inferred.
- Each pair uses two adjacent 100-row windows. Their zero-based start indices are (275, 375), (475, 575), (775, 875) and (975, 1075). The first pair covers rows 275–374 and 375–474. Rows 675–774 are unpaired and omitted only from this allocation comparison. With 20 slots, compare 10+10, waiting for both blocks with an 8-slot floor per block, and fixing the first budget at its close using ranks 9–12 within 90% of rank eight. This last rule was explored after the initial comparisons. Count the first eight even when the threshold admits no extra records. Freeze or refit at the second block as separate controls. The gap between closes is not measured shop-floor latency.

## Interpretation

| Development period | Label lag | Failures | Inspections | First 120 | Full 360 | Regrouped 360 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier | 0d | 27 | 50 | 4.67 | 4.33 | 3.67 |
| Earlier | 7d | 27 | 50 | 3.67 | 5.00 | 4.33 |
| Later | 0d | 13 | 40 | 3.00 | 4.67 | 5.00 |
| Later | 7d | 13 | 40 | 4.00 | 3.67 | 4.33 |
| Later | 30d | 13 | 40 | 2.00 | 1.33 | 2.33 |

Cells report mean failures found over the three partitions or seeds. The order changes by period. In the later 7-day comparison with 10+10 slots, freezing gives 5.00 hits versus 3.67 with refitting. Immediate allocation spends 12 of 20 slots in the first block in 28 of 30 paired trials. Under later 30-day block masking, suppressing indicators changes mean hits from 1.917 to 1.883 and replacements from 6.45 to 6.35. No policy is promoted. There are no independent equipment, LOT or prospective yield results.

## Reproduction

Use a fresh output directory outside the repository. Place secom.data, secom.names and secom_labels.data in the input directory. Use regular files without symlinks. The read limits are 8 MiB per input and 1 MiB per verification CSV. The loader checks the three digests in src/fabguard/config.py against a private copy. Reference environment was Linux, Python 3.12.16, NumPy 2.3.5, pandas 2.2.3 and scikit-learn 1.8.0. The snapshot test checks these versions before comparing bytes. The five other evidence tests can run independently of the version check. Use the same environment to generate and verify tables. No new dependencies are required.

Only `replay.py` reads `WORKERS`. It defaults to three workers, requires a positive integer and caps the pool at three workers to limit simultaneous forest and mask allocations. Use `WORKERS=1` for this step on memory-constrained systems. `allocation.py` uses two workers, `sequential.py` uses three, and `fallback.py` runs serially.

Each table is completed in a temporary directory and published with a hard link on the same filesystem. Existing tables cause an error. Use a separate empty directory for each run and verify after all four commands finish. Publication is atomic per CSV only.

```bash
export PYTHONPATH=src
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -p test_secom_rolling.py -v
export SECOM_RESULTS="$(mktemp -d)"
for module in replay allocation sequential fallback
do
    python -m "research.secom_rolling.$module" /path/to/secom "$SECOM_RESULTS" || exit 1
done
python -m unittest -v research.secom_rolling.verify
```

The CI tests use fixtures. The final command runs six separate evidence tests and should report six passes on the pinned environment. Separate local verification checks the eight regenerated tables and 60 matching development aggregates from an earlier replay (prior.csv). The main comparison uses 22 eligible block-delay combinations. In details.csv, gained, lost and swaps are paired against ranking on the same inputs. Moved counts replacements relative to the same policy with no extra masking. The random expectation is for the tenth slot only, retaining the first nine. Full input data, fitted models and private reviewer conversations are excluded.

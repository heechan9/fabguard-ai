# SECOM development replay for code review

**Decision — HOLD.** Neither primary intervention met the screen for further testing. The original model, inspection budget and evaluation remain unchanged. This is a reproducibility check on reused development data. The historical 5/24 result is outside this comparison.

The input is [UCI SECOM](https://archive.ics.uci.edu/dataset/179/secom) by McCann and Johnston ([DOI](https://doi.org/10.24432/C54305)). Obtain the [original ZIP](https://archive.ics.uci.edu/static/public/179/secom.zip) separately. The scripts work offline. The only supplied data file, `rf_saved.csv`, contains aggregate random forest (RF) controls for each eligible batch, delay and seed. It contains no individual production records. The replay checks the archive and control file against SHA-256 digests in `study.py`.

## Reproduce

Run from this directory in a separate environment. The reference run used Linux, Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and scikit-learn 1.8.0. Keep LF endings for the reference CSV. Use a fresh output directory. Exact reproduction can depend on the numerical libraries and platform. A mismatch stops the replay for investigation.

```sh
python checks.py synthetic
mkdir run
python study.py /path/to/secom.zip run/results
python summary.py run/results run/summary
python followup.py /path/to/secom.zip run/results run/supplement
python checks.py replay /path/to/secom.zip run
python -O checks.py replay /path/to/secom.zip run
```

The standalone synthetic suite needs no dataset. Replay mode includes the synthetic suite and tests the generated evidence, including corruption, duplicate entries and changes to excluded values. The six primary CSV fingerprints are regression checks against the original computation. The summary and follow-up load verified bytes and reject partial or changed tables. A byte match alone cannot establish validity on new data.

Each stage writes to a temporary directory on the same filesystem. It publishes the report only after all files have closed. A process-level write failure before publication leaves the target free for retry if no other writer has claimed it. The final directory rename refuses even a concurrent empty destination. Linux requires support for renameat2 with RENAME_NOREPLACE. Unsupported filesystems stop the export. Use a fresh name for each run.

This is a process-level guarantee only. The export does not fsync file contents or directory entries. Power loss, a kernel crash or a storage fault may leave missing or incomplete tables after reboot. Treat those results as unverified and regenerate all stages into a new location from the checked inputs. Preserve the old path for diagnosis.

## Why one replay

The unit of review is one paired comparison in a closed 100-record batch. Miss classification describes its RF control. Both score changes use those exact RF selections, timestamps and labels, so the validation checks all methods against the same 66 references before reporting a result. Splitting the computation would require independent copies of the baseline or a persisted file of individual ranks. The three checks below describe one offline comparison with a shared inspection budget. The diagnostics do not add deployable models.

## Design

Use timestamps to sort 1,567 records stably. Only the first 1,175 enter sensor and target parsing. No score is calculated for the final 392. From 275 initial records, close nine consecutive 100-record batches. Select exactly 10 within each eligible batch. Break remaining ties by ascending original row index. Fit exclusively on historical records whose timestamps plus an assumed delay of 0, 7 or 30 days strictly precede the batch start. Require 100 training rows and both classes. This leaves nine, nine and four batches respectively. Calendar delays are assumptions. The first five batches define the early phase and the last four define the later phase.

1. **Missed failures.** Use RF seeds 20260822–20260824 and 120 trees. Verify all 66 hit counts and average precision values against the saved controls. Separate consistent, partial and zero coverage. Split the last group by best rank across seeds, with median rank and reversed tie order as sensitivity checks. Compare delays on common batches only. Taking the union of hits over seeds would exceed a single inspection budget.
2. **Distribution shift.** Before imputation, compare each training feature with the closed batch if each side has at least 30 finite readings. Flag a two-sample KS distance above 0.20. Trigger if at least one feature qualifies and at least 20% of eligible features are flagged. Shift flagged observed batch values halfway back toward historical medians. Use the same RF fit for unchanged, conditional, unconditional and 20 random feature selections matched on size. The controls match the number of columns actually corrected by the conditional policy. When the alarm is off this count is zero, even if a few features exceed the threshold. The batch distribution is available only at batch close.
3. **Specialists.** Reserve every fifth historical normal for calibration. Fit preprocessing on the rest and split historical failures with two-means clustering. Require at least 10 failures per group and median adjusted Rand index of 0.60 across ten 80% subsamples. The ARI measures clustering stability conditional on one fixed preprocessing fit. Feature selection, imputation and scaling use the eligible historical fit rows, excluding calibration normals. Each subsample refits only K-means on 80% of those transformed failures. The omitted failures still contribute to the historical transform, so the ARI cannot estimate stability under repeated preprocessing. If the size or stability threshold fails, use the pooled classifier. Balanced logistic regressions use C=0.01. Rank by maximum historical-normal percentile, then maximum logit, then source index. Compare against a pooled model, an ungated split with at least two failures per group, and 20 size-matched random partitions with the same fallback. A repeated deterministic score is one estimate.

The primary screen requires a mean gain in all five phase-by-delay comparisons, no loss in any seed-by-phase-by-delay comparison, and a positive gain after dropping any single batch within each delay. Each method must exceed its random controls' descriptive 95th percentile in every delay. Specialists must also beat pooling at every delay. Passing would warrant independent testing only.

## Observed failure counts

| Assumed delay | Inspections | Failures | RF mean | Shift RF mean | Pooled | Ungated split | Missingness split |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 days | 90 | 40 | 7.67 | 6.67 | 9 | 8 | 6 |
| 7 days | 90 | 40 | 7.67 | 7.67 | 7 | 6 | 6 |
| 30 days | 40 | 13 | 2.00 | 1.00 | 4 | 2 | 4 |

RF figures are mean totals across three seeds. Delays reuse observations and must be reported separately. Of 13 later failures, four escaped all nine delay/seed combinations. Each of these four had a best rank between 21 and 50. The shift alarm fired in 22 of 22 cells. The stability gate selected pooling in 22 of 22 cells, so its results reveal nothing about the benefit of switching specialists on.

The follow-up diagnostics were designed after seeing those results. They cover the recent historical window, pooled permutations, common misses, repeated cluster membership, ungated random controls and a missingness split based on the median training missing fraction. That split was active in 17 cells. It found no additional failures relative to pooling and lost three, one and zero at the respective delays. No operational policy follows from this evidence.

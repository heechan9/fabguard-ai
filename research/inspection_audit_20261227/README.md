# Fixed-budget development replay and wafer-map triage

Research only, 2026-12-27. No changes to scoring, serving, inspection order or the locked V1 evaluation. These two questions have different inputs and endpoints.

## Would a rank blend find more SECOM failures?

Only the 1,175 development rows from the original chronological split enter the replay. The 392 final rows are neither fitted nor scored. Four consecutive batches of 100 start at zero-based positions 775, 875, 975 and 1075. Each batch gets ten checks. Ranking waits for the whole batch. This assumes all measurements are available before the decision. There is no measured latency here.

At each batch start, train only on earlier timestamps plus assumed label lag strictly before that instant. Fit all filters and transformations anew. Compare the V1 RF specification (120 trees, unrestricted depth, leaf 8, sqrt) with equal average ranks of that RF and L1 logistic C=0.1. Break ties by sample ID. The optional mask removes each evaluation cell with 5% probability using seed 20260822 plus batch offset, shared across models and lags. It does not simulate correlated outages. Model seed 20260822.

| Lag (days) | Extra mask | RF hits | Blend hits | RF hits lost | New hits |
|---:|---:|---:|---:|---:|---:|
| 0 | 0% | 1 | 1 | 1 | 1 |
| 0 | 5% | 2 | 1 | 2 | 1 |
| 7 | 0% | 4 | 3 | 1 | 0 |
| 7 | 5% | 3 | 2 | 1 | 0 |
| 30 | 0% | 1 | 1 | 1 | 1 |
| 30 | 5% | 2 | 1 | 1 | 0 |

Every row reuses the same 13 failures in 400 cases, 40 checks. Uniform selection expects 1.3 hits. The six rows are dependent stress scenarios. Per-window average precision and paired changes are in [windows.csv](windows.csv). Small counts, overlapping histories, previous model selection on development data and a single primary mask realization limit inference. No basis to change RF or claim validated RF superiority. No equipment or LOT identity is inferred from anonymous SECOM features.

### Follow-up check across masks

After the first six comparisons, vary only the locations of the 5% extra missing cells using the original seed formula plus 1,000 times the run number from 0 to 19. Run 0 repeats the original mask. [All 60 paired rows](mask_runs.csv) reuse the same 400 cases, so this measures sensitivity to missingness on these batches only.

| Label delay | Blend wins | Ties | Blend losses |
|---:|---:|---:|---:|
| 0 days | 5 | 3 | 12 |
| 7 days | 0 | 1 | 19 |
| 30 days | 4 | 9 | 7 |

The blend can win with some masks. Seven-day delay is the clearest weakness here. Do not read these counts as win rates on future LOTs.

## Does spreading post-test review across LOTs help?

WM-811K has 811,457 maps, 46,293 distinct LOT strings and unique (LOT, wafer index) pairs. Select evaluation LOTs where SHA-256 of UTF-8 `fabguard-v1-lot/` plus LOT, read as a big-endian integer, is divisible by five. Reserve the other 37,050 LOTs. No model fitting. Ignore original Training/Test grouping for this separate descriptive experiment. The 9,243 evaluation LOTs contain 162,549 maps. Of 34,903 labeled maps, exclude all 2,272 with repeated raw cell bytes anywhere in the release, conservatively ignoring shape. This retrospective filter uses the full release. It cannot detect all near-duplicates or establish physical independence.

Rank by failed die fraction (2 among 1 or 2) descending, breaking ties by LOT string and wafer index. Compare that pooled order with first taking each LOT's top map, then each second map, and so on, retaining the pooled order within each pass. Budget is floor(10% of eligible maps). The endpoint is any named defect pattern versus none. The score and label describe the same finished map. This is retrospective post-test review with no prospective prediction or independent validation of V1.

| Labeled subset | Pooled | By LOT |
|---|---:|---:|
| Selected out of 32,631 | 3,263 | 3,263 |
| Pattern hits out of 4,556 | 1,436 | 1,681 |
| Positive LOTs reached out of 1,564 | 677 | 1,324 |
| Center hits out of 720 | 471 | 319 |
| Donut hits out of 139 | 107 | 44 |

721 of 2,169 LOTs gain hits, 156 lose hits and one LOT loses 18. Coverage is partly mechanical. Changing the mix of defect types may harm priorities. See [lot_results.json](lot_results.json) for all classes.

**Sensitivity added after the first comparison.** Rank before filtering for label availability. Among 132,887 non-repeated maps, each method selects 13,288. Known hits are 1,260 and 1,288, with 10,917 and 10,367 unknown outcomes. Of 29,662 repeated maps excluded from this evaluation, 27,390 were unlabeled. The two selections share 3,016 unknowns. Cancel shared maps, subtract unknown pooled-only selections from the known difference for the lower bound and add unknown spread-only selections for the upper bound. The possible difference spans −7,873 to +7,379 hits. Keeping repeats too gives −10,471 to +9,913. These are identification bounds, not confidence intervals. The direction remains unresolved.

A focused falsification test would blind the reviewers to selection method and adjudicate the 7,901 pooled-only and 7,351 spread-only unknown maps, or probability-sample each group and weight back to its population. For this fixed cohort the hit advantage disappears if the pooled-only unknowns contain at least 28 more positives. This test cannot validate prospective use.

Keep current behavior. Before reconsidering, freeze one policy and resource budget, define tool and class loss limits with process owners, then evaluate new dated LOTs with equipment IDs, true measurement and label release times, and independent reference labels including unselected wafers. Pair comparisons by LOT and time block. Stop for leakage or a breached loss limit. Neither source supplies that full evidence.

## Verification scope

CI regenerates two independent synthetic fixtures. The SECOM test runs preprocessing, both model families (five RF trees for speed), the replay and mask aggregation. It checks the known ranking, cutoff and budget on a deliberately separable input. The map test runs static extraction through LOT selection and paired bounds on a tiny byte stream. The saved table checks are separate regression checks. Full public datasets stay outside CI. Compare regenerated full results using the commands below.

The replay copies the three files into a private temporary directory before the standard loader validates and reads them. The map reader streams the input once to a private temporary file, checks its digest and uses those same bytes for both the numeric columns and the opcode scan. Allow at least 2.1 GB of free temporary disk space for that step.

## Reproduce locally

Use [UCI SECOM](https://archive.ics.uci.edu/dataset/179/secom) with its three official files and [WM-811K mirror](https://www.kaggle.com/datasets/qingyi/wm811k-wafer-map) with LSWMD.pkl. Obtain the inputs separately subject to source terms. No redistribution or rights conclusion. SECOM uses the repository hash checks. The WM reader pins SHA-256 to `1d04fccb3dd3176b276878b926b20fead7e077c5751e4d353ea9741a5e7b5c65` and scans that layout statically with pickletools, without unpickling. Allow several GB of memory. Run from repository root with existing dependencies. Tested with Python 3.12.16, numpy 2.3.5, pandas 2.2.3 and scikit-learn 1.8.0.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1
d=research/inspection_audit_20261227
python "$d/test_research.py"
python -m unittest discover -s tests -p test_inspection_audit.py -v
python "$d/replay.py" /path/to/secom > /tmp/windows.csv
diff -u "$d/windows.csv" /tmp/windows.csv
python "$d/replay.py" /path/to/secom --stress > /tmp/mask_runs.csv
diff -u "$d/mask_runs.csv" /tmp/mask_runs.csv
python "$d/maps.py" /path/to/LSWMD.pkl > /tmp/lot_results.json
diff -u "$d/lot_results.json" /tmp/lot_results.json
```

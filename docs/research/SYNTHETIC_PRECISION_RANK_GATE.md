# Conditional mixed-precision inspection ranking

This standalone research example illustrates a decision boundary for prioritizing a fixed number of inspections when low-precision scores can change the order. It is not a quantized-model benchmark, a deployed inspection policy, or a certificate for floating-point error bounds.

## Contract

For each of N rows, suppose independently established inclusive bounds contain its finite binary64 reference score. Compute the Kth largest lower bound L. At least K reference scores are at least L, so any row with upper bound below L cannot be in the reference top K. Include every row with upper bound at least L, including ties. Score the candidates with the same reference callback and sort descending by score, then ascending by row index.

- `interval_reference`: a complete top K, conditional on valid bounds for **every** row and consistent reference scores across callback batches.
- `full_reference`: all reference rows scored within the capacity after missing, invalid or visibly violated bounds.
- `hold`: no returned ranking when the capacity or reference calculation is insufficient. Failed callbacks still consume attempted row count.

The offline API accepts N from 1 to 100,000, built-in list/tuple vectors of finite floats or integers exactly representable as binary64, and a callback returning the same vector types. It rejects nonrepresentable integers rather than silently rounding them. `bounds_verified=True` is a caller assertion, not independent proof; a violated bound on a skipped row is not detectable. A changing callback or incorrect bound can defeat the conditional guarantee. Use full reference when independent evidence is missing, otherwise hold if the capacity is insufficient. Row count does not account for generating bounds, preprocessing, latency, energy or cost.

## Run the example

From the repository root, with Python 3.10 or newer (standard library only):

```sh
python -B scripts/synthetic_precision_rank_gate.py
python -B -m unittest discover -s tests -p test_synthetic_precision_rank_gate.py -v
```

The fixed four-row example uses artificial reference scores `[2.0625, 2.1875, 1.0, 0.5]` and a scalar step of 0.5. Rounded codes `[4, 4, 2, 1]` tie the first two rows; the quantized tie rule selects row 0 while the reference selects row 1. No clipping occurs; the half-step bounds are exact for these dyadic values. With capacity two, the candidate set contains both tied rows and recovers row 1. With capacity one, the gate holds and does not return a partial selection.

The targeted tests include 500 deterministic seeded interval scenarios and an exhaustive finite grid of 20,736 three-row cases (27 score combinations, 8 lower-radius combinations, 8 upper-radius combinations, 3 K values, 4 capacities). They compare any returned order to the reference, check attempted row counts and hold decisions, and demonstrate an intentionally false bound on an unscored row as a negative control. These are software checks under a finite artificial contract, not measured defects, independent manufacturing samples, or validation of actual INT8 model arithmetic.

No raw dataset, external data, prior private experiment output, trained model, calibration procedure, or third-party code is included. The script changes no production model or web page.

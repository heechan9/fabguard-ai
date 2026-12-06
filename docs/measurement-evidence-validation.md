# Measurement evidence validation

A review checklist for optional measurement evidence. It does not change the inspection queue, software defaults, or acceptance criteria.

## Before computing a comparison

1. Verify units independently of the comparison. For example, 1 mA and 0.001 A represent the same current. A relative difference can remain unchanged when both inputs have the same incorrect scale, so test absolute values as well as ratios.
2. Distinguish instrument settings from point-level readings and status. If a point needed for a comparison has unknown status or hit an instrument limit, withhold the comparison for that interval. Do not bridge the affected point by silently using farther neighbors.
3. Retain acquisition direction and keep each occurrence of a turning point in its original sweep. Align points by their voltage and acquisition context, not by array index alone.
4. Confirm that specimen, location, conditions, and availability before the decision are known. A matching voltage does not prove two measurements came from the same specimen. Keep unmatched observations separate.
5. Treat agreement between two readings as a consistency check, not proof of instrument accuracy. A common offset can affect both readings.

## Before comparing models

- For a curve reconstruction experiment, hide the complete target curve before choosing features, parameters, or preprocessing. Compare with a simple and a stronger interpolation baseline on the same points.
- To evaluate on new specimens, keep all repeats from a specimen together and hold out entire manufacturing lots where applicable. For defect prediction, use independently established outcomes and only features available at decision time.
- With a fixed inspection budget, report cases found by both methods, found only by the candidate, found only by the baseline, and missed by both. Keep recheck effort and missing outcomes visible separately.

## Worked example (fictional records only)

Suppose an engineer reviews devices at 10:00. A reading taken at 09:58 is available in the review system at 09:59. A second reading is taken at 09:57 but is not available until 10:02. Only the first reading can be considered for the 10:00 decision, provided its unit, sweep direction, measurement status, and device and pad identifiers are known. A separately established reference outcome obtained later can be used to evaluate the decision, but not as a model input at 10:00.

If the required point status is missing, record **needs recheck**. Do not count it as pass or fail or silently drop it from the intake total. For example, with three fictional intake records, two eligible comparisons and one withheld comparison are reported as **2 compared / 3 received, 1 withheld**. Those numbers describe data readiness, not a defect detection rate.

These rules describe an offline research protocol. This note contains no lab data, performance claims, or changes to production behavior.

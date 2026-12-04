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

These rules describe an offline research protocol. This note contains no lab data, performance claims, or changes to production behavior.

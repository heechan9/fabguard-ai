# Read-only QMS source-layout candidate

The small, standalone diagnostic in `fabguard.integrations.qms_source_layout`
checks a text stream with explicit Time / Time Relative [s] / Ion Current [A]
triplets and channel labels. It distinguishes declared finite pairs, blank
slots, malformed slots, time reversals and undeclared nonempty overflow.
It refuses to guess extra-channel identities or to fill missing data.

- `HOLD`: unexpected overflow, malformed slots, reversal, no data rows or an
  empty declared channel (after a complete header).
- `PARTIAL_DECLARED_ONLY`: only declared fields, with blank slots.
- `DECLARED_LAYOUT_ONLY`: declared layout, not physical validation.
- An incomplete eight-row header, invalid declared column triplets or channel
  labels, and unit mismatches raise an error. The preceding metadata rows
  are not semantically validated.

All three statuses keep model input approval, calibration, absolute time
and wafer identity unverified. Relative time is not calendar chronology.
Ion current in mass spectrometry is not device I–V. No production model,
inspection ranking, performance claim, dataset, or raw measurement is included.

Public context: [TU/e LiHMDS ALD dataset](https://doi.org/10.4121/06bf96d9-18a7-4738-a1d8-efa8abbc7154.v1)
describes QMS, ellipsometry, and XPS data. Measurement chains must be qualified
before any cross-source comparison; differently exposed films are not pure
instrument error. Synthetic tests only are included in this repository.

Run: `PYTHONPATH=src python -m unittest discover -s tests -p test_qms_source_layout.py -v`.

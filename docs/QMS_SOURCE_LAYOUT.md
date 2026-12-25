# Read-only QMS source-layout candidate

The small, standalone diagnostic in `fabguard.integrations.qms_source_layout`
checks an iterable of text lines (not bytes), preserving line terminators as in
text-file iteration with CR, LF, or CRLF line endings. Other Unicode line
separators are not supported as record delimiters. The input declares explicit
Time / Time Relative [s] / Ion Current [A] triplets and channel labels. It distinguishes declared finite pairs, blank
slots, malformed slots, time reversals and undeclared nonempty overflow.
It refuses to guess extra-channel identities or to fill missing data.

- `HOLD`: unexpected overflow, malformed slots, reversal, no data rows or an
  empty declared channel (after a complete header).
- `PARTIAL_DECLARED_ONLY`: only declared fields, with blank slots.
- `DECLARED_LAYOUT_ONLY`: declared layout, not physical validation.
- An incomplete eight-row header, invalid declared column triplets or channel
  labels, and unit mismatches raise an error. The preceding metadata rows
  are not semantically validated or returned. Channel labels that differ only
  in surrounding whitespace are rejected.

Diagnostics also report completely blank data rows and whether the final data
line lacks a line terminator; these are descriptive only and do not certify
file completeness. Blank rows also count as blank slots and can change the
layout status; the unterminated-line flag alone does not change it. Position is trusted as declared
by the exporter; short rows cannot recover omitted leading fields. Blank slots
may be interior gaps or ragged endings. Equal relative times are permitted;
duplicate detection is not performed. Relative-time reversals count only
comparisons between successive complete valid pairs in a channel; malformed
slots are not trusted for ordering. The absolute Time field is only checked
for nonblank content. Callers own text decoding and input/size limits.

All three statuses keep model input approval, calibration, absolute time
and wafer identity unverified. Relative time is not calendar chronology.
Ion current in mass spectrometry is not device I–V. No production model,
inspection ranking, performance claim, dataset, or raw measurement is included.

Public context: [TU/e LiHMDS ALD dataset](https://doi.org/10.4121/06bf96d9-18a7-4738-a1d8-efa8abbc7154.v1)
describes QMS, ellipsometry, and XPS data. Measurement chains must be qualified
before any cross-source comparison; differently exposed films are not pure
instrument error. Synthetic tests only are included in this repository.

Run: `PYTHONPATH=src python -m unittest discover -s tests -p test_qms_source_layout.py -v`.

"""Read-only diagnostics for an explicitly declared tabular QMS export.

This is an input-layout check, not a QMS calibration, wafer I–V parser,
or a predictor. Undeclared columns are not assigned to a channel.
"""
from math import isfinite

TRIPLET = ("Time", "Time Relative [s]", "Ion Current [A]")


def audit_qms_layout(lines):
    """Inspect one text stream, preserving declared channel order.

    Missing declared triplets and nonempty overflow are counted separately.
    Relative-time reversals compare successive complete valid pairs only;
    malformed slots are not trusted for ordering.
    No absolute chronology, recipe identity, or calibration is inferred.
    """
    rows = iter(lines)
    try:
        header = [next(rows).rstrip("\r\n").split("\t") for _ in range(8)]
    except StopIteration as exc:
        raise ValueError("incomplete QMS header") from exc
    cols = header[7]
    while cols and cols[-1] == "":
        cols.pop()
    if not cols or len(cols) % 3 or any(
        tuple(cols[i:i + 3]) != TRIPLET for i in range(0, len(cols), 3)
    ):
        raise ValueError("unexpected QMS columns or units")
    width = len(cols)
    names = header[6]
    if len(names) < width or any(names[width:]):
        raise ValueError("channel label/header width mismatch")
    labels = [names[i + 2] for i in range(0, width, 3)]
    if len({name.strip() for name in labels}) != len(labels) or any(not name.strip() for name in labels) or any(
        names[i] or names[i + 1] for i in range(0, width, 3)
    ):
        raise ValueError("unexpected QMS channel label layout")
    channels = [
        dict(label=label, finite_pairs=0, blank_slots=0,
             malformed_slots=0, relative_time_reversals=0)
        for label in labels
    ]
    last = [None] * len(labels)
    overflow_rows = overflow_nonempty_fields = overflow_occupied_triplets = 0
    row_count = blank_rows = 0
    final_line_unterminated = False
    for line in rows:
        row_count += 1
        final_line_unterminated = not line.endswith(("\r", "\n"))
        fields = line.rstrip("\r\n").split("\t")
        if not any(value.strip() for value in fields):
            blank_rows += 1
        overflow = fields[width:]
        nonempty = sum(bool(value.strip()) for value in overflow)
        if nonempty:
            overflow_rows += 1
            overflow_nonempty_fields += nonempty
            overflow_occupied_triplets += sum(
                any(value.strip() for value in overflow[i:i + 3])
                for i in range(0, len(overflow), 3)
            )
        for j, channel in enumerate(channels):
            trio = (fields[j * 3:j * 3 + 3] + ["", "", ""])[:3]
            if not any(value.strip() for value in trio):
                channel["blank_slots"] += 1
                continue
            try:
                relative, current = map(float, trio[1:])
                valid = bool(trio[0].strip()) and isfinite(relative) and isfinite(current)
            except ValueError:
                valid = False
            if not valid:
                channel["malformed_slots"] += 1
                continue
            if last[j] is not None and relative < last[j]:
                channel["relative_time_reversals"] += 1
            last[j] = relative
            channel["finite_pairs"] += 1
    invalid = (
        overflow_rows > 0
        or not row_count
        or any(c["malformed_slots"] or c["relative_time_reversals"]
               or not c["finite_pairs"] for c in channels)
    )
    status = "HOLD" if invalid else (
        "PARTIAL_DECLARED_ONLY" if any(c["blank_slots"] for c in channels)
        else "DECLARED_LAYOUT_ONLY"
    )
    return dict(status=status, row_count=row_count, declared_channels=channels,
                blank_rows=blank_rows, final_line_unterminated=final_line_unterminated,
                overflow_rows=overflow_rows,
                overflow_nonempty_fields=overflow_nonempty_fields,
                overflow_occupied_triplets=overflow_occupied_triplets,
                calibration_verified=False, absolute_time_verified=False,
                wafer_identity_verified=False, model_input_approved=False)

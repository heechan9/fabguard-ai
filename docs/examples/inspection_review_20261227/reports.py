"""Offline summaries for fictional inspection reports. Python 3.10+."""

from datetime import datetime
from math import isfinite
import re
from statistics import mean


STAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d"
    r"(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)"
)


def report_time(value):
    """Parse a valid timestamp in the report format with a known UTC offset."""
    if not isinstance(value, str) or not STAMP.fullmatch(value) or value.endswith("-00:00"):
        raise ValueError("expected a timezone-qualified report timestamp")
    return datetime.fromisoformat(value)


def method_summary(rows):
    """Compare methods on one synthetic grid, using paired trials.

    The generator supplies one record per (trial_id, method) for every
    combination. Each record is either 'ok' with a finite absolute error
    or 'hold' with no measurement. Method names are strings.
    """
    groups = {}
    for row in rows:
        groups.setdefault(row["method"], []).append(row)
    result = {}
    for method, group in sorted(groups.items()):
        errors = [r["absolute_error"] for r in group if r["status"] == "ok"]
        result[method] = {
            "ok": len(errors),
            "hold": len(group) - len(errors),
            "mean_error": mean(errors) if errors else None,
        }
    return result


def channel_summary(slots):
    """Report malformed slots and relative-time reversals for one channel.

    Input consists of (time, current) pairs in acquisition order. The
    fields are text. Neither absolute chronology nor calibration is inferred.
    """
    last = None
    malformed = reversals = count = 0
    for slot in slots:
        try:
            relative, current = map(float, slot)
            valid = isfinite(relative) and isfinite(current)
        except ValueError:
            valid = False
        if not valid:
            malformed += 1
            continue
        if last is not None and relative < last:
            reversals += 1
        last = relative
        count += 1
    status = "HOLD" if malformed or reversals or not count else "DECLARED_ONLY"
    return {"status": status, "malformed": malformed, "reversals": reversals}

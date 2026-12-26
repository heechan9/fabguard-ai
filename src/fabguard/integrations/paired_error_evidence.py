"""Opt-in paired absolute-error evidence audit; never approves model input.

The caller declares a planned roster, a group for each case, and all three
values in the same integer unit. This does not authenticate those declarations.
"""
from fractions import Fraction

MAX_ROWS = 1000
MAX_MAGNITUDE = 10**12


def _identifier(value):
    return (isinstance(value, str) and 0 < len(value) <= 128
            and value == value.strip() and value.isprintable())


def _value(value):
    return value is None or (type(value) is int and abs(value) <= MAX_MAGNITUDE)


def _fraction(value):
    return {"numerator": value.numerator, "denominator": value.denominator}


def _summary(planned, values):
    # Every element comes from one complete paired case; never compare
    # separately filtered reference/baseline/candidate lists.
    a = [abs(baseline - reference) for reference, baseline, candidate in values]
    b = [abs(candidate - reference) for reference, baseline, candidate in values]
    n = len(a)
    return {
        "planned": planned, "paired": n, "withheld": planned - n,
        "baseline_abs_sum": sum(a), "candidate_abs_sum": sum(b),
        "baseline_mae": _fraction(Fraction(sum(a), n)) if n else None,
        "candidate_mae": _fraction(Fraction(sum(b), n)) if n else None,
        "baseline_max_abs": max(a) if n else None,
        "candidate_max_abs": max(b) if n else None,
        "improved": sum(y < x for x, y in zip(a, b)),
        "tied": sum(y == x for x, y in zip(a, b)),
        "worsened": sum(y > x for x, y in zip(a, b)),
        "worsened_abs_delta_sum": sum(max(0, y-x) for x, y in zip(a, b)),
        "max_case_worsening": max((max(0, y-x) for x, y in zip(a, b)), default=None),
        "improved_abs_delta_sum": sum(max(0, x-y) for x, y in zip(a, b)),
    }


def audit_paired_errors(roster, records, *, unit):
    """Summarize identical-case paired errors and group harm.

    Roster: 1..1000 dicts with exactly case_id/group_id.
    Records: 0..1000 dicts with exactly case_id/group_id/reference/baseline/
    candidate. Missing values are explicit None; missing roster rows are held.
    Values are bounded integers in one declared unit; booleans are invalid.
    Invalid/duplicate/unplanned/mismatched records raise ValueError.
    All metrics are on complete pairs only, including per-group metrics.
    The full-cohort macro mean is withheld when any planned pair is absent.
    """
    if not _identifier(unit):
        raise ValueError("unit must be declared")
    if not isinstance(roster, (list, tuple)) or not 1 <= len(roster) <= MAX_ROWS:
        raise ValueError("expected 1..1000 planned cases")
    if not isinstance(records, (list, tuple)) or len(records) > MAX_ROWS:
        raise ValueError("expected 0..1000 records")
    expected = {}
    groups = {}
    for row in roster:
        if not isinstance(row, dict) or set(row) != {"case_id", "group_id"}:
            raise ValueError("invalid roster schema")
        key, group = row["case_id"], row["group_id"]
        if not _identifier(key) or not _identifier(group) or key in expected:
            raise ValueError("invalid or duplicate planned case")
        expected[key] = group
        groups[group] = groups.get(group, 0) + 1

    seen = set()
    paired = {g: [] for g in groups}
    fields = ("reference", "baseline", "candidate")
    received = dict.fromkeys(groups, 0)
    null_fields = {g: dict.fromkeys(fields, 0) for g in groups}
    for row in records:
        if not isinstance(row, dict) or set(row) != {"case_id", "group_id", *fields}:
            raise ValueError("invalid record schema")
        key, group = row["case_id"], row["group_id"]
        if not _identifier(key) or not _identifier(group):
            raise ValueError("invalid record identifier")
        if key in seen or key not in expected or expected[key] != group:
            raise ValueError("duplicate, unplanned or group-mismatched case")
        seen.add(key)
        received[group] += 1
        vals = tuple(row[k] for k in fields)
        if not all(_value(v) for v in vals):
            raise ValueError("expected bounded integer or None")
        for field, value in zip(fields, vals):
            null_fields[group][field] += int(value is None)
        if not any(v is None for v in vals):
            paired[group].append(vals)

    summaries = {g: _summary(groups[g], paired[g]) for g in sorted(groups)}
    for g, summary in summaries.items():
        summary.update(received=received[g], missing_rows=groups[g]-received[g],
                       incomplete_rows=received[g]-summary["paired"],
                       null_fields=null_fields[g])
    total = _summary(len(expected), [v for g in sorted(groups) for v in paired[g]])
    incomplete_rows = len(seen)-total["paired"]
    total.update(received=len(seen), missing_rows=len(expected)-len(seen),
                 incomplete_rows=incomplete_rows,
                 null_fields={f: sum(v[f] for v in null_fields.values()) for f in fields})
    complete = total["paired"] == total["planned"]
    macro = None
    if complete:
        macro = {}
        for key in ("baseline", "candidate"):
            mean = sum(Fraction(v[f"{key}_abs_sum"], v["paired"])
                       for v in summaries.values()) / len(summaries)
            macro[f"{key}_mae"] = _fraction(mean)
    degraded_groups = [g for g, v in summaries.items()
                       if v["candidate_abs_sum"] > v["baseline_abs_sum"]]
    reasons = ["independent_measurement_review_required"]
    if not complete:
        reasons.append("incomplete_planned_pairs")
    if not total["paired"]:
        reasons.append("no_complete_pair")
    if degraded_groups:
        reasons.append("paired_group_mean_worsened")
    if total["worsened"]:
        reasons.append("paired_case_worsened")
    return {
        "status": "HOLD", "model_input_approved": False,
        "unit": unit, "reasons": reasons, "declared_roster_complete": complete,
        "missing_rows": len(expected) - len(seen),
        "incomplete_rows": incomplete_rows,
        "paired_only_total": total, "paired_only_by_group": summaries,
        "paired_only_worsened_mean_groups": degraded_groups,
        "complete_roster_group_equal_mae": macro,
    }

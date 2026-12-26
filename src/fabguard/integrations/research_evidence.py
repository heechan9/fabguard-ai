"""Read-only evidence diagnostics. No decision or model approval is returned.

The contracts work on caller declarations; they do not authenticate evidence.
Only fabricated fixtures are included with this module.
"""
from datetime import datetime
from fractions import Fraction
from itertools import combinations
import re

HEXSHA = re.compile(r"[0-9a-f]{64}")
HEXDHASH = re.compile(r"[0-9a-f]{16}")
# Keep clock hours portable: Python 3.14 also parses ISO end-of-day 24:00.
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T(?:[01][0-9]|2[0-3]):\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
SPLITS = ("train", "test", "validation")
THRESHOLDS = (0, 2, 4, 8, 16)
MAX_ROWS = 1000


def _identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 256 and value == value.strip() and value.isprintable()


def _integer(value, *, minimum=0):
    return type(value) is int and minimum <= value <= 10**12


def _hold(reasons, **fields):
    return {"status": "HOLD", "reasons": sorted(set(reasons)),
            "model_input_approved": False, **fields}


def audit_sem_scale(calibration):
    """Check declared independent-axis physical pitch intervals, never calibrate.

    Units: physical length and uncertainty in nm; pitch and uncertainty in
    pm/pixel; center-to-center pixel span and uncertainty in pixels.
    A reference string is only a declaration, not a verified certificate.
    """
    if not isinstance(calibration, dict):
        return _hold(["missing_calibration"], axes_checked=0)
    reasons = []
    checked = 0
    if not _identifier(calibration.get("reference_id")):
        reasons.append("missing_calibration_reference")
    if calibration.get("span_convention") != "center_to_center":
        reasons.append("unknown_span_convention")
    axes = calibration.get("axes")
    if not isinstance(axes, dict) or set(axes) != {"x", "y"}:
        return _hold(reasons + ["missing_axis_declarations"], axes_checked=0)
    for axis in ("x", "y"):
        item = axes[axis]
        fields = ("length_nm", "length_uncertainty_nm", "span_px",
                  "span_uncertainty_px", "pitch_pm_per_px", "pitch_uncertainty_pm_per_px")
        if not isinstance(item, dict) or any(not _integer(item.get(f)) for f in fields):
            reasons.append(f"{axis}_invalid_declaration")
            continue
        length, du, span, ds, pitch, dp = (item[f] for f in fields)
        if min(length-du, span-ds, pitch-dp) <= 0:
            reasons.append(f"{axis}_nonpositive_interval")
            continue
        # Integer input and exact ratios, so no rounded endpoint comparison.
        inferred_min = Fraction(1000 * (length-du), span+ds)
        inferred_max = Fraction(1000 * (length+du), span-ds)
        checked += 1
        if inferred_min > pitch+dp or inferred_max < pitch-dp:
            reasons.append(f"{axis}_inconsistent_pitch_interval")
    if not reasons:
        reasons.append("independent_calibration_review_required")
    return _hold(reasons, axes_checked=checked)


def audit_image_lineage(records):
    """Compare declared decoded-image digests and optional 64-bit fingerprints.

    Counts refer to cross-split row pairs, not physical boards or clusters.
    A fingerprint match is merely a candidate, and no threshold is calibrated.
    Hash construction, image decoding and IDs are supplied by the caller.
    """
    if not isinstance(records, (list, tuple)) or not 1 <= len(records) <= MAX_ROWS:
        raise ValueError("expected 1..1000 image records")
    seen = set()
    missing_identity = 0
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("expected image record")
        row_id = record.get("record_id")
        if not _identifier(row_id) or row_id in seen:
            raise ValueError("invalid or duplicate record_id")
        seen.add(row_id)
        if record.get("split") not in SPLITS:
            raise ValueError("invalid split")
        sha = record.get("decoded_sha256")
        dhash = record.get("dhash64")
        if not isinstance(sha, str) or not HEXSHA.fullmatch(sha):
            raise ValueError("invalid decoded_sha256")
        if dhash is not None and (not isinstance(dhash, str) or not HEXDHASH.fullmatch(dhash)):
            raise ValueError("invalid dhash64")
        for field in ("board_id", "capture_id"):
            value = record.get(field)
            if value is None:
                missing_identity += 1
            elif not _identifier(value):
                raise ValueError(f"invalid {field}")
    pairs = exact = board = capture = fingerprint_unavailable = 0
    counts = dict.fromkeys(THRESHOLDS, 0)
    for a, b in combinations(records, 2):
        if a["split"] == b["split"]:
            continue
        pairs += 1
        for field in ("board_id", "capture_id"):
            if a.get(field) is not None and a.get(field) == b.get(field):
                if field == "board_id":
                    board += 1
                else:
                    capture += 1
        if a["decoded_sha256"] == b["decoded_sha256"]:
            exact += 1
            continue
        if a.get("dhash64") is None or b.get("dhash64") is None:
            fingerprint_unavailable += 1
            continue
        distance = (int(a["dhash64"], 16) ^ int(b["dhash64"], 16)).bit_count()
        for threshold in THRESHOLDS:
            counts[threshold] += int(distance <= threshold)
    reasons = ["independent_lineage_review_required"]
    if missing_identity:
        reasons.append("missing_parent_or_board_identity")
    if not pairs:
        reasons.append("no_cross_split_pairs")
    if exact:
        reasons.append("declared_exact_overlap")
    if board or capture:
        reasons.append("declared_identity_overlap")
    if fingerprint_unavailable:
        reasons.append("missing_fingerprint_for_nonexact_pair")
    if counts[16]:
        reasons.append("unverified_similarity_candidates")
    return _hold(reasons, cross_split_pairs=pairs, declared_exact_pairs=exact,
                 declared_shared_board_pairs=board, declared_shared_capture_pairs=capture,
                 missing_identity_fields=missing_identity,
                 nonexact_pairs_without_fingerprint=fingerprint_unavailable,
                 nonexact_pairs_with_fingerprint=pairs-exact-fingerprint_unavailable,
                 nonexact_candidate_pairs=counts)


def _timestamp(value):
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value) or value.endswith("-00:00"):
        raise ValueError("timestamp must be a timezone-qualified ISO string")
    # Python 3.10 accepts a numeric UTC offset and 3 or 6 fraction digits.
    # Preserve the same instant for every accepted lexical form.
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    value = re.sub(r"\.([0-9]{1,6})(?=[+-])",
                   lambda match: "." + match.group(1).ljust(6, "0"), value)
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("timezone required")
    return parsed


def audit_completed_lot_snapshot(records, decision_at):
    """Audit declarations for one proposed completed-LOT decision snapshot.

    Requires wafer and LOT completion plus actual declared feature/LOT-record
    availability by the decision timestamp. Unknown or inconsistent times remain
    withheld. This does not rank wafers or certify any arrival/label history.
    """
    decision = _timestamp(decision_at)
    if not isinstance(records, (list, tuple)) or not 1 <= len(records) <= MAX_ROWS:
        raise ValueError("expected 1..1000 snapshot records")
    seen = set()
    evaluated = []
    lot_times = {}
    conflict_lots = set()
    fields = ("wafer_completed_at", "features_available_at", "lot_completed_at",
              "lot_completion_available_at")
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("expected snapshot record")
        wafer = record.get("wafer_id")
        lot = record.get("lot_id")
        if not _identifier(wafer) or wafer in seen or not _identifier(lot):
            raise ValueError("invalid or duplicate wafer or invalid LOT")
        seen.add(wafer)
        reasons = []
        times = {}
        for field in fields:
            value = record.get(field)
            if value is None:
                reasons.append("missing_" + field)
                continue
            times[field] = _timestamp(value)
            if times[field] > decision:
                reasons.append("future_" + field)
        if "wafer_completed_at" in times and "lot_completed_at" in times and times["wafer_completed_at"] > times["lot_completed_at"]:
            reasons.append("wafer_completed_after_lot")
        if "lot_completed_at" in times and "lot_completion_available_at" in times:
            lt = times["lot_completed_at"]
            la = times["lot_completion_available_at"]
            if la < lt:
                reasons.append("lot_record_available_before_closure")
        for field in ("lot_completed_at", "lot_completion_available_at"):
            if field in times:
                key = (lot, field)
                if key in lot_times and lot_times[key] != times[field]:
                    conflict_lots.add(lot)
                lot_times[key] = times[field]
        evaluated.append((lot, reasons))
    for lot, reasons in evaluated:
        if lot in conflict_lots:
            reasons.append("conflicting_lot_closure_declarations")
    withheld = sum(bool(reasons) for _, reasons in evaluated)
    reason_counts = {}
    for _, reasons in evaluated:
        for reason in reasons:
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
    return _hold(["independent_availability_review_required"] + list(reason_counts),
                 received=len(records), declaration_checks_passed=len(records)-withheld,
                 withheld=withheld, reason_counts=reason_counts)

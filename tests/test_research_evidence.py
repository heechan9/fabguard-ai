import copy
import unittest

from fabguard.integrations.research_evidence import (
    audit_sem_scale, audit_image_lineage, audit_completed_lot_snapshot,
)


def scale():
    axis = dict(length_nm=250, length_uncertainty_nm=0, span_px=125,
                span_uncertainty_px=0, pitch_pm_per_px=2000,
                pitch_uncertainty_pm_per_px=0)
    return dict(reference_id="fictional-reference", span_convention="center_to_center",
                axes={"x": dict(axis), "y": dict(axis)})


def image(row, split="train", sha="a", dhash="0"*16, board=None, capture=None):
    return dict(record_id=row, split=split, decoded_sha256=sha*64, dhash64=dhash,
                board_id=board, capture_id=capture)


def event(wafer="w1", lot="fictional-lot", **kwargs):
    row = dict(wafer_id=wafer, lot_id=lot, wafer_completed_at="2026-01-01T09:00:00Z",
               features_available_at="2026-01-01T09:10:00Z",
               lot_completed_at="2026-01-01T09:20:00Z",
               lot_completion_available_at="2026-01-01T09:30:00Z")
    row.update(kwargs)
    return row


DECISION = "2026-01-01T10:00:00Z"


class ScaleTests(unittest.TestCase):
    def test_matching_axes_never_approve(self):
        r = audit_sem_scale(scale())
        self.assertEqual(r["axes_checked"], 2)
        self.assertEqual(r["reasons"], ["independent_calibration_review_required"])
        self.assertFalse(r["model_input_approved"])

    def test_dpi_and_ocr_alone_hold(self):
        r = audit_sem_scale({"dpi": 300, "ocr_um": 1})
        self.assertIn("missing_axis_declarations", r["reasons"])
        self.assertEqual(r["axes_checked"], 0)

    def test_span_convention(self):
        x = scale()
        x["span_convention"] = "inclusive"
        self.assertIn("unknown_span_convention", audit_sem_scale(x)["reasons"])

    def test_axis_mismatch(self):
        x = scale()
        x["axes"]["y"]["pitch_pm_per_px"] = 1999
        self.assertIn("y_inconsistent_pitch_interval", audit_sem_scale(x)["reasons"])

    def test_exact_touching_interval(self):
        x = scale()
        x["axes"]["x"].update(pitch_pm_per_px=1999, pitch_uncertainty_pm_per_px=1)
        self.assertEqual(audit_sem_scale(x)["reasons"], ["independent_calibration_review_required"])

    def test_zero_lower_bound_and_bool(self):
        x = scale()
        x["axes"]["x"]["span_uncertainty_px"] = 125
        x["axes"]["y"]["length_nm"] = True
        r = audit_sem_scale(x)
        self.assertEqual(r["axes_checked"], 0)
        self.assertEqual(r["reasons"], ["x_nonpositive_interval", "y_invalid_declaration"])

    def test_missing_reference(self):
        x = scale()
        del x["reference_id"]
        self.assertIn("missing_calibration_reference", audit_sem_scale(x)["reasons"])

    def test_incomplete_axes(self):
        x = scale()
        del x["axes"]["y"]
        self.assertIn("missing_axis_declarations", audit_sem_scale(x)["reasons"])


class ImageTests(unittest.TestCase):
    def test_exact_and_near_do_not_double_count(self):
        a = image("a", board="b", capture="c")
        b = image("b", "test", board="b", capture="c")
        c = image("c", "test", sha="b", dhash="0000000000000003")
        r = audit_image_lineage([a,b,c])
        self.assertEqual(r["cross_split_pairs"], 2)
        self.assertEqual(r["declared_exact_pairs"], 1)
        self.assertEqual(r["declared_shared_board_pairs"], 1)
        self.assertEqual(r["declared_shared_capture_pairs"], 1)
        self.assertEqual(r["nonexact_candidate_pairs"], {0:0,2:1,4:1,8:1,16:1})
        self.assertEqual(r["missing_identity_fields"], 2)
        self.assertFalse(r["model_input_approved"])

    def test_hash_collision_is_only_candidate(self):
        r = audit_image_lineage([image("a"), image("b","test",sha="b")])
        self.assertEqual(r["declared_exact_pairs"], 0)
        self.assertEqual(r["nonexact_candidate_pairs"][0], 1)
        self.assertIn("unverified_similarity_candidates", r["reasons"])

    def test_unknown_fingerprint(self):
        r = audit_image_lineage([image("a"), image("b","test",sha="b",dhash=None)])
        self.assertEqual(r["nonexact_pairs_without_fingerprint"], 1)
        self.assertEqual(r["nonexact_pairs_with_fingerprint"], 0)

    def test_far_pair(self):
        r = audit_image_lineage([image("a"), image("b","test",sha="b",dhash="f"*16)])
        self.assertEqual(r["nonexact_pairs_with_fingerprint"], 1)
        self.assertEqual(r["nonexact_candidate_pairs"], dict.fromkeys((0,2,4,8,16),0))

    def test_same_split_not_compared(self):
        r = audit_image_lineage([image("a"),image("b")])
        self.assertEqual(r["cross_split_pairs"], 0)
        self.assertIn("no_cross_split_pairs", r["reasons"])

    def test_invalid_or_reused_record(self):
        for rows in ([image("a"),image("a","test")], [image("a", "other")],
                     [image("a", sha="g")], [image("a",dhash="123")],
                     [image("a",board=" ")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                audit_image_lineage(rows)

    def test_bound(self):
        with self.assertRaises(ValueError):
            audit_image_lineage([image(str(i)) for i in range(1001)])

    def test_permutation_and_pair_conservation(self):
        rows=[image("1"),image("2","test",sha="b",dhash=None),
              image("3","validation",sha="c"),image("4","validation")]
        a = audit_image_lineage(rows)
        self.assertEqual(a, audit_image_lineage(rows[::-1]))
        self.assertEqual(a["cross_split_pairs"], 5)
        self.assertEqual(a["cross_split_pairs"], a["declared_exact_pairs"] +
                         a["nonexact_pairs_without_fingerprint"] + a["nonexact_pairs_with_fingerprint"])


class SnapshotTests(unittest.TestCase):
    def test_complete_snapshot_stays_hold(self):
        r = audit_completed_lot_snapshot([event()], DECISION)
        self.assertEqual((r["received"],r["declaration_checks_passed"],r["withheld"]), (1,1,0))
        self.assertEqual(r["status"], "HOLD")
        self.assertFalse(r["model_input_approved"])

    def test_future_and_missing(self):
        rows=[event(),event("w2",lot="L2",features_available_at="2026-01-01T11:00:00Z"),
              event("w3",lot="L3",lot_completed_at=None,lot_completion_available_at=None)]
        r = audit_completed_lot_snapshot(rows, DECISION)
        self.assertEqual((r["received"],r["declaration_checks_passed"],r["withheld"]), (3,1,2))
        self.assertEqual(r["reason_counts"]["future_features_available_at"], 1)
        self.assertIn("missing_lot_completed_at", r["reasons"])

    def test_unclosed_lot(self):
        r = audit_completed_lot_snapshot([event(lot_completed_at="2026-01-01T11:00:00Z",
                            lot_completion_available_at="2026-01-01T11:30:00Z")], DECISION)
        self.assertIn("future_lot_completed_at", r["reasons"])
        self.assertIn("future_lot_completion_available_at", r["reasons"])

    def test_offset_and_equal_boundary(self):
        r = audit_completed_lot_snapshot([event(features_available_at="2026-01-01T19:00:00+09:00")], DECISION)
        self.assertEqual(r["declaration_checks_passed"], 1)

    def test_fractional_seconds_all_supported_precisions(self):
        for digits in ("1", "12", "123", "1234", "12345", "123456"):
            for offset in ("Z", "+00:00", "+09:00"):
                hour = "19" if offset == "+09:00" else "10"
                event_time = f"2026-01-01T{hour}:00:00.{digits}{offset}"
                equivalent = f"2026-01-01T10:00:00.{digits.ljust(6, '0')}+00:00"
                with self.subTest(digits=digits, offset=offset):
                    same = audit_completed_lot_snapshot(
                        [event(features_available_at=event_time)], equivalent)
                    self.assertEqual(same["declaration_checks_passed"], 1)
                    earlier = audit_completed_lot_snapshot(
                        [event(features_available_at=event_time)], DECISION)
                    self.assertIn("future_features_available_at", earlier["reasons"])

    def test_bad_order(self):
        r = audit_completed_lot_snapshot([event(lot_completed_at="2026-01-01T08:00:00Z",
                         lot_completion_available_at="2026-01-01T07:00:00Z")], DECISION)
        self.assertIn("lot_record_available_before_closure", r["reasons"])
        self.assertIn("wafer_completed_after_lot", r["reasons"])

    def test_conflict_holds_all_members_regardless_of_order(self):
        rows = [event(), event("w2",lot_completed_at="2026-01-01T09:21:00Z")]
        a = audit_completed_lot_snapshot(rows, DECISION)
        self.assertEqual(a, audit_completed_lot_snapshot(rows[::-1], DECISION))
        self.assertEqual(a["reason_counts"]["conflicting_lot_closure_declarations"], 2)

    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            audit_completed_lot_snapshot([event()], "2026-01-01T10:00:00")
        with self.assertRaises(ValueError):
            audit_completed_lot_snapshot([event(features_available_at="2026-01-01T09:00")], DECISION)

    def test_partial_conflict_holds_all_members(self):
        rows=[event(),event("w2",lot_completed_at="2026-01-01T09:21:00Z",
                            lot_completion_available_at=None)]
        r = audit_completed_lot_snapshot(rows, DECISION)
        self.assertEqual(r["withheld"], 2)
        self.assertEqual(r["reason_counts"]["conflicting_lot_closure_declarations"], 2)

    def test_ambiguous_timestamp_rejected(self):
        for value in ("2026-01-01 10:00:00Z", "2026-01-01T10:00Z",
                      "2026-01-01T10:00:00+99:99", "2026-01-01T10:00:00+00:60",
                      "2026-01-01T10:00:00-00:00"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit_completed_lot_snapshot([event()], value)

    def test_invalid_clock_hour_rejected_in_all_timestamp_fields(self):
        fields = ("wafer_completed_at", "features_available_at", "lot_completed_at",
                  "lot_completion_available_at")
        for hour in ("24", "25", "99"):
            for suffix in ("Z", "+00:00", "+09:00", "-05:30", ".000000Z"):
                value = f"2026-01-01T{hour}:00:00{suffix}"
                with self.subTest(field="decision_at", value=value):
                    with self.assertRaisesRegex(ValueError, "timezone-qualified ISO string"):
                        audit_completed_lot_snapshot([event()], value)
                for field in fields:
                    with self.subTest(field=field, value=value):
                        with self.assertRaisesRegex(ValueError, "timezone-qualified ISO string"):
                            audit_completed_lot_snapshot([event(**{field: value})], DECISION)

    def test_explicit_next_day_midnight_and_local_offset(self):
        row = event(wafer_completed_at="2026-01-01T23:59:59.999999Z",
                    features_available_at="2026-01-02T00:00:00Z",
                    lot_completed_at="2026-01-02T09:00:00+09:00",
                    lot_completion_available_at="2026-01-02T00:00:00+00:00")
        result = audit_completed_lot_snapshot([row], "2026-01-02T00:00:00Z")
        self.assertEqual(result["declaration_checks_passed"], 1)
        self.assertEqual(result["withheld"], 0)
        self.assertEqual(result["status"], "HOLD")
        self.assertFalse(result["model_input_approved"])
        previous = audit_completed_lot_snapshot([row], "2026-01-01T23:59:59.999999Z")
        self.assertEqual(previous["withheld"], 1)
        self.assertEqual(previous["reason_counts"], {
            "future_features_available_at": 1,
            "future_lot_completed_at": 1,
            "future_lot_completion_available_at": 1,
        })

    def test_duplicate_wafer_rejected(self):
        with self.assertRaises(ValueError):
            audit_completed_lot_snapshot([event(),event()], DECISION)

    def test_does_not_mutate_inputs(self):
        rows=[event()]
        before=copy.deepcopy(rows)
        audit_completed_lot_snapshot(rows, DECISION)
        self.assertEqual(rows, before)

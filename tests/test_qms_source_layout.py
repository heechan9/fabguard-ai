import unittest
from fabguard.integrations.qms_source_layout import audit_qms_layout

HEADER = ["meta\n"] * 6 + [
    "\t\tmass 1\t\t\tmass 2\t\n",
    "Time\tTime Relative [s]\tIon Current [A]\tTime\tTime Relative [s]\tIon Current [A]\t\n",
]


def audit(*rows):
    return audit_qms_layout(HEADER + list(rows))


class QMSLayoutTests(unittest.TestCase):
    def test_declared_channels(self):
        result = audit("date\t0\t1\tdate\t0\t2\n")
        self.assertEqual(result["status"], "DECLARED_LAYOUT_ONLY")
        self.assertEqual([c["finite_pairs"] for c in result["declared_channels"]], [1, 1])
        self.assertFalse(result["model_input_approved"])

    def test_supported_line_endings(self):
        for ending in ("\n", "\r", "\r\n"):
            with self.subTest(ending=repr(ending)):
                header = [row.rstrip("\r\n") + ending for row in HEADER]
                result = audit_qms_layout(header + ["date\t0\t1\tdate\t0\t2" + ending])
                self.assertEqual(result["status"], "DECLARED_LAYOUT_ONLY")
                self.assertFalse(result["final_line_unterminated"])
                self.assertEqual([c["finite_pairs"] for c in result["declared_channels"]], [1, 1])

    def test_unsupported_header_line_separator(self):
        header = HEADER.copy()
        header[-1] = header[-1].rstrip("\r\n").rstrip("\t") + "\u2028"
        with self.assertRaises(ValueError):
            audit_qms_layout(header)

    def test_undeclared_data_requires_hold(self):
        result = audit("date\t0\t1\tdate\t0\t2\t\t\t\tdate\t1\t3\n")
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["overflow_rows"], 1)
        self.assertEqual(result["overflow_nonempty_fields"], 3)
        self.assertEqual(result["overflow_occupied_triplets"], 1)
        self.assertEqual([c["finite_pairs"] for c in result["declared_channels"]], [1, 1])

    def test_extra_blank_fields_are_not_data(self):
        self.assertEqual(audit("date\t0\t1\tdate\t0\t2\t\t\n")["status"],
                         "DECLARED_LAYOUT_ONLY")

    def test_short_row_preserves_missingness(self):
        result = audit("date\t0\t1\tdate\t0\t2\n", "date\t1\t2\n")
        self.assertEqual(result["status"], "PARTIAL_DECLARED_ONLY")
        self.assertEqual(result["declared_channels"][1]["blank_slots"], 1)

    def test_missing_only_channel_holds(self):
        self.assertEqual(audit("date\t0\t1\n")["status"], "HOLD")

    def test_nonfinite_and_partial_slots_hold(self):
        for bad in ("date\tNaN\t1", "date\t1\tInf", "\t1\t1", "date\t0\t"):
            with self.subTest(bad=bad):
                result = audit(bad + "\tdate\t0\t2\n")
                self.assertEqual(result["status"], "HOLD")
                self.assertEqual(result["declared_channels"][0]["malformed_slots"], 1)

    def test_channel_time_reversal_holds(self):
        result = audit("date\t2\t1\tdate\t0\t2\n", "date\t1\t1\tdate\t1\t2\n")
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["declared_channels"][0]["relative_time_reversals"], 1)

    def test_malformed_slot_time_not_trusted_for_order(self):
        result = audit("date\t2\tbad\tdate\t0\t2\n",
                       "date\t1\t1\tdate\t1\t2\n")
        first = result["declared_channels"][0]
        self.assertEqual(first["malformed_slots"], 1)
        self.assertEqual(first["relative_time_reversals"], 0)
        self.assertEqual(result["status"], "HOLD")

    def test_empty_stream_holds(self):
        self.assertEqual(audit()["status"], "HOLD")

    def test_reject_wrong_units(self):
        bad = HEADER.copy()
        bad[-1] = bad[-1].replace("Ion Current [A]", "Ion Current [mA]")
        with self.assertRaises(ValueError):
            audit_qms_layout(bad)

    def test_reject_truncated_header(self):
        with self.assertRaises(ValueError):
            audit_qms_layout(HEADER[:7])

    def test_extra_label_rejected(self):
        bad = HEADER.copy()
        bad[-2] = bad[-2].replace("\t\n", "\tundeclared\n")
        with self.assertRaises(ValueError):
            audit_qms_layout(bad)

    def test_duplicate_labels_rejected(self):
        bad = HEADER.copy()
        bad[-2] = bad[-2].replace("mass 2", "mass 1")
        with self.assertRaises(ValueError):
            audit_qms_layout(bad)

    def test_whitespace_variant_labels_rejected(self):
        bad = HEADER.copy()
        bad[-2] = bad[-2].replace("mass 2", "mass 1 ")
        with self.assertRaises(ValueError):
            audit_qms_layout(bad)

    def test_unvalidated_metadata_not_returned(self):
        header = HEADER.copy()
        header[3] = "Comment\toperator-note\n"
        result = audit_qms_layout(header + ["date\t0\t1\tdate\t0\t2\n"])
        self.assertEqual(result["status"], "DECLARED_LAYOUT_ONLY")
        self.assertNotIn("source_start", result)
        self.assertNotIn("operator-note", repr(result))

    def test_unterminated_final_line_reported_without_integrity_claim(self):
        result = audit("date\t0\t1\tdate\t0\t2\n", "date\t1\t1\tdate\t1\t2")
        self.assertEqual(result["status"], "DECLARED_LAYOUT_ONLY")
        self.assertIs(result["final_line_unterminated"], True)
        self.assertIs(result["model_input_approved"], False)
        self.assertIs(audit("date\t0\t1\tdate\t0\t2\n")["final_line_unterminated"], False)
        self.assertIs(audit()["final_line_unterminated"], False)

    def test_trailing_blank_row_reported(self):
        result = audit("date\t0\t1\tdate\t0\t2\n", "\n")
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["blank_rows"], 1)
        self.assertEqual(result["status"], "PARTIAL_DECLARED_ONLY")

    def test_interior_missing_and_equal_time_are_not_identity_validation(self):
        result = audit("date\t0\t1\tdate\t0\t2\n", "\t\t\tdate\t1\t2\n",
                       "date\t0\t1\tdate\t2\t2\n")
        self.assertEqual(result["status"], "PARTIAL_DECLARED_ONLY")
        self.assertEqual(result["declared_channels"][0]["blank_slots"], 1)
        self.assertEqual(result["declared_channels"][0]["relative_time_reversals"], 0)
        self.assertEqual(result["blank_rows"], 0)
        self.assertIs(result["wafer_identity_verified"], False)

    def test_evidence_not_inferred(self):
        cases = {
            "DECLARED_LAYOUT_ONLY": audit("unparsed timestamp\t0\t1\tunparsed timestamp\t0\t2\n"),
            "PARTIAL_DECLARED_ONLY": audit("date\t0\t1\tdate\t0\t2\n", "date\t1\t1\n"),
            "HOLD": audit("date\t0\t1\tdate\t0\t2\tdate\t1\t3\n"),
        }
        for status, result in cases.items():
            with self.subTest(status=status):
                self.assertEqual(result["status"], status)
                for key in ("calibration_verified", "absolute_time_verified",
                            "wafer_identity_verified", "model_input_approved"):
                    self.assertIs(result[key], False)


if __name__ == "__main__":
    unittest.main()

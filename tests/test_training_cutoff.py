"""Synthetic timelines. No files, network, model or external clock required."""

import unittest
from dataclasses import replace
from itertools import permutations, product

from research.training_cutoff import Availability, training_keys


class TrainingCutoffTests(unittest.TestCase):
    def test_order_and_simultaneous_observations(self):
        rows = [
            Availability(8, 1, 1, 6),
            Availability(2, 2, 4, 2),
            Availability(1, 2, 2, 4),
            Availability(7, 3, 4, 8),
        ]
        for order in permutations(rows):
            self.assertEqual(training_keys(iter(order), cutoff=8), (8, 1, 2))

    def test_both_deliveries_are_required_and_strict(self):
        for left, right in product((None, 3, 4, 5), repeat=2):
            expected = (9,) if left == right == 3 else ()
            row = Availability(9, 1, left, right)
            with self.subTest(inputs=left, outcome=right):
                self.assertEqual(training_keys([row], cutoff=4), expected)
        self.assertEqual(training_keys([], cutoff=1), ())

    def test_late_data_cannot_change_a_snapshot(self):
        rows = [Availability(5, 0, 0, 1), Availability(6, 1, 1, 4)]
        payloads = {5: (2, False), 6: (3, True)}

        def training_pairs():
            return [payloads[k] for k in training_keys(rows, cutoff=4)]

        self.assertEqual(training_pairs(), [(2, False)])
        payloads[6] = (999, False)
        rows.append(Availability(7, 5, 5, 5))
        self.assertEqual(training_pairs(), [(2, False)])
        self.assertEqual(training_keys(rows, cutoff=5), (5, 6))

    def test_duplicate_rejected_even_if_report_pending(self):
        row = Availability(7, 1, 2, 3)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            training_keys([row, replace(row, final_ready_at=None)], cutoff=4)

    def test_no_clock_coercion(self):
        row = Availability(0, 0, 0, 0)
        for value in (True, 0.5, float("nan"), "0"):
            with self.assertRaises(ValueError):
                training_keys([], cutoff=value)
            for field in ("key", "observed_at", "inputs_ready_at", "final_ready_at"):
                with (
                    self.subTest(field=field, value=value),
                    self.assertRaises(ValueError),
                ):
                    training_keys([replace(row, **{field: value})], cutoff=1)
        for field in ("key", "observed_at"):
            with self.assertRaises(ValueError):
                training_keys([replace(row, **{field: None})], cutoff=1)

    def test_inverted_clocks_rejected_even_with_missing_peer(self):
        for times in [(1, None), (None, 1), (1, 3), (3, 1)]:
            with self.assertRaisesRegex(ValueError, "precedes"):
                training_keys([Availability(0, 2, *times)], cutoff=1)

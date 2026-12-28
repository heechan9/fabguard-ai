"""Synthetic audit examples with fixed shortlists."""

import unittest
from itertools import combinations, product

import numpy as np

from research.distinct_cases import paired_counts


class DistinctCasesTest(unittest.TestCase):
    def test_repeats_count_once_and_omission_applies_everywhere(self):
        full, drop, unseen = paired_counts([([7], [0])] * 3, [9, 0])
        self.assertEqual(
            (full.window_gains, full.unique_gained, full.rescued), (3, 1, 3)
        )
        self.assertEqual((drop.omitted, drop.proposed_empty, drop.rescued), (0, 3, 0))
        self.assertEqual((unseen.omitted, unseen.unique_gained), (9, 1))

    def test_gain_and_loss_in_different_windows_cancel_in_union(self):
        pairs = [([1], [2]), ([2], [1])]
        full, *rest = paired_counts(iter(pairs), [1, 2])
        self.assertEqual((full.window_gains, full.window_losses), (2, 2))
        self.assertEqual((full.unique_gained, full.unique_lost), (0, 0))
        for row in rest:
            self.assertEqual((row.rescued, row.newly_empty), (1, 1))
        self.assertEqual(paired_counts(reversed(pairs), [2, 1]), (full, *rest))

    def test_shared_hit_masks_loss(self):
        full, drop, _ = paired_counts([([3, 4], [3, 8])], [3, 4])
        self.assertEqual((full.unique_lost, full.newly_empty), (1, 0))
        self.assertEqual((drop.newly_empty, drop.proposed_unique), (1, 0))

    def test_integral_arrays_normalize_without_coercing_booleans(self):
        pairs = [(np.array([1], dtype=np.int64), np.array([2], dtype=np.uint32))]
        full, drop = paired_counts(pairs, [np.int32(2)])
        self.assertEqual(full.unique_gained, 1)
        self.assertIs(type(drop.omitted), int)
        for truth in [[np.bool_(True)], [np.int64(2), 2]]:
            with self.assertRaises(ValueError):
                paired_counts(pairs, truth)

    def test_no_positives(self):
        rows = paired_counts([([], []), ([7], [8])], [])
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0].omitted)
        self.assertEqual((rows[0].baseline_empty, rows[0].proposed_empty), (2, 2))

    def test_invalid(self):
        for pairs, truth in [
            ([], []),
            ([([1], [])], []),
            ([([1, 1], [1, 2])], []),
            ([([1, 2], [1, 1])], []),
            ([([1], [2])], [2, 2]),
            ([([True], [2])], []),
            ([([1], [2.0])], []),
            ([([], [])], ["3"]),
        ]:
            with self.subTest(pairs=pairs, truth=truth), self.assertRaises(ValueError):
                paired_counts(pairs, truth)

    def test_small_lists_against_membership_counts(self):
        for x, y, z, w in product(combinations(range(4), 2), repeat=4):
            for r in paired_counts([(x, y), (z, w)], [0, 1, 2]):
                active = [i for i in range(3) if i != r.omitted]
                a = sum(i in x or i in z for i in active)
                b = sum(i in y or i in w for i in active)
                self.assertEqual((r.baseline_unique, r.proposed_unique), (a, b))
                self.assertEqual(r.unique_gained - r.unique_lost, b - a)
                self.assertEqual(
                    r.baseline_empty - r.proposed_empty, r.rescued - r.newly_empty
                )

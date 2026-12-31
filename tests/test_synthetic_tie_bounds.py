"""Only invented inputs. Compare interval endpoints with exhaustive selection."""

import unittest
from itertools import combinations, permutations, product

from research.synthetic_tie_bounds import hit_bounds


class SyntheticBoundsTests(unittest.TestCase):
    def test_split_scores_are_pooled_before_selection(self):
        rows = [(2, 2, 1), (0, 1, 1), (0, 2, 0), (-4, 2, 2)]
        for order in permutations(rows):
            for k, expected in enumerate(
                [(0, 0), (0, 1), (1, 1), (1, 2), (1, 2), (2, 2), (3, 3), (4, 4)]
            ):
                self.assertEqual(hit_bounds(list(order), k), expected)

    def test_exhaustive_four_cases(self):
        for scores in product(range(-1, 2), repeat=4):
            for labels in product(range(2), repeat=4):
                groups = [(score, 1, hit) for score, hit in zip(scores, labels)]
                for k in range(5):
                    options = [
                        (sum(scores[i] for i in ix), sum(labels[i] for i in ix))
                        for ix in combinations(range(4), k)
                    ]
                    best_score = max(score for score, _ in options)
                    valid = [hits for score, hits in options if score == best_score]
                    self.assertEqual(hit_bounds(groups, k), (min(valid), max(valid)))

    def test_empty_and_invalid_budget(self):
        self.assertEqual(hit_bounds([], 0), (0, 0))
        with self.assertRaises(ValueError):
            hit_bounds([], 1)
        for invalid in (-1, 3, True, 1.0):
            with self.assertRaises(ValueError):
                hit_bounds([(1, 2, 1)], invalid)

    def test_validation_includes_unselected_groups(self):
        for bad in [(0, 0, 0), (0, 1, -1), (0, 1, 2), (False, 1, 1),
                    (0, True, 1), (0, 1, False), (1.0, 1, 0)]:
            with self.assertRaises(ValueError):
                hit_bounds([(5, 2, 1), bad], 1)

    def test_large_counts_stay_exact(self):
        size = 2**60 + 3
        self.assertEqual(hit_bounds([(0, size, size - 1)], size - 1), (size - 2, size - 1))

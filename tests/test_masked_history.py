"""Synthetic cases only. No dataset, model or external dependency."""

import unittest
from itertools import product

from research.masked_history import History, Record, masked_targets, split_history


class HistoryTests(unittest.TestCase):
    def test_input_and_label_may_arrive_in_either_order(self):
        rows = [
            Record(5, 1, 7, 3),
            Record(3, 2, 3, 7),
            Record(4, 1, 4, None),
            Record(2, 1, None, 3),
            Record(8, 1, 3, 3),
            Record(1, 2, 4, 4),
            Record(6, 1, 4, 5),
        ]
        self.assertEqual(
            split_history(reversed(rows), cutoff=7), History((6, 8, 1), (4, 3))
        )

    def test_clock_grid(self):
        ticks = [None, 1, 2, 3, 4]
        for x, y in product(ticks, repeat=2):
            with self.subTest(x=x, y=y):
                got = split_history([Record(1, 1, x, y)], cutoff=3)
                self.assertEqual(
                    got.labeled, (1,) if x in (1, 2) and y in (1, 2) else ()
                )
                self.assertEqual(
                    got.pending, (1,) if x in (1, 2) and y not in (1, 2) else ()
                )

    def test_invalid_metadata_even_in_excluded_rows(self):
        for row in (
            Record(1, 7, None, 6),
            Record(1, 7, 6, None),
            Record(True, 7, None, None),
            Record(1, 7, None, 7.0),
            Record(2, True, None, None),
            Record(1, 0, False, None),
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                split_history([row], cutoff=5)
        with self.assertRaises(ValueError):
            split_history([], cutoff=True)
        with self.assertRaises(ValueError):
            split_history([Record(5, 1, 2, 3), Record(5, 7, None, None)], cutoff=4)

    def test_pending_label_time_cannot_promote_until_ready(self):
        for t in (None, 5, 6, 100):
            row = Record(1, 1, 2, t)
            self.assertEqual(split_history([row], cutoff=5), History((), (1,)))

    def test_only_observed_hidden_cells_are_targets(self):
        for visible in product((False, True), repeat=4):
            for hidden in product((False, True), repeat=4):
                answer = masked_targets(iter(visible), iter(hidden))
                self.assertEqual(
                    answer, tuple(i for i in range(4) if visible[i] and hidden[i])
                )
        self.assertEqual(masked_targets([False], [True]), ())

    def test_bad_masks(self):
        for a, b in [([True], []), ([], [False]), ([1], [True]), ([False], [None])]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                masked_targets(a, b)

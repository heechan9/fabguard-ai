"""Fabricated events only. No files, model, or network."""

import unittest
from dataclasses import replace

from research.cycle_history import Event, prior_exposure

START = Event(1, 2, 1, 2, 2, 4.0, -0.1)
NEXT = Event(1, 2, 2, 3, 4, 7.5, 0.4)
LAST = Event(1, 2, 3, 6, 6, 0.5, 0.2)


class CycleHistoryTest(unittest.TestCase):
    def test_prefix_and_reset(self):
        reset = Event(1, 4, 1, 7, 8, 3, 1)
        later = Event(1, 4, 2, 9, 9, 9, 1)
        new_run = replace(START, run=2)
        rows = [START, NEXT, LAST, reset, later, new_run]
        self.assertEqual(prior_exposure(iter(rows)), (0, 4, 11.5, 0, 3, 0))

    def test_current_and_future_independence(self):
        for duration in (0, 6, 9.5):
            edited = replace(NEXT, duration=duration, sensor=-91)
            a = prior_exposure([START, edited])
            b = prior_exposure([START, edited, replace(LAST, duration=321)])
            self.assertEqual(a, (0, 4))
            self.assertEqual(b, (*a, 4 + duration))

    def test_invalid_streams(self):
        for rows in (
            [],
            [START, START],
            [NEXT],
            [START, LAST],
            [START, replace(START, cycle=1, ready=3, decision=4)],
            [START, replace(NEXT, run=0, position=1)],
            [START, replace(NEXT, ready=2, decision=2)],
            [START, replace(NEXT, ready=5)],
            [START, replace(NEXT, cycle=4)],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                prior_exposure(rows)

    def test_invalid_fields(self):
        with self.assertRaises(TypeError):
            prior_exposure([None])
        for field in ("run", "cycle", "position", "ready", "decision"):
            for value in (True, 1.0, -1, "2"):
                with (
                    self.subTest(field=field, value=value),
                    self.assertRaises(ValueError),
                ):
                    prior_exposure([replace(START, **{field: value})])
        for field in ("sensor", "duration"):
            for value in (True, None, "2", float("nan"), float("inf"), 10**500):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    prior_exposure([replace(START, **{field: value})])

    def test_negative_duration_and_overflow(self):
        with self.assertRaises(ValueError):
            prior_exposure([replace(START, duration=-1)])
        with self.assertRaises(ValueError):
            prior_exposure(
                [replace(START, duration=1e308), replace(NEXT, duration=1e308)]
            )

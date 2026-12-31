"""Invented queues and ballots only."""
import unittest
from fractions import Fraction as F
from itertools import permutations, product

from research.synthetic_panel_consensus import split_queue, exchange


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.args = [(2, 0, 3, 1), (1, 2, 0), (3, 3), (6, 7, 8, 9),
                     ((9, 3, 3), (7, 3, 3), (8, 0, 3), (6, 3, 3)), F(3, 4)]

    def test_partition(self):
        groups = ((7, 8), (9, 2, 3), (0,))
        self.assertEqual(split_queue(groups, (1, 3, 2)), ((7,), (8, 9, 2), (3, 0)))
        self.assertEqual(split_queue(groups, (2, 3, 1)), groups)
        self.assertEqual(split_queue(((0,),), (1,)), ((0,),))

    def test_invalid_groups(self):
        for groups in ([], (), [(0,)], ((),), ((0,), (0,)), ((1, 1),), ((True,),), ((-1,),)):
            with self.assertRaises(ValueError):
                split_queue(groups, (sum(map(len, groups)),))

    def test_invalid_sizes(self):
        for sizes in ((2,), (4,), (3, 0), (1, 2.0), (True, 2), (4, -1), (), [3]):
            with self.assertRaises(ValueError):
                split_queue(((0, 1, 2),), sizes)

    def test_boundary(self):
        self.assertEqual(exchange(*self.args), (1, 2, 3))
        self.args[-1] = F(1)
        self.assertEqual(exchange(*self.args), (1, 2, 0))
        self.args[-1] = F(0)
        self.args[2] = (3, 2)
        self.assertEqual(exchange(*self.args), (1, 2, 0))

    def test_exhaustive_small(self):
        ids = (0, 1, 2)
        thresholds = (F(0), F(1, 2), F(1))
        for k in (1, 2, 3):
            for base in permutations(ids, k):
                for a, b, u, v in product(ids, repeat=4):
                    for threshold in thresholds:
                        expected = list(base)
                        if k > 1 and a == b and a not in base and (threshold == 0 or (u, v) == (a, a)):
                            expected[-1] = a
                        self.assertEqual(exchange(ids, base, (a, b), (10,), ((10, u, v),), threshold),
                                         tuple(expected))

    def test_bad_inputs(self):
        failures = {
            0: [(), (0, 1, 2, 2, 3), (1, 2, 0), [0, 1, 2, 3]],
            1: [(), (1, 1), (1, 4), (False, 2)],
            2: [(3,), (3, 3, 3), (3, 7), (7, 3), (False, 0)],
            3: [(6, 6, 8, 9), (6, 7, 8, 5), (), [6, 7, 8, 9]],
            4: [(), self.args[4][:-1], list(self.args[4])],
            5: [-1, True, 0.75, F(-1, 3), F(4, 3)],
        }
        for i, bad in failures.items():
            for val in bad:
                args = self.args.copy()
                args[i] = val
                with self.assertRaises(ValueError):
                    exchange(*args)

    def test_validate_even_when_no_action(self):
        for bad in ((7, 3, 3), (9, 3, 4), (9, 4, 3), (9, 3), (9, 3, 3, 3), [9, 3, 3]):
            with self.assertRaises(ValueError):
                exchange(self.args[0], (0,), (0, 1), self.args[3], (bad,) + self.args[4][1:], F(0))

    def test_right_dissent(self):
        self.args[4] = ((9, 3, 1),) + self.args[4][1:]
        self.assertEqual(exchange(*self.args), self.args[1])

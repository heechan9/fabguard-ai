"""Invented cases only. The independent oracle uses list operations."""
import unittest
from fractions import Fraction
from itertools import permutations, product

from research.synthetic_roster_actions import choices, controls, pair_auc


class TestRoster(unittest.TestCase):
    def test_disagreement(self):
        b = (2, 0)
        self.assertEqual(choices(b, (3, 2, 1), (1, 2, 0)), (b, b))

    def test_stable_tie(self):
        b = (3, 2, 0)
        t = (8, 8, 1, 0)
        self.assertEqual(choices(b, t, t), ((0, 3, 2), b))

    def test_first_protected(self):
        b = (1,)
        t = (1, 0)
        self.assertEqual(choices(b, t, t), (b, b))
        with self.assertRaises(ValueError):
            controls(b, (0,), 2)

    def test_swap(self):
        b = (3, 0)
        t = (-4, -5, -1, -3)
        self.assertEqual(choices(b, t, t), (b, (3, 2)))
        self.assertEqual(controls(b, (3, 2), 4), ((3, 1), (3, 2)))

    def test_invalid_inputs(self):
        t = (1, 0)
        for x in ((), (True,), (1.0,), [0], None, ('x',), (1, None)):
            for args in ((x,t,t), ((0,),x,t), ((0,),t,x)):
                with self.assertRaises(ValueError):
                    choices(*args)
        for b in ((-1, 0), (0, 2), (0, 0), (2,)):
            with self.assertRaises(ValueError):
                choices(b, t, t)
        with self.assertRaises(ValueError):
            choices((0,), t, (1,))

    def test_corrupt_controls(self):
        b = (0, 1, 2)
        for other in ((1, 2, 0), (0, 2, 1), (0, 3, 2), (0, 1, 1),
                      (0, 1, 4), (0, 1), (-1, 0, 1), (3, 1, 2)):
            with self.assertRaises(ValueError):
                controls(b, other, 4)
        for size in (4.0, True, '4', 2, 0):
            with self.assertRaises(ValueError):
                controls(b, b, size)

    def test_all_small_plans(self):
        for n in range(1, 5):
            pool = set(range(n))
            for k in range(1, n+1):
                for base in permutations(range(n), k):
                    for winner in range(n):
                        t = tuple(int(i == winner) for i in range(n))
                        front, swap = choices(base, t, t)
                        promotion, exchange = list(base), list(base)
                        if winner in base:
                            promotion.remove(winner)
                            promotion.insert(0, winner)
                        elif k > 1:
                            exchange[-1] = winner
                        self.assertEqual(front, tuple(promotion))
                        self.assertEqual(swap, tuple(exchange))
                        for plan, candidates in ((front, set(base[1:])), (swap, pool-set(base))):
                            actual = controls(base, plan, n)
                            if plan == base:
                                self.assertEqual(actual, (base,))
                                continue
                            expected = []
                            for j in candidates:
                                row = list(base)
                                if j in row:
                                    row.remove(j)
                                    row.insert(0, j)
                                else:
                                    row[-1] = j
                                expected.append(tuple(row))
                            self.assertCountEqual(actual, expected)

    def test_invalid_outcomes(self):
        for y in ((1,), (0,2), (True,0), [1,0], (-1,1)):
            with self.assertRaises(ValueError):
                pair_auc((1,0), y)

    def test_auc_oracle(self):
        for t in product((-1, 0, 1), repeat=4):
            for y in product((0, 1), repeat=4):
                values = [Fraction(1,2) if t[i] == t[j] else int(t[i] > t[j])
                          for i in range(4) for j in range(4) if y[i] > y[j]]
                expected = Fraction(sum(values), len(values)) if values else None
                self.assertEqual(pair_auc(t, y), expected)

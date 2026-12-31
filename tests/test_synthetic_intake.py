import itertools
import unittest
from research.synthetic_intake import Item, screen


def item(g=2, m=0, links=(10,), clock=(0, 2, 3, 4)):
    return Item(g, m, frozenset(links), clock)


REF = (item(0, 0, (7, 8)), item(1, 0, (0,)))


class IntakeTests(unittest.TestCase):
    def test_clean_and_group_reuse(self):
        self.assertEqual(screen(REF, (item(), item(1), item(0, 2, (17,))), 2),
                         {2: {'repeated_observation'}, 1: {'known_group','repeated_observation'},
                          0: {'known_group'}})
        self.assertEqual(screen(REF, (item(),), 2), {2: set()})
        self.assertEqual(screen(REF, (item(clock=(0, 0, 1, 1)),), 0), {2: set()})

    def test_partial_link_blocks_whole_group_in_any_order(self):
        rows = (item(2, 1, (77,)), item(2, 0, (8, 11)), item(3, 0, (11, 13)),
                item(4, 0, (0,)), item(5, 0, (5,)))
        for p in itertools.permutations(rows):
            self.assertEqual(screen(REF, p, 2),
                             {2: {'known_observation', 'repeated_observation'},
                              3: {'repeated_observation'}, 4: {'known_observation'}, 5: set()})

    def test_late_and_missing_are_not_a_duplicate_exemption(self):
        rows = (item(4, 1, (12,), (1, 3, None, 5)), item(3, 0, (12,)),
                item(4, 0, (8,)), item(3, 1, (9,)))
        self.assertEqual(screen(REF, rows, 2),
                         {4: {'repeated_observation','time_conflict','missing_time','known_observation'},
                          3: {'repeated_observation'}})

    def test_within_group_reuse(self):
        self.assertEqual(screen(REF, (item(), item(m=1)), 2), {2: {'repeated_observation'}})

    def test_clock_oracle(self):
        for clock in itertools.product((None, 0, 1, 2, 3, 4), repeat=4):
            a, b, c, d = clock
            flags = {'missing_time'} if None in clock else set()
            if (any(t is not None and t > 2 for t in (a,b)) or
                    any(t is not None and t <= 2 for t in (c,d)) or
                    (a is not None and b is not None and a > b) or
                    (c is not None and d is not None and c > d)):
                flags.add('time_conflict')
            self.assertEqual(screen(REF, (item(clock=clock),), 2), {2: flags})

    def test_no_history_never_clears_a_group(self):
        rows = (item(), item(3), item(4, clock=(1, 3, 4, None)), item(5, links=(12,)))
        missing = {'missing_reference'}
        self.assertEqual(screen((), rows, 2), {
            2: missing | {'repeated_observation'},
            3: missing | {'repeated_observation'},
            4: missing | {'repeated_observation', 'missing_time', 'time_conflict'},
            5: missing})
        with self.assertRaises(ValueError):
            screen((), (), 2)
        with self.assertRaises(ValueError):
            screen(REF, (), 2)

    def test_bad_inputs_both_sides(self):
        bad = [None, [], [item()], (item(), item()), (None,), (tuple(item()),),
               (item()._replace(links={2}),), (item(links=()),),
               (item(clock=(0, 1, 2)),), (item(clock=[0, 1, 2, 3]),)]
        for v in (False, -1, 1.0, "1", None):
            bad.extend([(item(g=v),), (item(m=v),), (item(links=(v,)),)])
            if v is not None:
                bad.append((item(clock=(0, v, 3, 4)),))
            with self.assertRaises(ValueError):
                screen(REF, (item(),), v)
        for rows in bad:
            with self.assertRaises(ValueError):
                screen(REF, rows, 2)
            with self.assertRaises(ValueError):
                screen(rows, (item(),), 2)

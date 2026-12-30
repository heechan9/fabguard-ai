"""Synthetic checks for lot ranking within inspection rounds.

Each row is (case, round, lot, split). All rows must declare the same split.
Each round represents a complete decision batch. Supply only measurements
available for that decision. The checks cannot verify arrival times or the
provenance of a declared split.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from math import isfinite
from statistics import median
from typing import NamedTuple


class Pairs(NamedTuple):
    """Twice the win count and the eligible pair count. A tie earns one unit."""

    twice_wins: int
    count: int

    @property
    def rate(self):
        return Fraction(self.twice_wins, 2 * self.count) if self.count else None


def _key(value):
    return type(value) is str and value != "" and value == value.strip()


def _pool(value):
    return type(value) is tuple and len(value) == 2 and all(map(_key, value))


def _ledger(rows):
    if type(rows) not in (list, tuple) or not rows:
        raise ValueError("supply a nonempty list or tuple of cases")
    cases = {}
    split = None
    for row in tuple(rows):
        if type(row) is not tuple or len(row) != 4 or not all(map(_key, row)):
            raise ValueError("expected (case, round, lot, split)")
        case, panel, lot, part = row
        if split is None:
            split = part
        elif part != split:
            raise ValueError("mixed evaluation splits")
        if case in cases:
            raise ValueError("duplicate case")
        cases[case] = (panel, lot)
    return cases


def _values(mapping, cases):
    if type(mapping) is not dict:
        raise ValueError("expected a dictionary")
    values = mapping.copy()
    if not all(map(_key, values)) or values.keys() != cases.keys():
        raise ValueError("supply exactly one value per case")
    return values


def center_by_pool(rows, measurements):
    """Center one scalar feature inside each (round, lot), using exact arithmetic."""
    cases = _ledger(rows)
    values = _values(measurements, cases)
    by_pool = defaultdict(list)
    for case, pool in cases.items():
        value = values[case]
        if type(value) is not int and not (type(value) is float and isfinite(value)):
            raise ValueError("measurements must be finite numbers")
        values[case] = Fraction(value)
        by_pool[pool].append(values[case])
    centers = {pool: median(items) for pool, items in by_pool.items()}
    return {case: values[case] - centers[pool] for case, pool in cases.items()}


def pair_counts(rows, labels, tiers):
    """Return (same-lot, different-lot) counts. Never compare across rounds.

    Compare only positive against negative cases. Higher integer tiers have
    priority. Aggregate counts before dividing to weight eligible pairs equally.
    """
    cases = _ledger(rows)
    truth = _values(labels, cases)
    scores = _values(tiers, cases)
    grouped = defaultdict(lambda: ([], []))
    for case, (panel, lot) in cases.items():
        y = truth[case]
        if type(y) is not int or y not in (0, 1) or type(scores[case]) is not int:
            raise ValueError("expected binary integer labels and integer tiers")
        grouped[panel][y].append((lot, scores[case]))
    wins = [0, 0]
    counts = [0, 0]
    for negatives, positives in grouped.values():
        for pos_lot, pos in positives:
            for neg_lot, neg in negatives:
                index = int(pos_lot != neg_lot)
                counts[index] += 1
                wins[index] += int(pos > neg) * 2 + int(pos == neg)
    return Pairs(wins[0], counts[0]), Pairs(wins[1], counts[1])


def verify_budgets(rows, quotas, budget, baseline, candidate):
    """Both selections must match the same full plan, including every round.

    This checks counts and membership only. It does not assert selection
    optimality or that priority scores were computed without leakage.
    """
    cases = _ledger(rows)
    capacity = Counter(cases.values())
    if type(quotas) is not dict:
        raise ValueError("supply a quota dictionary")
    plan = quotas.copy()
    if not all(map(_pool, plan)) or plan.keys() != capacity.keys():
        raise ValueError("every round and lot needs a quota")
    if any(type(k) is not int or not 1 <= k <= capacity[p] for p, k in plan.items()):
        raise ValueError("infeasible quota")
    if type(budget) is not int or sum(plan.values()) != budget:
        raise ValueError("incorrect total budget")
    for picks in (baseline, candidate):
        if type(picks) not in (list, tuple):
            raise ValueError("expected a list or tuple of selected IDs")
        selected = tuple(picks)
        if len(selected) != budget or not all(map(_key, selected)):
            raise ValueError("invalid selection")
        if len(set(selected)) != budget or not set(selected).issubset(cases):
            raise ValueError("duplicate or unknown selection")
        if Counter(cases[i] for i in selected) != plan:
            raise ValueError("mismatched inspection counts per round and lot")

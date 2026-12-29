"""Small, synthetic review examples for batch inspection.

Input maps are complete ledgers of nonempty lots. Every case ID is unique.
A lot can receive an inspection with no positive found. We check the two
events separately. The routines have no model, storage or network access.
"""

from fractions import Fraction


def _keys(mapping):
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("expected a nonempty dictionary")
    if any(type(k) is not str or not k.strip() or k != k.strip() for k in mapping):
        raise ValueError("use nonempty, unpadded string identifiers")
    return set(mapping)


def _positive(value):
    return type(value) is int and value > 0


def allocate(capacity, weight, budget):
    """Reserve one per lot, then give extra seats by highest averages.

    Weights are positive integer priorities for extra seats. The next priority
    is weight / (2 * extras + 1). Smaller string IDs break ties. Fail explicitly
    if coverage or spending the full budget is impossible.
    """
    keys = _keys(capacity)
    if _keys(weight) != keys:
        raise ValueError("weights must cover exactly the requested lots")
    if not all(map(_positive, capacity.values())) or not all(map(_positive, weight.values())):
        raise ValueError("positive integer sizes and weights required")
    if not _positive(budget) or not len(keys) <= budget <= sum(capacity.values()):
        raise ValueError("infeasible budget for full lot coverage")
    seats = dict.fromkeys(sorted(keys), 1)
    for _ in range(budget - len(keys)):
        available = (k for k in seats if seats[k] < capacity[k])
        winner = min(available, key=lambda k: (Fraction(-weight[k], 2 * seats[k] - 1), k))
        seats[winner] += 1
    return seats


def validate_selection(membership, seats, chosen, budget):
    """Check a proposed selection against the full case-to-lot ledger."""
    ids = _keys(membership)
    lots = _keys(seats)
    if any(type(k) is not str or k not in lots for k in membership.values()):
        raise ValueError("unknown or unbudgeted lot")
    if set(membership.values()) != lots or not all(map(_positive, seats.values())):
        raise ValueError("every lot needs a positive quota")
    if not _positive(budget) or sum(seats.values()) != budget:
        raise ValueError("wrong total")
    if not isinstance(chosen, (tuple, list)) or len(chosen) != budget:
        raise ValueError("expected exactly the budget in case IDs")
    counts = dict.fromkeys(lots, 0)
    seen = set()
    for case in chosen:
        if type(case) is not str or case not in ids or case in seen:
            raise ValueError("invalid or duplicate case")
        counts[membership[case]] += 1
        seen.add(case)
    if counts != seats:
        raise ValueError("wrong number of cases in at least one lot")


def compare_ranks(membership, labels, tiers):
    """Return twice the wins and the number of within-lot positive/negative pairs.

    Higher integer tiers get priority. Ties get half credit. Pooled counts
    weight pairs equally. (0, 0) denotes no eligible pairs, not a measured rate.
    """
    ids = _keys(membership)
    if ids != _keys(labels) or ids != _keys(tiers):
        raise ValueError("case keys must match exactly")
    groups = {}
    for case, lot in membership.items():
        if type(lot) is not str or not lot.strip() or lot != lot.strip():
            raise ValueError("invalid lot ID")
        label, tier = labels[case], tiers[case]
        if type(label) is not int or label not in (0, 1) or type(tier) is not int:
            raise ValueError("expected binary integer labels and integer tiers")
        groups.setdefault(lot, ([], []))[label].append(tier)
    wins = pairs = 0
    for negative, positive in groups.values():
        pairs += len(positive) * len(negative)
        for a in positive:
            wins += sum((a > b) + (a >= b) for b in negative)
    return wins, pairs

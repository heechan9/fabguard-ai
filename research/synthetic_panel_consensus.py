"""Synthetic per-panel checks. All identifiers are nonnegative integers."""
from fractions import Fraction


def _ids(seq):
    if type(seq) is not tuple or not seq:
        raise ValueError("expected a nonempty tuple")
    if any(type(i) is not int or i < 0 for i in seq):
        raise ValueError("invalid identifier")


def _unique(seq):
    _ids(seq)
    if len(set(seq)) != len(seq):
        raise ValueError("duplicate identifier")


def split_queue(groups, sizes):
    """Partition an ordered queue of disjoint groups without changing order."""
    if type(groups) is not tuple or not groups:
        raise ValueError("invalid groups")
    for group in groups:
        _unique(group)
    flat = tuple(i for group in groups for i in group)
    _unique(flat)
    _ids(sizes)
    if min(sizes) == 0 or sum(sizes) != len(flat):
        raise ValueError("invalid partition")
    result = []
    start = 0
    for n in sizes:
        result.append(flat[start:start+n])
        start += n
    return tuple(result)


def exchange(pool, roster, nominees, required_folds, votes, threshold):
    """Return a roster with at most its final item changed.

    Inputs cover one group's current panel. The caller supplies two nominees
    and one triple (omitted fold ID, left winner, right winner) per expected
    refit. Both full models must agree. A ballot supports that same candidate
    only when both refits do. Zero threshold still checks every input.
    """
    _unique(pool)
    _unique(roster)
    _unique(required_folds)
    _ids(nominees)
    allowed = set(pool)
    if len(nominees) != 2 or not allowed.issuperset(roster + nominees):
        raise ValueError("wrong panel")
    if type(threshold) is not Fraction or not 0 <= threshold <= 1:
        raise ValueError("invalid threshold")
    if type(votes) is not tuple or len(votes) != len(required_folds):
        raise ValueError("missing refit")
    remaining = set(required_folds)
    count = 0
    first, second = nominees
    for ballot in votes:
        _ids(ballot)
        if len(ballot) != 3:
            raise ValueError("wrong ballot length")
        fold, left, right = ballot
        if fold not in remaining or left not in allowed or right not in allowed:
            raise ValueError("unexpected ballot")
        remaining.remove(fold)
        if left == right == first:
            count += 1
    if first != second or first in roster or len(roster) == 1:
        return roster
    if Fraction(count, len(required_folds)) < threshold:
        return roster
    return roster[:-1] + (first,)

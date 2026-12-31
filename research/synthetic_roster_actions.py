"""Small synthetic checks for one round. Candidate indices follow the fixed tie order."""

from fractions import Fraction


def _integers(row):
    if type(row) is not tuple or not row or any(type(v) is not int for v in row):
        raise ValueError("expected a nonempty tuple of integers")


def _validate(base, size):
    _integers(base)
    if len(set(base)) != len(base) or min(base) < 0 or max(base) >= size:
        raise ValueError("invalid roster")


def choices(base, left, right):
    """Return two independent plans, one reordering and one exchanging the last seat.

    Larger integer tiers win. Ties use the smaller index. A disagreement means
    abstention. No label or later-round information enters either decision.
    """
    _integers(left)
    _integers(right)
    if len(left) != len(right):
        raise ValueError("different pools")
    _validate(base, len(left))
    top = left.index(max(left))
    if top != right.index(max(right)) or len(base) == 1:
        return base, base
    if top in base:
        return (top,) + tuple(i for i in base if i != top), base
    return base, base[:-1] + (top,)


def controls(base, alternative, size):
    """All equiprobable plans for the action actually taken, including the proposal."""
    if type(size) is not int:
        raise ValueError("expected an integer size")
    _validate(base, size)
    _validate(alternative, size)
    if len(base) != len(alternative):
        raise ValueError("quota changed")
    if base == alternative:
        return (base,)
    if set(base) == set(alternative):
        if alternative[1:] != tuple(i for i in base if i != alternative[0]):
            raise ValueError("unstable promotion")
        return tuple((i,) + base[:j] + base[j+1:] for j, i in enumerate(base) if j)
    if len(base) == 1 or base[:-1] != alternative[:-1]:
        raise ValueError("protected seats changed")
    selected = set(base)
    return tuple(base[:-1] + (i,) for i in range(size) if i not in selected)


def pair_auc(tiers, outcomes):
    """Return exact pair concordance within this pool, or None for a pure pool."""
    _integers(tiers)
    _integers(outcomes)
    if len(tiers) != len(outcomes) or not set(outcomes) <= {0, 1}:
        raise ValueError("invalid outcomes")
    pos = [v for v, y in zip(tiers, outcomes) if y]
    neg = [v for v, y in zip(tiers, outcomes) if not y]
    if not pos or not neg:
        return None
    twice = sum((p > n) + (p >= n) for p in pos for n in neg)
    return Fraction(twice, 2 * len(pos) * len(neg))

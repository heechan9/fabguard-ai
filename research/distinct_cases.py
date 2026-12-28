"""Audit paired synthetic shortlists using a common, stable case identifier.

The caller supplies aligned windows and their shared positive universe.
Window totals can count the same case many times. Only the union on each
side describes how many different positives that policy ever covered.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from numbers import Integral


@dataclass(frozen=True)
class Comparison:
    omitted: int | None
    baseline_unique: int
    proposed_unique: int
    unique_gained: int
    unique_lost: int
    window_gains: int
    window_losses: int
    baseline_empty: int
    proposed_empty: int
    rescued: int
    newly_empty: int


def _keys(values: Iterable[int]) -> frozenset[int]:
    keys = tuple(values)
    if any(isinstance(k, bool) or not isinstance(k, Integral) for k in keys):
        raise ValueError("expected integer case IDs")
    result = frozenset(int(k) for k in keys)
    if len(result) != len(keys):
        raise ValueError("duplicate case within one list")
    return result


def paired_counts(
    shortlists: Iterable[tuple[Iterable[int], Iterable[int]]],
    positives: Iterable[int],
) -> tuple[Comparison, ...]:
    """Return full counts followed by one row per omitted positive, in ID order.

    Integral scalar IDs are normalized to Python integers. Booleans are invalid.
    Omission affects scoring in every window. Lists stay fixed with no refit
    or refill. Empty means zero scored positives, even if no positives remain.
    Budgets must match within pairs and may differ across windows. Caller is
    responsible for case identity and the candidate pool of each pair.
    """
    truth = _keys(positives)
    pairs = []
    for baseline, proposed in shortlists:
        a, b = _keys(baseline), _keys(proposed)
        if len(a) != len(b):
            raise ValueError("unequal budgets")
        pairs.append((a & truth, b & truth))
    if not pairs:
        raise ValueError("at least one paired window required")

    def compare(omitted: int | None) -> Comparison:
        skip = frozenset() if omitted is None else frozenset([omitted])
        left: set[int] = set()
        right: set[int] = set()
        gains = losses = empty_left = empty_right = rescued = newly_empty = 0
        for base_hits, new_hits in pairs:
            u, v = base_hits - skip, new_hits - skip
            left.update(u)
            right.update(v)
            gains += len(v - u)
            losses += len(u - v)
            empty_left += int(not u)
            empty_right += int(not v)
            rescued += int(not u and bool(v))
            newly_empty += int(bool(u) and not v)
        return Comparison(
            omitted=omitted,
            baseline_unique=len(left),
            proposed_unique=len(right),
            unique_gained=len(right - left),
            unique_lost=len(left - right),
            window_gains=gains,
            window_losses=losses,
            baseline_empty=empty_left,
            proposed_empty=empty_right,
            rescued=rescued,
            newly_empty=newly_empty,
        )

    return (compare(None), *(compare(k) for k in sorted(truth)))

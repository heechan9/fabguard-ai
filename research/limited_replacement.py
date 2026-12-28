"""Illustrate a replacement limit on two already ordered lists of synthetic keys.

Inputs are complete permutations from best to worst with ties resolved upstream.
No outcomes or scores are used. The bound is on the number of substitutions.
Even one substitution can drop a positive case.
"""

from collections.abc import Iterable


def limited_selection(
    baseline: Iterable[int],
    challenger: Iterable[int],
    *,
    budget: int,
    max_changes: int,
) -> tuple[int, ...]:
    """Keep shared picks and admit at most max_changes challenger-only picks.

    Take newcomers in challenger order. Remove the same number of the lowest
    baseline-only picks. Preserve the baseline order of the survivors, then
    append newcomers. The result denotes membership, not a new risk ranking.
    """
    reference, proposed = tuple(baseline), tuple(challenger)
    if type(budget) is not int or not 0 <= budget <= len(reference):
        raise ValueError("budget must be an integer within the list size")
    if type(max_changes) is not int or not 0 <= max_changes <= budget:
        raise ValueError("max_changes must be an integer within the budget")
    for ranking in (reference, proposed):
        if any(type(key) is not int for key in ranking):
            raise ValueError("keys must be integers")
        if len(set(ranking)) != len(ranking):
            raise ValueError("duplicate key")
    if set(reference) != set(proposed):
        raise ValueError("rankings must cover the same keys")

    base, request = reference[:budget], proposed[:budget]
    selected, preferred = set(base), set(request)
    additions = [key for key in request if key not in selected][:max_changes]
    removable = [key for key in reversed(base) if key not in preferred]
    dropped = set(removable[: len(additions)])
    survivors = tuple(key for key in base if key not in dropped)
    return survivors + tuple(additions)

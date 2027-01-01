"""A small exercise in equal-weight aggregation of two synthetic rankings."""


def _pool(order: tuple[int, ...]) -> set[int]:
    if type(order) is not tuple or any(type(i) is not int for i in order):
        raise ValueError("expected a tuple of integer IDs")
    ids = set(order)
    if len(ids) != len(order):
        raise ValueError("duplicate ID")
    return ids


def rank_sum(
    first: tuple[int, ...],
    second: tuple[int, ...],
    priority: tuple[int, ...],
    seats: int,
) -> tuple[int, ...]:
    """Select a prefix by summed ordinal ranks, using a fixed order for ties.

    Each argument is a complete, strict permutation of the same pool.
    Lower positions come first. Equal sums follow the caller's priority.
    """
    if not _pool(first) == _pool(second) == _pool(priority):
        raise ValueError("inconsistent pools")
    if type(seats) is not int or not 0 <= seats <= len(first):
        raise ValueError("invalid capacity")
    left = {key: rank for rank, key in enumerate(first)}
    right = {key: rank for rank, key in enumerate(second)}
    # Python's stable sort preserves the preassigned priority for equal sums.
    return tuple(sorted(priority, key=lambda key: left[key] + right[key])[:seats])

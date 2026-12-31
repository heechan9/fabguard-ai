"""Synthetic roster exercise. Earlier positions have higher priority."""


def _validate(order: tuple[int, ...]) -> set[int]:
    if type(order) is not tuple or any(type(item) is not int for item in order):
        raise ValueError("expected a tuple of integer IDs")
    ids = set(order)
    if len(ids) != len(order):
        raise ValueError("repeated ID")
    return ids


def capped_roster(
    original: tuple[int, ...], proposed: tuple[int, ...], seats: int, limit: int
) -> frozenset[int]:
    """Maximize proposed rank priority at fixed size with at most limit entrants.

    Inputs are full, strict rankings of the same pool. The returned set
    represents membership only. Each caller supplies one isolated pool.
    """
    if _validate(original) != _validate(proposed):
        raise ValueError("different pools")
    if type(seats) is not int or type(limit) is not int:
        raise ValueError("integer counts required")
    if not 0 <= limit <= seats <= len(original):
        raise ValueError("invalid capacity or swap limit")

    incumbents = set(original[:seats])
    selected: set[int] = set()
    remaining = limit
    for item in proposed:
        if len(selected) == seats:
            break
        if item not in incumbents:
            if remaining == 0:
                continue
            remaining -= 1
        selected.add(item)
    return frozenset(selected)

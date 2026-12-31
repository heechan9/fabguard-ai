"""Bound hits in a fixed-size selection from synthetic integer score groups."""


def hit_bounds(groups: list[tuple[int, int, int]], budget: int) -> tuple[int, int]:
    """Each row gives score, population, hits. Equal scores share one pool.

    Higher scores go first. The interval considers every choice within the
    cutoff score, given complete binary outcomes for disjoint input groups.
    This retrospective check does not choose a tie-breaking policy.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")
    pools: dict[int, tuple[int, int]] = {}
    for score, size, hits in groups:
        if any(type(value) is not int for value in (score, size, hits)):
            raise ValueError("integer groups required")
        if size < 1 or not 0 <= hits <= size:
            raise ValueError("invalid counts")
        total, positives = pools.get(score, (0, 0))
        pools[score] = total + size, positives + hits

    remaining = budget
    locked = 0
    for score in sorted(pools, reverse=True):
        size, hits = pools[score]
        if remaining <= size:
            fewest = max(0, remaining - (size - hits))
            most = min(remaining, hits)
            return locked + fewest, locked + most
        locked += hits
        remaining -= size
    if remaining:
        raise ValueError("budget exceeds population")
    return locked, locked

"""Small synthetic examples of exact selection with indivisible bundles."""


def exact_bundles(rows, target):
    """Select a subset of unique integer IDs with exactly the requested units.

    Each tuple is (ID, units, total cost). Units must be positive, costs
    nonnegative. Minimize total cost, then bundle count, then sorted IDs.
    Return None if infeasible, or an empty tuple for zero. Intended for small
    targets. Store one best result per reachable subtotal up to the target.
    """
    if type(target) is not int or target < 0 or type(rows) is not tuple:
        raise ValueError("expected tuple and nonnegative integer target")
    seen = set()
    for row in rows:
        if (
            type(row) is not tuple
            or len(row) != 3
            or any(type(v) is not int for v in row)
        ):
            raise ValueError("expected three integers")
        key, units, cost = row
        if key in seen or units < 1 or cost < 0:
            raise ValueError("duplicate ID or invalid bundle")
        seen.add(key)

    best = {0: (0, 0, ())}
    for key, units, cost in sorted(rows):
        # Descend so a bundle cannot be counted twice in the same pass.
        for subtotal in sorted(best, reverse=True):
            total = subtotal + units
            if total > target:
                continue
            price, count, ids = best[subtotal]
            candidate = (price + cost, count + 1, ids + (key,))
            if total not in best or candidate < best[total]:
                best[total] = candidate
    return best[target][2] if target in best else None

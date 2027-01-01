"""Strict improvements between two disjoint sets of synthetic integer records."""


def exchanges(rows, limit, margin=0):
    """Return ordered (removed ID, added ID) pairs in one synthetic pool.

    Each distinct record is (ID, side, score), with side 1 for a selected
    record and 0 for an unselected one. Pair the lowest selected scores
    with the highest unselected scores. Smaller IDs win ties on either
    side. Require a strict score gain above margin for each pair.
    """
    if type(rows) is not tuple or type(limit) is not int or limit < 0:
        raise ValueError("expected tuple and nonnegative integer limit")
    if type(margin) is not int or margin < 0:
        raise ValueError("expected nonnegative integer margin")
    seen = set()
    selected = []
    outside = []
    for row in rows:
        if (
            type(row) is not tuple
            or len(row) != 3
            or any(type(x) is not int for x in row)
        ):
            raise ValueError("expected three integers")
        key, side, score = row
        if key in seen or side not in (0, 1):
            raise ValueError("duplicate ID or unknown side")
        seen.add(key)
        if side:
            selected.append((score, key))
        else:
            outside.append((-score, key))
    selected.sort()
    outside.sort()
    return tuple(
        (a, b)
        for (low, a), (negative_high, b) in zip(selected[:limit], outside[:limit])
        if -negative_high - low > margin
    )

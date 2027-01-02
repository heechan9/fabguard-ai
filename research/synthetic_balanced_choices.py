"""Exact two-sided selection on grouped synthetic integers."""


def _options(rows):
    grouped = {}
    seen = set()
    for row in rows:
        if (
            type(row) is not tuple
            or len(row) != 4
            or any(type(v) is not int for v in row)
        ):
            raise ValueError("expected four integers per option")
        key, group, units, gain = row
        if key in seen:
            raise ValueError("duplicate option ID")
        if not units:
            raise ValueError("zero units")
        seen.add(key)
        grouped.setdefault(group, []).append((key, units, gain))
    return grouped


def choose(rows, limit):
    """Choose at most one option per group and return its sorted option IDs.

    Each option is an indivisible, nonempty bundle on exactly one side.
    Zero-unit options are invalid even if the claimed gain is positive.
    Rows are (unique ID, group, signed units, signed total gain). Positive
    units enter and negative units leave. Balance both sides exactly and
    limit the units entering. Maximize total gain, then minimize units
    entering, option count and finally the tuple of IDs. An empty choice
    is legal. This example is intended for small integer limits.
    """
    if type(rows) is not tuple or type(limit) is not int or limit < 0:
        raise ValueError("expected a tuple and a nonnegative integer limit")
    # For each (in, out) keep (negative gain, option count, sorted IDs).
    # Equal-length sorted ID tuples retain their order under a common
    # insertion. Every remaining group is available to both alternatives.
    states = {(0, 0): (0, 0, ())}
    for options in _options(rows).values():
        updated = states.copy()
        for (added, removed), (cost, count, ids) in states.items():
            for key, units, gain in options:
                target = (added + max(units, 0), removed + max(-units, 0))
                if max(target) > limit:
                    continue
                candidate = (cost - gain, count + 1, tuple(sorted((*ids, key))))
                if target not in updated or candidate < updated[target]:
                    updated[target] = candidate
        states = updated
    return min(
        (cost, added, count, ids)
        for (added, removed), (cost, count, ids) in states.items()
        if added == removed
    )[-1]

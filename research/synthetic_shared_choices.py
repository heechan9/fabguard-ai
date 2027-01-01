"""Standalone set selection exercise with a frozen prefix and two rankings."""


def _validate(order):
    if type(order) is not tuple or any(type(x) is not int for x in order):
        raise ValueError("expected a tuple of integer IDs")
    if len(order) != len(set(order)):
        raise ValueError("IDs must be unique")


def shared_choices(baseline, left, right, capacity, frozen):
    """Return a tuple of selected IDs in baseline order, not execution order.

    Both alternative orders span the full pool. Remove the frozen prefix
    before asking whether a remaining ID is in both shortlists or neither.
    Pair the strongest joint additions with the weakest joint removals.
    Resolve ties in favor of earlier baseline IDs.
    """
    for order in (baseline, left, right):
        _validate(order)
    if not set(baseline) == set(left) == set(right):
        raise ValueError("pool mismatch")
    if type(capacity) is not int or type(frozen) is not int:
        raise ValueError("integer counts required")
    if not 0 <= frozen <= capacity <= len(baseline):
        raise ValueError("counts outside pool")

    prefix = set(baseline[:frozen])
    seats = capacity - frozen
    old = set(baseline[frozen:capacity])

    def ranks(order):
        suffix = (x for x in order if x not in prefix)
        return {x: i for i, x in enumerate(suffix)}

    a, b = ranks(left), ranks(right)
    inside = [x for x in baseline[frozen:capacity] if min(a[x], b[x]) >= seats]
    outside = [x for x in baseline[capacity:] if max(a[x], b[x]) < seats]
    inside.reverse()
    inside.sort(key=lambda x: -min(a[x], b[x]))
    outside.sort(key=lambda x: max(a[x], b[x]))
    count = min(len(inside), len(outside))
    chosen = prefix | (old - set(inside[:count])) | set(outside[:count])
    return tuple(x for x in baseline if x in chosen)

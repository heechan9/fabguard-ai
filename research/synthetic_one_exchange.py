"""Single exchange between two sides of a synthetic ordered list."""


def _validate(order):
    if type(order) is not tuple or any(type(x) is not int for x in order):
        raise ValueError("expected a tuple of integer IDs")
    if len(order) != len(set(order)):
        raise ValueError("IDs must be unique")


def one_exchange(base, left, right, capacity, frozen):
    """Return the selected IDs in base order after at most one exchange.

    Each order is a complete permutation. Compare positions in the full
    alternative orders. A positive improvement in both orders is required.
    Maximize the smaller positional gain. For a tie, prefer the earlier
    incoming ID in base order, then release the later incumbent.
    The frozen prefix cannot be released. This enumerates all eligible
    pairs, taking quadratic time in the worst case and linear space.
    """
    for seq in (base, left, right):
        _validate(seq)
    if not set(base) == set(left) == set(right):
        raise ValueError("pool mismatch")
    if type(capacity) is not int or type(frozen) is not int:
        raise ValueError("expected integer counts")
    if not 0 <= frozen <= capacity <= len(base):
        raise ValueError("invalid counts")

    a = {x: i for i, x in enumerate(left)}
    b = {x: i for i, x in enumerate(right)}
    best_gain = 0
    pair = None
    eligible = base[frozen:capacity]
    for incoming in base[capacity:]:
        for outgoing in reversed(eligible):
            gain = min(a[outgoing] - a[incoming], b[outgoing] - b[incoming])
            if gain > best_gain:
                best_gain = gain
                pair = (incoming, outgoing)
    selected = base[:capacity]
    if pair is None:
        return selected
    incoming, outgoing = pair
    return tuple(x for x in selected if x != outgoing) + (incoming,)

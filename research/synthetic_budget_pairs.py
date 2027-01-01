"""Pair synthetic proposals within one pool without expanding its budget."""


def budget_pairs(rows, limit):
    """Return (donor, recipient) IDs for at most limit one-unit transfers.

    Each tuple is (integer ID, size, initial quota, proposed quota).
    Supply only proposals already eligible for consideration. Larger groups
    have priority on each side, with lower IDs breaking ties. A donor must
    retain at least one place. Only empty groups may receive a first place.
    """
    if type(limit) is not int or limit < 0 or type(rows) is not tuple:
        raise ValueError("expected a tuple and a nonnegative integer limit")
    seen = set()
    donors = []
    recipients = []
    for row in rows:
        if type(row) is not tuple or len(row) != 4 or any(type(x) is not int for x in row):
            raise ValueError("expected four integers")
        key, size, old, new = row
        if key in seen or not (0 <= old <= size and 0 <= new <= size):
            raise ValueError("duplicate ID or invalid quota")
        seen.add(key)
        if old >= 2 and new == old - 1:
            donors.append((-size, key))
        if old == 0 and new == 1:
            recipients.append((-size, key))
    return tuple(
        (source[1], target[1])
        for source, target in zip(sorted(donors)[:limit], sorted(recipients)[:limit])
    )

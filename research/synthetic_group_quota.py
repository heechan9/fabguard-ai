"""Standalone exercise on synthetic orders. No input files or model calls."""

from collections import Counter


def _ids(values):
    if type(values) is not tuple or any(type(item) is not int for item in values):
        raise ValueError("expected a tuple of integer IDs")
    if len(set(values)) != len(values):
        raise ValueError("duplicate ID")


def preserve_counts(labels, original, priority):
    """Select the first available IDs per original group count in priority order.

    IDs are positions in the tuple of integer labels. Original is a subset
    without repetition. Priority must cover the complete pool, even if no
    slots are requested.
    """
    if type(labels) is not tuple or any(type(label) is not int for label in labels):
        raise ValueError("expected integer group labels")
    _ids(original)
    _ids(priority)
    if set(priority) != set(range(len(labels))) or not set(original) <= set(priority):
        raise ValueError("inconsistent pool")
    remaining = Counter(labels[item] for item in original)
    selected = []
    for item in priority:
        group = labels[item]
        if remaining[group] > 0:
            selected.append(item)
            remaining[group] -= 1
    return tuple(selected)

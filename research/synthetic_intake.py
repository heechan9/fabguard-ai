"""Review-only triage for invented group and record IDs. No data access.

A token is an externally supplied link to a prior or repeated observation,
not a similarity score. A clear screen still requires independent review.
"""
from collections import Counter
from typing import NamedTuple


class Item(NamedTuple):
    group: int
    member: int
    links: frozenset
    clock: tuple


def _valid_id(value):
    return type(value) is int and value >= 0


def _check(rows):
    if type(rows) is not tuple or not rows:
        raise ValueError("nonempty tuple required")
    keys = set()
    for row in rows:
        if type(row) is not Item or not _valid_id(row.group) or not _valid_id(row.member):
            raise ValueError("invalid item")
        key = (row.group, row.member)
        if key in keys:
            raise ValueError("duplicate member")
        keys.add(key)
        if type(row.links) is not frozenset or not row.links or not all(map(_valid_id, row.links)):
            raise ValueError("invalid observation links")
        if type(row.clock) is not tuple or len(row.clock) != 4:
            raise ValueError("expected four ticks")
        if any(t is not None and not _valid_id(t) for t in row.clock):
            raise ValueError("invalid tick")


def screen(reference, candidates, freeze):
    """Return group-level reasons in one common clock and group namespace.

    Clock fields: observed, received, result produced, result available.
    Missing timing is retrospective-only at best. Each known violation
    remains visible even if another tick is missing. Late records are
    included in duplicate checks, never silently dropped. Distinct members
    must not reuse observation links, even within the same candidate group.
    An empty reference tuple allows diagnostics only. Every group then
    gets a missing_reference flag, including otherwise clean groups.
    """
    if type(reference) is not tuple or reference:
        _check(reference)
    _check(candidates)
    if not _valid_id(freeze):
        raise ValueError("invalid freeze")
    groups = {row.group for row in reference}
    known = {link for row in reference for link in row.links}
    counts = Counter(link for row in candidates for link in row.links)
    result = {}
    for row in candidates:
        flags = result.setdefault(row.group, set())
        if not reference:
            flags.add("missing_reference")
        if row.group in groups:
            flags.add("known_group")
        if not row.links.isdisjoint(known):
            flags.add("known_observation")
        if any(counts[k] > 1 for k in row.links):
            flags.add("repeated_observation")
        if None in row.clock:
            flags.add("missing_time")
        event, received, made, available = row.clock
        ticks = [v for v in (event, received, freeze, made, available) if v is not None]
        if ticks != sorted(ticks) or made == freeze or available == freeze:
            flags.add("time_conflict")
    return {key: frozenset(flags) for key, flags in result.items()}

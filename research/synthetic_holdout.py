"""Audit disjoint groups and fixed-budget comparisons on synthetic examples.

Keys are case-sensitive canonical tokens. Resolve aliases and fingerprint the
actual model inputs before calling. These checks do not infer physical identity,
verify acquisition times, or establish that labels stayed hidden during fitting.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from re import fullmatch


def _key(token: str) -> str:
    if type(token) is not str or not fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", token):
        raise ValueError("expected a canonical token")
    return token


@dataclass(frozen=True, slots=True, kw_only=True)
class Example:
    case: str
    group: str
    fingerprint: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Counts:
    budget: int
    positives: int
    baseline_hits: int
    candidate_hits: int
    shared_selections: int
    gained: int
    lost: int


def _index(rows: Iterable[Example]) -> tuple[set[str], set[str], set[str]]:
    cases: set[str] = set()
    groups: set[str] = set()
    fingerprints: set[str] = set()
    for row in rows:
        if type(row) is not Example:
            raise ValueError("expected Example")
        case = _key(row.case)
        fingerprint = _key(row.fingerprint)
        if case in cases or fingerprint in fingerprints:
            raise ValueError("repeated case or input")
        cases.add(case)
        groups.add(_key(row.group))
        fingerprints.add(fingerprint)
    if not cases:
        raise ValueError("empty partition")
    return cases, groups, fingerprints


def check_partitions(*, training: Iterable[Example], evaluation: Iterable[Example]) -> frozenset[str]:
    """Require separate cases, groups and input fingerprints across the split."""
    train_cases, train_groups, train_inputs = _index(training)
    cases, groups, inputs = _index(evaluation)
    if train_cases & cases or train_groups & groups or train_inputs & inputs:
        raise ValueError("overlapping partitions")
    return frozenset(cases)


def compare_picks(
    *,
    training: Iterable[Example],
    evaluation: Iterable[Example],
    answers: Iterable[tuple[str, int]],
    baseline: Iterable[str],
    candidate: Iterable[str],
    budget: int,
) -> Counts:
    """Score two frozen lists against one complete binary answer ledger.

    Supply a separate row for each answer so duplicate keys remain observable.
    No threshold fitting, budget inference or replacement of invalid picks.
    """
    cases = check_partitions(training=training, evaluation=evaluation)
    if type(budget) is not int or not 0 < budget <= len(cases):
        raise ValueError("invalid budget")

    def picks(items: Iterable[str]) -> set[str]:
        if isinstance(items, (str, bytes)):
            raise ValueError("expected a selection list")
        selected: set[str] = set()
        for item in items:
            key = _key(item)
            if key not in cases or key in selected:
                raise ValueError("unknown or duplicate pick")
            selected.add(key)
        if len(selected) != budget:
            raise ValueError("budget mismatch")
        return selected

    before = picks(baseline)
    after = picks(candidate)
    seen: set[str] = set()
    positive: set[str] = set()
    for name, value in answers:
        key = _key(name)
        if key not in cases or key in seen:
            raise ValueError("unknown or duplicate answer")
        if type(value) is not int or value not in (0, 1):
            raise ValueError("expected a binary integer")
        seen.add(key)
        if value:
            positive.add(key)
    if seen != cases:
        raise ValueError("incomplete answers")
    return Counts(
        budget=budget,
        positives=len(positive),
        baseline_hits=len(before & positive),
        candidate_hits=len(after & positive),
        shared_selections=len(before & after),
        gained=len((after - before) & positive),
        lost=len((before - after) & positive),
    )

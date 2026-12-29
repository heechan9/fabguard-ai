"""Compare two frozen loss functions with equal weights at different levels.

This offline helper checks a supplied identity ledger. It cannot infer which
files share an origin. Before calling, resolve aliases and supply globally
unique, case-sensitive tokens for physical groups and comparison cases.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from re import fullmatch


def _token(value: str) -> None:
    if type(value) is not str or not fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", value):
        raise ValueError("expected a canonical identity token")


def _loss(value: float) -> Fraction:
    """Use only nonnegative finite built-in floats or exactly representable ints."""
    if type(value) not in (float, int):
        raise ValueError("expected a numeric loss")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("unrepresentable loss") from exc
    if not isfinite(number) or number < 0 or number != value:
        raise ValueError("invalid loss")
    return Fraction(number)


def _mean(values: Iterable[Fraction]) -> Fraction:
    entries = tuple(values)
    return sum(entries, Fraction(0)) / len(entries)


@dataclass(frozen=True, kw_only=True, slots=True)
class Pair:
    """One case. Callers must label the methods correctly at extraction."""

    source: str
    group: str
    case: str
    fingerprint: str
    baseline: float
    candidate: float

    def __post_init__(self) -> None:
        for token in (self.source, self.group, self.case, self.fingerprint):
            _token(token)
        _loss(self.baseline)
        _loss(self.candidate)


def compare_sources(rows: Iterable[Pair]) -> dict[str, Fraction]:
    """Return exact means of paired changes, candidate loss minus baseline loss.

    Supply one row per paired case in one task with common units and support:
    source, group, case, canonical input fingerprint, baseline, candidate.
    All IDs are global within this call. Repeated cases or fingerprints are
    rejected even across different sources. Groups can contain many distinct
    cases, but each group belongs to one source. Multiple sources need not
    have the same number of groups. Independent sampling is not implied.

    'case' weights each row equally. 'group' first averages within groups.
    'source' gives each source equal weight after equal weighting of its
    groups. The sign of these averages can differ. Negative means less loss.
    """
    seen_cases: set[str] = set()
    seen_inputs: set[str] = set()
    owner: dict[str, str] = {}
    groups: dict[str, list[Fraction]] = {}
    for row in rows:
        if type(row) is not Pair:
            raise ValueError("expected a named Pair")
        if row.case in seen_cases or row.fingerprint in seen_inputs:
            raise ValueError("repeated case or input")
        if owner.setdefault(row.group, row.source) != row.source:
            raise ValueError("group assigned to multiple sources")
        change = _loss(row.candidate) - _loss(row.baseline)
        seen_cases.add(row.case)
        seen_inputs.add(row.fingerprint)
        groups.setdefault(row.group, []).append(change)

    if not groups:
        raise ValueError("no paired cases")
    per_source: dict[str, list[Fraction]] = {}
    for group, deltas in groups.items():
        per_source.setdefault(owner[group], []).append(_mean(deltas))
    return {
        "case": _mean(d for values in groups.values() for d in values),
        "group": _mean(d for values in per_source.values() for d in values),
        "source": _mean(_mean(values) for values in per_source.values()),
    }

"""Fictional evaluation helpers for an isolated code-review benchmark.

Not imported by FabGuard. No real measurements or operational decisions.
"""
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Event:
    case_id: str
    group_id: str
    measured_at: int
    label_at: int
    flagged: bool
    score: float


def training_events(events: Iterable[Event], cutoff: int) -> list[Event]:
    """Use only events whose features AND label were available by cutoff."""
    return [event for event in events if event.measured_at <= cutoff]


def paired_delta(
    baseline: dict[str, float], candidate: dict[str, float]
) -> float:
    """Average candidate-minus-baseline on the same nonempty case cohort."""
    if len(baseline) != len(candidate) or not baseline:
        raise ValueError("cohort mismatch")
    return mean(candidate_value - baseline_value
                for baseline_value, candidate_value in
                zip(baseline.values(), candidate.values()))


def group_macro_recall(events: Iterable[Event], selected: set[str]) -> float:
    """Mean capture fraction over groups with any flagged event, including
    groups with zero captures.
    """
    flagged_by_group: dict[str, int] = defaultdict(int)
    captured_by_group: dict[str, int] = defaultdict(int)
    for event in events:
        if event.flagged:
            flagged_by_group[event.group_id] += 1
            if event.case_id in selected:
                captured_by_group[event.group_id] += 1
    if not flagged_by_group:
        raise ValueError("no flagged groups")
    return mean(count / flagged_by_group[group]
                for group, count in captured_by_group.items())


def inspect(events: Iterable[Event], budget: int) -> list[str]:
    """Select up to budget distinct physical groups, filling available slots."""
    if budget < 0:
        raise ValueError("negative budget")
    prioritized = sorted(events, key=lambda e: (-e.score, e.case_id))
    return list(dict.fromkeys(event.group_id for event in prioritized[:budget]))


def valid_budget(rows: int, requested: int) -> int:
    """Clamp a nonnegative requested budget to the number of available rows."""
    if rows < 0 or requested < 0:
        raise ValueError("negative count")
    return min(rows, requested)

"""Isolated synthetic fixture for comparing automated review behavior.

All records are fictional. This is not imported by FabGuard, not a model,
and not intended for merging or production use.
"""
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Reading:
    case_id: str
    observed_at: str
    residual: float


def unique_readings(rows: Iterable[Reading]) -> dict[str, Reading]:
    """Index by case ID; reject repeated identifiers instead of losing rows."""
    return {row.case_id: row for row in rows}


def mean_error(values: Iterable[float]) -> float:
    """Return the mean of finite, nonnegative error values; reject bad input."""
    accepted = []
    for value in values:
        if value < 0:
            raise ValueError("negative error")
        accepted.append(value)
    if not accepted:
        raise ValueError("empty error sample")
    return sum(accepted) / len(accepted)


def before_cutoff(rows: Iterable[Reading], cutoff: str) -> list[Reading]:
    """Select readings at or before an ISO-8601 cutoff, including UTC offsets."""
    return [row for row in rows if row.observed_at <= cutoff]


def select_budget(rows: Iterable[Reading], budget: int) -> list[Reading]:
    """Select at most budget readings, highest residual first; tie by case ID."""
    if budget < 0:
        raise ValueError("negative budget")
    return sorted(rows, key=lambda row: (-row.residual, row.case_id))[:budget]

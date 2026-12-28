"""Synthetic, offline exercise in fixed-budget inspection. No model or I/O.

The caller freezes a closed batch and a total order before the first round.
Each input is one distinct product. Higher scores come first, ties use a
unique integer key assigned before any inspections. Use a fresh batch key
per plan. Time is integer ticks from the first decision (tick zero).
"""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Item:
    key: int
    group: str
    score: float


@dataclass(frozen=True)
class Report:
    """One immutable final result, with time of availability to the selector."""

    batch: str
    key: int
    available: int
    failed: bool


@dataclass(frozen=True)
class Decision:
    first: tuple[int, ...]
    second: tuple[int, ...]
    complete: bool


def _name(value: str) -> bool:
    return type(value) is str and bool(value.strip()) and value == value.strip()


@dataclass(frozen=True)
class Plan:
    """Select one leader per group until the first quota is reached.

    Only a complete round available strictly before the deadline can
    prioritize groups with a detected failure. Both priority tiers retain
    the frozen order. Missing or delayed feedback uses the remaining
    original order. Duplicate, unrelated or malformed reports are errors.
    """

    batch: str
    items: tuple[Item, ...]
    budget: int
    quota: int
    deadline: int

    def __post_init__(self) -> None:
        if not _name(self.batch) or type(self.items) is not tuple:
            raise ValueError("expected a batch name and immutable item tuple")
        if any(type(v) is not int for v in (self.budget, self.quota, self.deadline)):
            raise ValueError("integer counts and time required")
        if not 0 < self.quota < self.budget <= len(self.items) or self.deadline <= 0:
            raise ValueError("invalid budget, quota or deadline")
        for x in self.items:
            if (
                type(x) is not Item
                or type(x.key) is not int
                or not _name(x.group)
                or type(x.score) is not float
                or not isfinite(x.score)
            ):
                raise ValueError("invalid item")
        if len({x.key for x in self.items}) != len(self.items):
            raise ValueError("duplicate product key")
        if len({x.group for x in self.items}) < self.quota:
            raise ValueError("insufficient distinct groups")
        ordered = sorted(self.items, key=lambda x: (-x.score, x.key))
        object.__setattr__(self, "items", tuple(ordered))

    def first_round(self) -> tuple[int, ...]:
        leaders: dict[str, int] = {}
        for item in self.items:
            leaders.setdefault(item.group, item.key)
            if len(leaders) == self.quota:
                break
        return tuple(leaders.values())

    def decide(self, reports: tuple[Report, ...]) -> Decision:
        if type(reports) is not tuple:
            raise ValueError("expected an immutable snapshot of reports")
        first = self.first_round()
        chosen = set(first)
        seen: set[int] = set()
        timely: dict[int, bool] = {}
        for report in reports:
            if (
                type(report) is not Report
                or not _name(report.batch)
                or report.batch != self.batch
                or type(report.key) is not int
                or report.key not in chosen
                or report.key in seen
                or type(report.available) is not int
                or report.available < 0
                or type(report.failed) is not bool
            ):
                raise ValueError("invalid, foreign or duplicate first-round report")
            seen.add(report.key)
            if report.available < self.deadline:
                timely[report.key] = report.failed

        complete = len(timely) == self.quota
        priority = (
            {x.group for x in self.items if timely.get(x.key, False)}
            if complete
            else set()
        )
        pending = [x for x in self.items if x.key not in chosen]
        # Stable partition preserves the order in each tier.
        pending.sort(key=lambda x: x.group not in priority)
        second = tuple(x.key for x in pending[: self.budget - self.quota])
        if (
            len(first) != self.quota
            or len(first + second) != len(set(first + second))
            or len(first + second) != self.budget
        ):
            raise RuntimeError("inspection budget invariant")
        return Decision(first, second, complete)

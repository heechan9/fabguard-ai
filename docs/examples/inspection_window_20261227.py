"""Offline synthetic exercise for a fictional inspection window. No runtime integration."""

from collections import Counter
from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Reading:
    """Unique observation with integer times on one clock and a finite priority."""

    serial: int
    group: str
    observed: int
    confirmed: int
    priority: float
    flagged: bool


def summarize(readings: list[Reading], cutoff: int, slots: int) -> dict:
    """Report retrospective coverage of a fictional inspection queue.

    Use observations and their confirmed labels available by cutoff (inclusive).
    Spend one slot per distinct group, in descending order of its best priority,
    until slots or groups run out. Ties use the smaller observation serial.
    Inspecting a group checks every eligible reading in it. Return the mean
    fraction of flags captured across groups with flags, or None if none exist.
    """
    if type(slots) is not int or slots < 0:
        raise ValueError("expected a nonnegative slot count")

    window = [r for r in readings if r.observed <= cutoff]
    ranked = sorted(window, key=lambda r: (-r.priority, r.serial))
    selected = list(dict.fromkeys(r.group for r in ranked[:slots]))

    flagged = Counter(r.group for r in window if r.flagged)
    captured = Counter(r.group for r in window if r.flagged and r.group in selected)
    fractions = [count / flagged[group] for group, count in captured.items()]
    return {
        "groups": selected,
        "flagged": sum(flagged.values()),
        "coverage": mean(fractions) if fractions else None,
    }

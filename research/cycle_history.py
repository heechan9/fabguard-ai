"""Past exposure for a complete synthetic sensor event stream.

Use one stream per machine. The caller supplies trusted run and reset IDs,
consecutive positions from one, and integer ticks on a common clock per run.
The current event is checked for availability, but only its predecessors
in the same reset cycle contribute to its prior exposure.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Event:
    run: int
    cycle: int
    position: int
    ready: int
    decision: int
    duration: float
    sensor: float


def _number(value: float) -> float:
    if type(value) not in (int, float):
        raise ValueError("expected a finite real number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError("numeric overflow") from exc
    if not isfinite(result):
        raise ValueError("nonfinite measurement")
    return result


def prior_exposure(events: Iterable[Event]) -> tuple[float, ...]:
    """Return one total per input in order. Never sort or repair a stream.

    Runs and cycles may skip IDs, but must increase on transition. A reading
    available exactly at a decision is allowed. Decisions must increase
    strictly within a run. Durations are in caller-specified units.
    """
    previous = None
    total = 0.0
    output = []
    for row in events:
        if not isinstance(row, Event):
            raise TypeError("expected an event")
        key = (row.run, row.cycle, row.position)
        ticks = (row.ready, row.decision)
        if any(type(v) is not int or v < 0 for v in (*key, *ticks)):
            raise ValueError("expected nonnegative integer identifiers and ticks")
        if row.ready > row.decision:
            raise ValueError("late sensor data")
        if previous is not None:
            if key <= (previous.run, previous.cycle, previous.position):
                raise ValueError("duplicate or reordered event")
            if row.run == previous.run and row.decision <= previous.decision:
                raise ValueError("decisions must increase within run")
        same_cycle = previous is not None and key[:2] == (previous.run, previous.cycle)
        if same_cycle:
            if row.position != previous.position + 1:
                raise ValueError("gap in cycle")
        else:
            if row.position != 1:
                raise ValueError("missing cycle start")
            total = 0.0
        duration = _number(row.duration)
        _number(row.sensor)
        if duration < 0:
            raise ValueError("negative duration")
        output.append(total)
        total += duration
        if not isfinite(total):
            raise ValueError("exposure overflow")
        previous = row
    if not output:
        raise ValueError("empty event stream")
    return tuple(output)

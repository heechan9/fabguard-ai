"""Select historical keys by availability, before reading features or outcomes.

Every clock is an integer tick on the same timeline. Supply one immutable
snapshot per key, including the time the inputs could actually be read and the
time the final outcome was available. No guesses for missing timestamps.
This is a training cutoff only. It cannot certify a source's provenance,
infer delays or check whether the original features encoded an outcome.
"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Availability:
    key: int
    observed_at: int
    inputs_ready_at: int | None
    final_ready_at: int | None


def _tick(value: int) -> int:
    # Reject bool, floats and NaN rather than letting comparisons silently pass.
    if type(value) is not int:
        raise ValueError("expected an integer tick or key")
    return value


def training_keys(rows: Iterable[Availability], *, cutoff: int) -> tuple[int, ...]:
    """Return eligible keys in observation order, breaking ties by key.

    Equal-to-cutoff times are excluded. Unknown availability means ineligible.
    Malformed metadata or repeated keys anywhere invalidate the snapshot.
    Input delivery and outcome delivery can arrive in either order.
    """
    _tick(cutoff)
    seen: set[int] = set()
    eligible: list[tuple[int, int]] = []
    for row in rows:
        key = _tick(row.key)
        if key in seen:
            raise ValueError("duplicate key")
        seen.add(key)
        observed = _tick(row.observed_at)
        inputs, final = row.inputs_ready_at, row.final_ready_at
        for ready in (inputs, final):
            if ready is not None and _tick(ready) < observed:
                raise ValueError("availability precedes observation")
        if inputs is not None and final is not None and max(inputs, final) < cutoff:
            eligible.append((observed, key))
    return tuple(key for _, key in sorted(eligible))

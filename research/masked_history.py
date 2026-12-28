"""Synthetic checks for input-only history and masked reconstruction targets.

Integer ticks share one clock. The caller supplies one immutable record per key.
Rows eligible for a label still need a known normal label before normal-only use.
These checks cannot establish what the clocks or features mean at the source.
"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Record:
    key: int
    observed: int
    inputs_ready: int | None
    outcome_ready: int | None


@dataclass(frozen=True)
class History:
    labeled: tuple[int, ...]
    pending: tuple[int, ...]


def _integer(value: int) -> int:
    if type(value) is not int:
        raise ValueError("integer tick or key required")
    return value


def split_history(rows: Iterable[Record], *, cutoff: int) -> History:
    """Return disjoint labeled and input-only keys in observation and key order.

    All clocks used for admission must be strictly earlier than the cutoff.
    Missing input availability excludes a row even when its label is available.
    Missing outcome availability only permits input-only use.
    """
    _integer(cutoff)
    seen: set[int] = set()
    labeled: list[tuple[int, int]] = []
    pending: list[tuple[int, int]] = []
    for row in rows:
        key = _integer(row.key)
        if key in seen:
            raise ValueError("duplicate key")
        seen.add(key)
        obs = _integer(row.observed)
        for tick in (row.inputs_ready, row.outcome_ready):
            if tick is not None and _integer(tick) < obs:
                raise ValueError("availability before observation")
        if row.inputs_ready is None or row.inputs_ready >= cutoff:
            continue
        dest = (
            labeled
            if row.outcome_ready is not None and row.outcome_ready < cutoff
            else pending
        )
        dest.append((obs, key))
    return History(
        tuple(k for _, k in sorted(labeled)), tuple(k for _, k in sorted(pending))
    )


def masked_targets(observed: Iterable[bool], hidden: Iterable[bool]) -> tuple[int, ...]:
    """Return target positions for a row. Supply observed flags before imputation.

    The hidden block can span absent measurements. Never score those positions.
    An empty result means there is no target, not a zero reconstruction error.
    """
    result = []
    for i, (known, masked) in enumerate(zip(observed, hidden, strict=True)):
        if type(known) is not bool or type(masked) is not bool:
            raise ValueError("boolean flags only")
        if known and masked:
            result.append(i)
    return tuple(result)

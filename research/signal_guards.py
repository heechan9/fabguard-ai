"""Offline checks for synthetic sensor batches. Callers supply order and training bounds."""

import math
from fractions import Fraction


def _number(x: float) -> float:
    if type(x) not in (float, int):
        raise ValueError("expected a finite number")
    try:
        value = float(x)
    except OverflowError as exc:
        raise ValueError("number out of range") from exc
    if not math.isfinite(value) or value != x:
        raise ValueError("expected a finite, exactly representable number")
    return value


def _as_float(value: Fraction) -> float:
    """Allow binary64 rounding but reject loss of a nonzero result to zero."""
    try:
        result = _number(float(value))
    except OverflowError as exc:
        raise ValueError("result exceeds float range") from exc
    if value and result == 0:
        raise ValueError("result underflow")
    return result


def _center(values: list[float]) -> Fraction:
    """Compute an exact midpoint even if the intermediate sum would overflow."""
    values.sort()
    n = len(values)
    return (Fraction(values[(n - 1) // 2]) + Fraction(values[n // 2])) / 2


def excursion(value: float, low: float, high: float) -> float:
    """Distance in units of finite positive float width, rounded in binary64."""
    x, lo, hi = map(_number, (value, low, high))
    width = _number(hi - lo)
    if width <= 0:
        raise ValueError("training interval needs positive width")
    if lo <= x <= hi:
        return 0.0
    distance = max(lo - x, x - hi)
    if math.isfinite(distance):
        result = _number(distance / width)
    else:
        edge = hi if x > hi else lo
        result = _as_float(abs(Fraction(x) - Fraction(edge)) / Fraction(width))
    if result == 0:
        raise ValueError("excursion underflow")
    return result


def core_gap(states: list[int], levels: list[float], shift: int = 0) -> float | None:
    """Median on minus off. Require five equal states around each center.

    One value per time bin. States are 1 (on), 0 (off), or -1 (unknown).
    Positive shifts read later levels. No wrapping or padding. Return None
    if either core is absent. This cannot establish physical synchronization.
    """
    if (
        type(states) is not list
        or type(levels) is not list
        or len(states) != len(levels)
    ):
        raise ValueError("unaligned grids")
    if type(shift) is not int or abs(shift) > 2:
        raise ValueError("shift outside guard band")
    if any(type(s) is not int or s not in (-1, 0, 1) for s in states):
        raise ValueError("unknown state code")
    values = [_number(x) for x in levels]
    bins: tuple[list[float], list[float]] = ([], [])
    for i in range(2, len(states) - 2):
        s = states[i]
        if s >= 0 and states[i - 2 : i + 3] == [s] * 5:
            bins[s].append(values[i + shift])
    if not all(bins):
        return None
    return _as_float(_center(bins[1]) - _center(bins[0]))


def spread(ranked: list[tuple[str, str]], quota: int) -> list[str]:
    """Select one item per cycle first, then refill in input order.

    Supply one completed batch of (item ID, cycle ID) pairs in descending
    priority order, already tie-broken without labels. Validate all rows.
    """
    if type(quota) is not int or not 0 < quota <= len(ranked):
        raise ValueError("invalid quota")
    seen: set[str] = set()
    cycles: set[str] = set()
    first: list[str] = []
    rest: list[str] = []
    for row in ranked:
        if type(row) is not tuple or len(row) != 2:
            raise ValueError("expected an item and cycle pair")
        item, cycle = row
        if any(type(x) is not str or not x or x.strip() != x for x in (item, cycle)):
            raise ValueError("invalid ID")
        if item in seen:
            raise ValueError("duplicate item")
        seen.add(item)
        if cycle in cycles:
            rest.append(item)
        else:
            first.append(item)
            cycles.add(cycle)
    return (first + rest)[:quota]

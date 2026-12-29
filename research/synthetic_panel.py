"""Offline selection and recovery checks for one invented inspection panel.

The caller freezes a ranking and its coordinate transform before selection.
For a recovery trial, give only the masked tuple to the estimator. Keep the
original readings in the evaluator. Indices are zero based throughout.
Numeric readings and coordinates use binary64 precision. Reject nonfinite
values or conversion of a nonzero value to zero. The caller must rescale
inputs that would lose meaningful differences when rounded to binary64.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from itertools import islice
from math import dist, isfinite
from numbers import Integral, Real


def _index(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError("expected an integer")
    return int(value)


def _number(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("expected a real number")
    try:
        result = float(value)
    except OverflowError as error:
        raise ValueError("outside floating point range") from error
    if not isfinite(result):
        raise ValueError("nonfinite reading")
    if result == 0 and value != 0:
        raise ValueError("nonzero number underflowed to zero")
    return result


def select_panel(
    ranked: Iterable[tuple[int, Iterable[float]]], *, keep: int
) -> tuple[int, ...]:
    """Keep the prefix and add one candidate farthest from its nearest anchor.

    Input order defines priority and breaks distance ties. Supply only the
    eligible pool for a single decision, using a common feature space.
    """
    prefix = _index(keep)
    keys = []
    features = []
    for key, row in ranked:
        point = tuple(_number(x) for x in row)
        if not point or (features and len(point) != len(features[0])):
            raise ValueError("inconsistent or empty coordinates")
        keys.append(_index(key))
        features.append(point)
    if not 0 < prefix < len(keys):
        raise ValueError("need anchors and at least one candidate")
    if len(set(keys)) != len(keys):
        raise ValueError("repeated identifier")

    anchors = features[:prefix]

    def distance_to_panel(i: int) -> float:
        nearest = min(dist(features[i], anchor) for anchor in anchors)
        if not isfinite(nearest):
            raise ValueError("rescale coordinates before comparing")
        return nearest

    extra = max(range(prefix, len(keys)), key=distance_to_panel)
    return (*keys[:prefix], keys[extra])


@dataclass(frozen=True)
class Recovery:
    count: int
    mean_fraction: float
    worst_fraction: float

    def __post_init__(self) -> None:
        count = _index(self.count)
        mean = _number(self.mean_fraction)
        peak = _number(self.worst_fraction)
        if count < 1 or not 0 <= mean <= peak:
            raise ValueError("invalid recovery summary")
        # Use the same binary64 rounding as the scorer for the lowest possible mean.
        if (peak > 0 and mean == 0) or mean < float(Fraction(peak) / count):
            raise ValueError("mean inconsistent with count and maximum")
        object.__setattr__(self, "count", count)
        object.__setattr__(self, "mean_fraction", mean)
        object.__setattr__(self, "worst_fraction", peak)


def _window(length: int, start: int, stop: int) -> range:
    """Require a nonempty interior interval with both boundary indices."""
    first, last = _index(start), _index(stop)
    if not 0 < first < last < length:
        raise ValueError("expected an interior interval [start, stop)")
    return range(first, last)


def mask_panel(
    row: Iterable[float | None], *, start: int, stop: int
) -> tuple[float | None, ...]:
    """Hide an interval, preserving genuine gaps. Require adjacent anchors."""
    values = tuple(row)
    gap = _window(len(values), start, stop)
    if values[gap.start - 1] is None or values[gap.stop] is None:
        raise ValueError("missing boundary observation")
    return tuple(
        None if i in gap or x is None else _number(x)
        for i, x in enumerate(values)
    )


def score_panel(
    original: Iterable[float | None],
    estimates: Iterable[float],
    *,
    start: int,
    stop: int,
) -> Recovery:
    """Score one estimate per hidden position, skipping absent reference data.

    Error is a fraction of the visible range. Scoring requires known targets
    and a positive finite float range. All supplied estimates must be finite.
    """
    reference = tuple(original)
    visible = mask_panel(reference, start=start, stop=stop)
    observed = [x for x in visible if x is not None]
    scale = max(observed) - min(observed)
    if not isfinite(scale) or scale <= 0:
        raise ValueError("undefined observed range")

    divisor = Fraction(scale)
    errors = []
    gap = _window(len(reference), start, stop)
    supplied = tuple(islice(estimates, len(gap) + 1))
    if len(supplied) != len(gap):
        raise ValueError("estimate count must match interval length")
    for i, estimate in zip(gap, supplied, strict=True):
        prediction = _number(estimate)
        y = reference[i]
        if y is not None:
            # Exact subtraction avoids overflow before division by a large scale.
            difference = abs(Fraction(_number(y)) - Fraction(prediction))
            errors.append(_number(difference / divisor))
    if not errors:
        raise ValueError("no observed targets")
    count = len(errors)
    peak = max(errors)
    mean = _number(sum(map(Fraction, errors), Fraction(0)) / count)
    return Recovery(count, mean, peak)

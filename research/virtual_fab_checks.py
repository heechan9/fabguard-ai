"""Audit a synthetic fab snapshot at a shared observation cutoff.

Use one exact integer clock for processing, paired flow and metrology. A
received delay flag does not imply the lot shipped or a sample was available.
See TestSyntheticSnapshot for the combined fixture. No file I/O, fitting,
process control, model admission or product decisions. IDs are opaque strings.
"""

from dataclasses import dataclass
from fractions import Fraction


def _ids(*values: str) -> None:
    if any(type(v) is not str or not v.strip() or v != v.strip() for v in values):
        raise ValueError("expected nonblank IDs without surrounding whitespace")


def _ticks(*values: int) -> None:
    if any(type(v) is not int or v < 0 for v in values):
        raise ValueError("expected nonnegative integer ticks")


@dataclass(frozen=True)
class Visit:
    run: str
    lot: str
    visit: str
    tool: str
    step: str
    recipe: str
    start: int
    finish: int | None
    received: int | None

    def __post_init__(self):
        _ids(self.run, self.lot, self.visit, self.tool, self.step, self.recipe)
        _ticks(self.start)
        if self.finish is not None:
            _ticks(self.finish)
            if self.finish <= self.start:
                raise ValueError("expected positive processing time")
        if self.received is not None:
            _ticks(self.received)
            if self.finish is None or self.received < self.finish:
                raise ValueError("invalid completion receipt")


@dataclass(frozen=True)
class Limits:
    tool: str
    step: str
    recipe: str
    frozen_at: int
    spc_upper: int
    nominal_upper: int | None = None

    def __post_init__(self):
        _ids(self.tool, self.step, self.recipe)
        _ticks(self.frozen_at, self.spc_upper)
        if self.nominal_upper is not None:
            _ticks(self.nominal_upper)
        if self.spc_upper == 0 or self.nominal_upper == 0:
            raise ValueError("expected positive duration limits")


@dataclass(frozen=True)
class DelayFlags:
    spc: bool
    augmented: bool


def delay_flags(
    visit: Visit, limits: Limits, *, as_of: int, uninterrupted: bool | None
) -> DelayFlags | None:
    """Compare an upper SPC limit with SPC plus a predeclared recipe ceiling.

    The optional ceiling must bound *all* nominal elapsed durations in this
    synthetic recipe, including clock tolerance. A training maximum does not
    provide that guarantee. Use None without such a bound. A hold (None) is
    unscored. The caller supplies interruption status known by as_of.
    """
    _ticks(as_of)
    if (visit.tool, visit.step, visit.recipe) != (limits.tool, limits.step, limits.recipe):
        raise ValueError("limits belong to a different process")
    if (
        limits.frozen_at >= visit.start
        or uninterrupted is not True
        or visit.finish is None
        or visit.received is None
        or visit.received > as_of
    ):
        return None
    elapsed = visit.finish - visit.start
    spc = elapsed > limits.spc_upper
    excess = limits.nominal_upper is not None and elapsed > limits.nominal_upper
    return DelayFlags(spc, spc or excess)


@dataclass(frozen=True)
class PlannedLot:
    """One shared plan per comparison. Demand identifies the frozen work trace."""

    lot: str
    scheduled: int
    demand: str

    def __post_init__(self):
        _ids(self.lot, self.demand)
        _ticks(self.scheduled)


@dataclass(frozen=True)
class Flow:
    plan: PlannedLot
    admitted: int | None
    shipped: int | None


@dataclass(frozen=True)
class Counts:
    shipped: int
    in_process: int
    awaiting_admission: int


@dataclass(frozen=True)
class Comparison:
    baseline: Counts
    candidate: Counts
    from_admission: Fraction | None
    from_schedule: Fraction | None


def _index(rows, expected, horizon):
    by_lot = {}
    waiting = wip = shipped = 0
    for row in rows:
        key = row.plan.lot
        if key in by_lot or expected.get(key) != row.plan:
            raise ValueError("duplicate, unknown or mismatched plan")
        by_lot[key] = row
        if row.admitted is None:
            if row.shipped is not None:
                raise ValueError("shipment without admission")
            waiting += 1
            continue
        _ticks(row.admitted)
        if not row.plan.scheduled <= row.admitted <= horizon:
            raise ValueError("admission outside the observation window")
        if row.shipped is None:
            wip += 1
            continue
        _ticks(row.shipped)
        if not row.admitted <= row.shipped <= horizon:
            raise ValueError("shipment outside the observation window")
        shipped += 1
    if by_lot.keys() != expected.keys():
        raise ValueError("missing planned lot")
    return by_lot, Counts(shipped, wip, waiting)


def _median(deltas: list[int]) -> Fraction:
    values = sorted(deltas)
    n = len(values)
    return Fraction(values[(n - 1) // 2] + values[n // 2], 2)


def compare_flows(
    plan: list[PlannedLot], baseline: list[Flow], candidate: list[Flow], *, horizon: int
) -> Comparison:
    """Pair two snapshots of one workload at a common inclusive horizon.

    Supply every planned lot in each arm, with None for events not observed by
    the horizon. Positive paired median savings favor the candidate. Withhold
    both medians if either arm is incomplete. Repeat separately for each seed.
    """
    _ticks(horizon)
    expected = {}
    for item in plan:
        if item.lot in expected or item.scheduled > horizon:
            raise ValueError("duplicate or future planned lot")
        expected[item.lot] = item
    if not expected:
        raise ValueError("empty plan")
    left, before = _index(baseline, expected, horizon)
    right, after = _index(candidate, expected, horizon)
    if min(before.shipped, after.shipped) < len(expected):
        return Comparison(before, after, None, None)

    admission, schedule = [], []
    for key in expected:
        a, b = left[key], right[key]
        # Both arms share the scheduled time, so it cancels in this difference.
        delta = a.shipped - b.shipped
        schedule.append(delta)
        admission.append(delta - a.admitted + b.admitted)
    return Comparison(before, after, _median(admission), _median(schedule))


@dataclass(frozen=True)
class PointKey:
    """Expected identity, independently checked on the ledger and the sample."""

    run: str
    lot: str
    visit: str
    tool: str
    step: str
    recipe: str
    wafer: str
    site: str

    def __post_init__(self):
        _ids(self.run, self.lot, self.visit, self.tool, self.step, self.recipe)
        _ids(self.wafer, self.site)


@dataclass(frozen=True)
class LedgerEntry:
    key: PointKey
    unit: str
    received: int | None


@dataclass(frozen=True)
class Point:
    """One synthetic in-process reading with its own provenance."""

    key: PointKey
    unit: str
    measured: int
    received: int | None
    calibration_valid: bool | None
    point_valid: bool | None


def check_point(
    visit: Visit,
    samples: list[Point],
    *,
    wafer: str,
    site: str,
    unit: str,
    ledger: list[LedgerEntry],
    as_of: int,
) -> str:
    """Check a single expected point against an as-of ledger and observation.

    Supply one expected point's ledger candidates and samples, including
    duplicates, and status flags known at cutoff. Each side needs exactly
    one visible record. Undated candidates block the join. A link still
    requires separate measurement and quality review.
    """
    _ids(wafer, site, unit)
    _ticks(as_of)
    if visit.received is None or visit.received > as_of:
        return "hold_visit"
    expected = PointKey(
        visit.run, visit.lot, visit.visit, visit.tool, visit.step, visit.recipe, wafer, site
    )
    matched = False
    for entry in ledger:
        if type(entry) is not LedgerEntry or entry.received is None:
            return "hold_ledger"
        _ticks(entry.received)
        if entry.received > as_of:
            continue
        if matched or entry.key != expected or entry.unit != unit:
            return "hold_ledger"
        matched = True
    if not matched:
        return "hold_ledger"
    visible = []
    for point in samples:
        if type(point) is not Point:
            raise ValueError("expected a point record")
        if point.received is None:
            return "hold_undated"
        _ticks(point.received)
        if point.received <= as_of:
            visible.append(point)
    if not visible:
        return "hold_missing"
    if len(visible) != 1:
        return "hold_ambiguous"
    p = visible[0]
    if p.key != expected:
        return "hold_identity"
    if p.unit != unit:
        return "hold_unit"
    _ticks(p.measured)
    if not visit.start <= p.measured <= visit.finish or p.measured > p.received:
        return "hold_time"
    if p.calibration_valid is not True or p.point_valid is not True:
        return "hold_status"
    return "linked_for_review"

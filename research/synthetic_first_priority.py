"""Small synthetic audit for a frozen inspection order. No model or external I/O.

The original pools and nominations are trusted inputs for one evaluation run.
The quota manifest must be retained independently of the observed run.
Round numbers define chronology. Item names are scoped to a lot. A nomination
is a single pre-resolved candidate, independent of every inspection outcome.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Allocation:
    round_no: int
    lot: str
    seats: int


@dataclass(frozen=True)
class SlotPlan:
    round_no: int
    lot: str
    pool: tuple[str, ...]
    seats: int
    nominee: str
    observed: tuple[str, ...]


@dataclass(frozen=True)
class Counts:
    """Order consistency only. No timestamps or provenance attestations are inputs."""

    inspected: int
    hits: int
    first_by_lot: int
    first_by_round_lot: int
    lots_found: int
    nomination_provenance_verified: bool = field(default=False, init=False)


def _name(value):
    return type(value) is str and bool(value) and value.strip() == value


def _validate_cell(cell):
    if type(cell) is not SlotPlan or not _name(cell.lot):
        raise ValueError("invalid plan or lot")
    if type(cell.round_no) is not int or cell.round_no < 0:
        raise ValueError("expected a nonnegative round number")
    if type(cell.pool) is not tuple or not all(map(_name, cell.pool)):
        raise ValueError("expected immutable item names")
    if len(set(cell.pool)) != len(cell.pool):
        raise ValueError("duplicate candidate")
    if type(cell.seats) is not int or not 1 <= cell.seats <= len(cell.pool):
        raise ValueError("invalid allocation")
    if not _name(cell.nominee) or cell.nominee not in cell.pool:
        raise ValueError("unknown nominee")
    if type(cell.observed) is not tuple or not all(map(_name, cell.observed)):
        raise ValueError("invalid inspection sequence")


def _quotas(frozen, budget):
    if type(frozen) is not tuple or not frozen:
        raise ValueError("missing independent quota manifest")
    expected = {}
    for row in frozen:
        if type(row) is not Allocation or not _name(row.lot):
            raise ValueError("invalid allocation identity")
        if type(row.round_no) is not int or row.round_no < 0:
            raise ValueError("invalid allocation round")
        if type(row.seats) is not int or row.seats < 1:
            raise ValueError("invalid allocation size")
        key = (row.round_no, row.lot)
        if key in expected:
            raise ValueError("duplicate allocation")
        expected[key] = row.seats
    if sum(expected.values()) != budget:
        raise ValueError("budget mismatch")
    return expected


def validate_order(
    ledger: tuple[SlotPlan, ...], budget: int, *, frozen: tuple[Allocation, ...]
) -> tuple[SlotPlan, ...]:
    """Check a proposed order against the original leading seats in each pool.

    Only the earliest round of each lot may promote its already selected
    nominee. Earlier rounds may appear later in the input. Return a validated
    chronological snapshot. Check the original per-round allocations even
    if reported counts and observed lengths were changed together.
    A caller must independently establish the pools and nominations as of
    the decision. This check cannot date or authenticate those inputs.
    """
    if type(ledger) is not tuple or not ledger:
        raise ValueError("expected an immutable, nonempty ledger")
    if type(budget) is not int or budget < 1:
        raise ValueError("expected a positive total")
    approved = _quotas(frozen, budget)
    recorded = set()
    for cell in ledger:
        _validate_cell(cell)
        identity = (cell.round_no, cell.lot)
        if identity in recorded:
            raise ValueError("duplicate run cell")
        recorded.add(identity)
        if identity not in approved:
            raise ValueError("unexpected run cell")
        if approved[identity] != cell.seats:
            raise ValueError("reallocated cell")
    if recorded != set(approved):
        raise ValueError("missing allocated cell")

    ordered = tuple(sorted(ledger, key=lambda c: (c.round_no, c.lot)))
    seen = {}
    for cell in ordered:
        prior = seen.setdefault(cell.lot, set())
        if prior.intersection(cell.pool):
            raise ValueError("repeated item across rounds")
        expected = list(cell.pool[:cell.seats])
        if not prior and cell.nominee in expected:
            expected.remove(cell.nominee)
            expected.insert(0, cell.nominee)
        if cell.observed != tuple(expected):
            raise ValueError("wrong head, tail, membership or quota")
        prior.update(cell.pool)
    return ordered


def count_hits(
    ledger: tuple[SlotPlan, ...], budget: int, outcomes: dict, *, frozen: tuple[Allocation, ...]
) -> Counts:
    """Score one run after order validation. Keys are (lot, inspected item).

    Supply exactly one integer flag per inspected key. Source-level duplicate
    rows must be rejected before constructing a dictionary.
    """
    ordered = validate_order(ledger, budget, frozen=frozen)
    if type(outcomes) is not dict:
        raise ValueError("expected an outcome dictionary")
    flags = outcomes.copy()
    for key, value in flags.items():
        if type(key) is not tuple or len(key) != 2 or not all(map(_name, key)):
            raise ValueError("expected lot and item")
        if type(value) is not int or value not in (0, 1):
            raise ValueError("expected a binary integer")
    selected = {(c.lot, item) for c in ordered for item in c.observed}
    if selected != set(flags) or len(selected) != budget:
        raise ValueError("incomplete or unexpected inspection keys")

    first = {}
    round_hits = 0
    for cell in ordered:
        flag = flags[cell.lot, cell.observed[0]]
        first.setdefault(cell.lot, flag)
        round_hits += flag
    found = {lot for (lot, _), flag in flags.items() if flag}
    return Counts(len(selected), sum(flags.values()), sum(first.values()), round_hits, len(found))

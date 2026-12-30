"""Synthetic checks for a last-slot change after the first inspection.

The caller freezes an ordered, eligible pool, quota, and alternate before
any feedback. The checks cannot establish provenance or clock accuracy.
Each call concerns one decision. Use a unique round key for each replay.
"""

from typing import NamedTuple


class Plan(NamedTuple):
    round_id: str
    lot: str
    priority: tuple[str, ...]
    seats: int
    alternate: str | None
    opened: int
    cutoff: int


class Receipt(NamedTuple):
    round_id: str
    lot: str
    item: str
    completed: int
    received: int
    flagged: bool


class Observation(NamedTuple):
    round_id: str
    lot: str
    inbox: tuple[Receipt, ...]
    chosen: tuple[str, ...]


def _key(x):
    return type(x) is str and bool(x) and x == x.strip()


def _ticks(x):
    return type(x) is int and x >= 0


def _check(plan):
    if type(plan) is not Plan or not _key(plan.round_id) or not _key(plan.lot):
        raise ValueError("invalid decision key")
    pool = plan.priority
    if type(pool) is not tuple or not all(map(_key, pool)) or len(set(pool)) != len(pool):
        raise ValueError("expected a frozen tuple of unique eligible IDs")
    if type(plan.seats) is not int or not 1 <= plan.seats <= len(pool):
        raise ValueError("infeasible inspection count")
    # None represents no change, including when the preferred item is already last.
    if plan.alternate is not None:
        if plan.seats == 1 or not _key(plan.alternate) or plan.alternate not in pool[plan.seats:]:
            raise ValueError("alternate must be outside the original selection")
    if not _ticks(plan.opened) or not _ticks(plan.cutoff) or plan.opened >= plan.cutoff:
        raise ValueError("invalid decision interval")


def effective_flag(plan, receipts):
    """Accept exactly one matching first-item receipt strictly before cutoff.

    Use one first-item inbox for the decision. Missing, late, unrelated or
    ambiguous evidence leaves the plan unchanged. Times use one logical clock.
    """
    _check(plan)
    if type(receipts) is not tuple or len(receipts) != 1:
        return False
    r = receipts[0]
    return (type(r) is Receipt and _key(r.round_id) and _key(r.lot) and _key(r.item)
            and (r.round_id, r.lot, r.item) == (plan.round_id, plan.lot, plan.priority[0])
            and _ticks(r.completed) and _ticks(r.received)
            and plan.opened <= r.completed <= r.received < plan.cutoff
            and r.flagged is True)


def decide(plan, receipts):
    """The first inspection consumes a seat. A sole seat is always protected."""
    allowed = effective_flag(plan, receipts)
    base = plan.priority[:plan.seats]
    if plan.alternate is not None and allowed:
        return base[:-1] + (plan.alternate,)
    return base


def verify_round(plans, observations, total):
    """Verify one frozen round, including lots with no feedback.

    Supply one immutable tuple of observations from a consistent snapshot.
    The same total can hide transfers between lots. Match each prefix and
    final seat to its own plan and enforce unique item IDs within the round.
    Missing feedback is an empty tuple. The audit accepts a single late
    receipt for replay only when no substitution occurred. Duplicates,
    impossible ordering and unrelated records are invalid evidence.
    """
    if type(plans) is not tuple or not plans or type(total) is not int or total <= 0:
        raise ValueError("bad round")
    lots, items = set(), set()
    for plan in plans:
        _check(plan)
        if plan.round_id != plans[0].round_id or plan.lot in lots or items.intersection(plan.priority):
            raise ValueError("mixed rounds, repeated lot or repeated item")
        lots.add(plan.lot)
        items.update(plan.priority)
    if sum(p.seats for p in plans) != total:
        raise ValueError("wrong inspection budget")
    if type(observations) is not tuple or len(observations) != len(plans):
        raise ValueError("expected one immutable observation per lot")
    expected = {p.lot: p for p in plans}
    spent = set()
    for row in observations:
        if (type(row) is not Observation or not _key(row.lot) or not _key(row.round_id)
                or row.round_id != plans[0].round_id or row.lot not in expected):
            raise ValueError("wrong round, unknown lot or duplicate observation")
        plan = expected.pop(row.lot)
        inbox = row.inbox
        if type(inbox) is not tuple or len(inbox) > 1:
            raise ValueError("expected an empty tuple or a single receipt")
        for r in inbox:
            if (type(r) is not Receipt or not all(map(_key, r[:3]))
                    or not _ticks(r.completed) or not _ticks(r.received)
                    or type(r.flagged) is not bool):
                raise ValueError("malformed receipt")
            if (r.round_id, r.lot, r.item) != (plan.round_id, plan.lot, plan.priority[0]):
                raise ValueError("receipt from a different decision")
            if not plan.opened <= r.completed <= r.received:
                raise ValueError("invalid receipt chronology")
        chosen = row.chosen
        if type(chosen) is not tuple or not all(map(_key, chosen)):
            raise ValueError("bad selection")
        if len(chosen) != plan.seats or len(set(chosen)) != len(chosen) or spent.intersection(chosen):
            raise ValueError("incorrect count or reused item")
        spent.update(chosen)
        if chosen != decide(plan, inbox):
            raise ValueError("incorrect last seat or protected prefix")

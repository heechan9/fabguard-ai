"""Check paired model selections on synthetic, fixed inspection plans.

The caller computes a shared input fingerprint over the ordered training
records, training labels, evaluation records, feature columns and split.
A fingerprint is a caller assertion. This module cannot verify its origin.
"""

from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Run:
    fingerprint: str
    tiers: dict[str, int]
    picks: tuple[str, ...]


@dataclass(frozen=True)
class Comparison:
    baseline_hits: int
    candidate_hits: int
    gained: int
    lost: int
    baseline_lots: int
    candidate_lots: int
    added_lots: int
    lost_lots: int
    missed_both: int
    missed_lots_both: int


def _snapshot(mapping):
    if type(mapping) is not dict:
        raise ValueError("expected a plain dictionary")
    return mapping.copy()


def _snapshot_run(run):
    if type(run) is not Run:
        raise ValueError("expected a Run")
    return Run(run.fingerprint, _snapshot(run.tiers), run.picks)


def _identifier(value):
    return type(value) is str and bool(value) and value == value.strip()


def _pool(value):
    return type(value) is tuple and len(value) == 2 and all(map(_identifier, value))


def _aligned(mapping, ids):
    return (type(mapping) is dict and all(map(_identifier, mapping))
            and set(mapping) == ids)


def _plan(membership, ties, quotas, budget):
    if type(membership) is not dict or not membership or not all(map(_identifier, membership)):
        raise ValueError("provide a nonempty ledger keyed by case ID")
    ids = set(membership)
    if (not _aligned(ties, ids) or not all(map(_identifier, ties.values()))
            or len(set(ties.values())) != len(ids)):
        raise ValueError("provide a unique tie key for every case")
    if not all(map(_pool, membership.values())):
        raise ValueError("use (round, lot) pairs")
    pools = defaultdict(list)
    for case, pool in membership.items():
        pools[pool].append(case)
    if (type(quotas) is not dict or not all(map(_pool, quotas))
            or set(quotas) != set(pools)):
        raise ValueError("every pool needs an explicit quota")
    for pool, k in quotas.items():
        if type(k) is not int or not 1 <= k <= len(pools[pool]):
            raise ValueError("quota outside pool capacity")
    if type(budget) is not int or sum(quotas.values()) != budget:
        raise ValueError("plan does not spend the specified budget")
    return pools


def _verified(run, fingerprint, pools, ties, quotas, budget):
    if (not isinstance(run, Run) or not _identifier(run.fingerprint)
            or run.fingerprint != fingerprint):
        raise ValueError("input fingerprint mismatch")
    if (not _aligned(run.tiers, set(ties))
            or any(type(v) is not int for v in run.tiers.values())):
        raise ValueError("expected integer score tiers for every case")
    if (type(run.picks) is not tuple or len(run.picks) != budget
            or not all(map(_identifier, run.picks))):
        raise ValueError("invalid selection list")
    expected = set()
    for pool, ids in pools.items():
        ordered = sorted(ids, key=lambda i: (-run.tiers[i], ties[i]))
        expected.update(ordered[:quotas[pool]])
    if set(run.picks) != expected:
        raise ValueError("selections disagree with quotas, scores or tie order")
    return expected


def compare(*, membership, ties, quotas, budget, fingerprint, baseline, candidate, labels):
    """Validate both selections, then count positive cases and distinct hit lots.

    Higher integer tiers rank first. Increasing unique string keys resolve
    ties. The same lot can be present in several rounds. A ledger contains
    each case once. Pick order within the submitted set is immaterial.
    Misses count positives absent from both selections. A positive lot
    counts as missed by both only if neither selection hit it.

    All accepted dictionary keys and values are immutable. Each map is
    copied before validation. Callers must synchronize writers while
    supplying a consistent set of inputs. Separate copies cannot provide
    one atomic snapshot across multiple dictionaries.
    """
    membership, ties = _snapshot(membership), _snapshot(ties)
    quotas, labels = _snapshot(quotas), _snapshot(labels)
    baseline, candidate = _snapshot_run(baseline), _snapshot_run(candidate)
    if not _identifier(fingerprint):
        raise ValueError("missing reference fingerprint")
    pools = _plan(membership, ties, quotas, budget)
    old, new = (_verified(r, fingerprint, pools, ties, quotas, budget)
                for r in (baseline, candidate))
    if (not _aligned(labels, set(membership))
            or any(type(v) is not int or v not in (0, 1) for v in labels.values())):
        raise ValueError("supply a complete binary answer key")
    positives = {i for i, v in labels.items() if v}
    a, b = old & positives, new & positives
    left = {membership[i][1] for i in a}
    right = {membership[i][1] for i in b}
    positive_lots = {membership[i][1] for i in positives}
    return Comparison(
        baseline_hits=len(a), candidate_hits=len(b),
        gained=len(b - a), lost=len(a - b),
        baseline_lots=len(left), candidate_lots=len(right),
        added_lots=len(right - left), lost_lots=len(left - right),
        missed_both=len(positives - (a | b)),
        missed_lots_both=len(positive_lots - (left | right)),
    )

"""Review-only arithmetic for one synthetic first-round roster.

Inputs are invented integer contributions and an already fixed ordered pool.
A caller supplies the same pool and quota across arms. This checker cannot
establish when scores became available or who generated the roster.
"""
from fractions import Fraction


def _ids(items):
    if (type(items) is not tuple or not items
            or any(type(i) is not str or not i or i.strip() != i for i in items)
            or len(set(items)) != len(items)):
        raise ValueError("expected unique, nonempty identifiers in a tuple")


def priority(pool, quota, contributions, weights):
    """Score the full pool and move an eligible winner to the front.

    Exact nonnegative integer weights can encode ratios. Identifier order
    breaks ties. A winner outside the fixed quota leaves the order unchanged.
    """
    _ids(pool)
    if type(quota) is not int or not 1 <= quota <= len(pool):
        raise ValueError("invalid quota")
    if (type(weights) is not tuple or not weights
            or any(type(w) is not int or w < 0 for w in weights) or not any(weights)):
        raise ValueError("invalid weights")
    if type(contributions) is not dict or set(contributions) != set(pool):
        raise ValueError("missing or extra score row")
    scores = {}
    for item in pool:
        terms = contributions[item]
        if (type(terms) is not tuple or len(terms) != len(weights)
                or any(type(v) is not int for v in terms)):
            raise ValueError("invalid score row")
        scores[item] = sum(v*w for v, w in zip(terms, weights, strict=True))
    winner = min(pool, key=lambda item: (-scores[item], item))
    original = pool[:quota]
    if winner not in original:
        return original
    return (winner,) + tuple(i for i in original if i != winner)


def audit(pool, quota, contributions, weights, proposed):
    """Reject a transfer, a quota change or an order not implied by the inputs."""
    expected = priority(pool, quota, contributions, weights)
    _ids(proposed)
    if proposed != expected:
        raise ValueError("unexpected selection or order")
    return expected


def first_hits(pool, quota, contributions, weights, proposed, outcomes):
    """Return observed and exact conditional-random first hits, including stays.

    Evaluate only after order validation. On a move, every non-first member
    of the original selection is equally likely under the matched control.
    """
    checked = audit(pool, quota, contributions, weights, proposed)
    selected = pool[:quota]
    if (type(outcomes) is not dict or set(outcomes) != set(selected)
            or any(type(y) is not int or y not in (0, 1) for y in outcomes.values())):
        raise ValueError("need binary outcomes for the selected set only")
    expected = Fraction(outcomes[selected[0]])
    if checked != selected:
        expected = Fraction(sum(outcomes[i] for i in selected[1:]), quota - 1)
    return outcomes[checked[0]], expected

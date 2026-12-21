"""Invented inspection counts. Run directly for the example or with unittest."""
from fractions import Fraction
from typing import NamedTuple


class Counts(NamedTuple):
    hits: int
    inspected: int

    def precision(self):
        h, n = self
        if type(h) is not int or type(n) is not int or not 0 <= h <= n:
            raise ValueError("expected integer counts with 0 <= hits <= inspected")
        return Fraction(h, n) if n else None


def compare(groups):
    """Each group is a pair of Counts, baseline first. Compare exact rates."""
    if not groups:
        raise ValueError("missing groups")
    rates = {name: (before.precision(), after.precision())
             for name, (before, after) in groups.items()}
    totals = [Counts(sum(c.hits for c in side), sum(c.inspected for c in side))
              for side in zip(*groups.values())]
    if totals[0].inspected != totals[1].inspected or not totals[0].inspected:
        raise ValueError("equal positive inspection totals required")
    overall = totals[1].precision() - totals[0].precision()
    changes = {name: None if a is None or b is None else b - a
               for name, (a, b) in rates.items()}
    opposite = [k for k, d in changes.items() if d is not None and d * overall < 0]
    return {
        "totals": totals,
        "overall_change": overall,
        "changes": changes,
        "zero_inspections": [k for k, d in changes.items() if d is None],
        "ties": [k for k, d in changes.items() if d == 0],
        "opposite": opposite,
        "strict_reversal": len(opposite) == len(groups) >= 2,
    }


EXAMPLES = {
    "reversal": {"A": (Counts(4, 5), Counts(11, 15)), "B": (Counts(4, 15), Counts(1, 5))},
    "tie": {"A": (Counts(4, 5), Counts(12, 15)), "B": (Counts(4, 15), Counts(1, 5))},
    "zero": {"A": (Counts(4, 5), Counts(14, 20)), "B": (Counts(4, 15), Counts(0, 0))},
}


if __name__ == "__main__":
    for case, groups in EXAMPLES.items():
        result = compare(groups)
        first, second = result["totals"]
        print(case, f"{first.hits}/{first.inspected} -> {second.hits}/{second.inspected}")
        for label, diff in result["changes"].items():
            print(" ", label, "undefined" if diff is None else f"{float(diff) * 100:+.1f} pp")
        for key in ("strict_reversal", "opposite", "ties", "zero_inspections"):
            print(" ", key, result[key])

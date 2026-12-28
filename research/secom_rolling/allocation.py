"""Exploratory: shift at most 2 inspections across two consecutive closed windows."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .experiment import available, fit_forest, publish, require, snapshot
from .replay import trainable


def reallocate(s, ids):
    require(s.shape == ids.shape == (200,), "pair shape")
    require(len(s) == len(ids) == len(set(ids)) == 200 and np.isfinite(s).all(), "pair")
    order = np.lexsort((ids, -s))
    first = order[order < 100]
    second = order[order >= 100]
    base = set(first[:10]) | set(second[:10])
    fixed = set(first[:8]) | set(second[:8])
    new = fixed | set([j for j in order if j not in fixed][:4])
    require(len(base) == len(new) == 20 and len(base - new) <= 2, "budget")
    return base, new


def pair(args):
    source, i, lag = args
    d = snapshot(source)
    b = d.iloc[i : i + 200]
    require(
        d.timestamp[i - 1] < d.timestamp[i]
        and d.timestamp[i + 99] < d.timestamp[i + 100],
        "order",
    )
    use = available(d.timestamp, b.timestamp.min(), lag)
    require(not use.iloc[i:].any(), "time")
    if not trainable(d.label[use]):
        return []
    x = d.filter(regex="^feature_")
    y = b.label.to_numpy()
    ids = b.sample_id.to_numpy()
    delay = (b.timestamp.iloc[-1] - b.timestamp.iloc[99]).total_seconds() / 3600
    rows = []
    for k in range(3):
        m = fit_forest(x[use], d.label[use], k)
        scores = m.predict_proba(x.iloc[i : i + 200])[:, 1]
        base, new = reallocate(scores, ids)

        def h(a):
            return int(y[list(a)].sum())

        rows.append(
            (
                "early" if i < 775 else "later",
                i,
                lag,
                k,
                len(d.label[use]),
                int(y.sum()),
                h(base),
                h(new),
                len(base - new),
                h(new - base),
                h(base - new),
                sum(int(z < 100) for z in new),
                delay,
            )
        )
    return rows


if __name__ == "__main__":
    source, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(2) as ex:
        rows = [
            r
            for p in ex.map(
                pair, [(source, i, l) for i in (275, 475, 775, 975) for l in (0, 7, 30)]
            )
            for r in p
        ]
    a = pd.DataFrame(
        rows,
        columns=[
            "phase",
            "start",
            "lag",
            "seed",
            "train",
            "fail",
            "base",
            "new",
            "swaps",
            "gain",
            "loss",
            "first_budget",
            "wait_hours",
        ],
    )
    publish(a, out / "allocation.csv", float_format="%.6f")
    print(
        a.groupby(["phase", "lag", "seed"])[
            ["fail", "base", "new", "swaps", "gain", "loss"]
        ]
        .sum()
        .groupby(level=[0, 1])
        .mean()
    )
    print(a.groupby("start").wait_hours.first())

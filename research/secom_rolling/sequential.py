"""Post-review experiment, no lookahead. Fit once per pair or refresh at second batch."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from fabguard.config import ExperimentConfig
from fabguard.modeling import build_pipeline, candidates

from .allocation import reallocate
from .experiment import available, require, snapshot
from .replay import choose, trainable


def cutoff(s, ids):
    require(s.shape == ids.shape == (100,) and len(set(ids)) == 100, "batch")
    order = np.lexsort((ids, -s))
    require(len(order) == 100 and np.isfinite(s).all(), "scores")
    return 8 + int((s[order[8:12]] >= 0.90 * s[order[7]]).sum())


def sequential(first, ids):
    n = cutoff(first, ids)
    return set(np.lexsort((ids, -first))[:n])


def fit_predict(d, x, i, lag, k):
    require(d.timestamp[i - 1] < d.timestamp[i], "boundary")
    use = available(d.timestamp, d.timestamp[i], lag)
    require(not use.iloc[i:].any(), "training time")
    require(trainable(d.label[use]), "cold start")
    cfg = ExperimentConfig()
    c = next(c for c in candidates(cfg) if c.name == "random_forest_depth_none_leaf_8")
    m = build_pipeline(c, cfg)
    m.set_params(
        model__n_jobs=1,
        model__random_state=cfg.random_seed + k,
        model__n_estimators=360,
    )
    m.fit(x[use], d.label[use])
    return m, int(use.sum())


def run_pair(args):
    source, i, lag, k = args
    d = snapshot(source)
    x = d.filter(regex="^feature_")
    ids = d.sample_id.iloc[i : i + 200].to_numpy()
    m, n = fit_predict(d, x, i, lag, k)
    s = m.predict_proba(x.iloc[i : i + 100])[:, 1]
    f = sequential(s, ids[:100])
    a = set(choose(s, ids[:100]))
    refreshed, n2 = fit_predict(d, x, i + 100, lag, k)
    fixed = m.predict_proba(x.iloc[i + 100 : i + 200])[:, 1]
    late = refreshed.predict_proba(x.iloc[i + 100 : i + 200])[:, 1]
    base, delayed = reallocate(np.r_[s, fixed], ids)

    def order(v):
        return np.lexsort((ids[100:], -v)) + 100

    require((a | set(order(fixed)[:10])) == base, "base")
    orig = a | set(order(late)[:10])
    now = f | set(order(fixed)[: 20 - len(f)])
    nowrefresh = f | set(order(late)[: 20 - len(f)])
    require(len(now) == len(nowrefresh) == 20 and len(now - base) <= 2, "budget")
    y = d.label.iloc[i : i + 200].to_numpy()

    def h(t):
        return int(y[list(t)].sum())

    return (
        "early" if i < 775 else "later",
        i,
        lag,
        k,
        n,
        n2,
        len(f),
        h(a),
        h(base - a),
        h(orig - a),
        h(base),
        h(orig),
        h(delayed),
        h(now),
        h(nowrefresh),
        h(now - base),
        h(base - now),
    )


if __name__ == "__main__":
    source, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    jobs = [
        (source, i, lag, k)
        for i in (275, 475, 775, 975)
        for lag in (0, 7, 30)
        if lag < 30 or i >= 775
        for k in range(3)
    ]
    with ProcessPoolExecutor(3) as ex:
        rows = list(ex.map(run_pair, jobs))
    r = pd.DataFrame(
        rows,
        columns=[
            "phase",
            "start",
            "lag",
            "seed",
            "train",
            "refreshed_train",
            "first_n",
            "first_hits",
            "second_frozen",
            "second_refreshed",
            "frozen",
            "refresh",
            "delayed",
            "now",
            "now_refresh",
            "gain",
            "loss",
        ],
    )
    r.to_csv(out / "sequential.csv", index=False)
    print(
        r.groupby(["phase", "lag", "seed"])[
            ["frozen", "refresh", "delayed", "now", "now_refresh", "gain", "loss"]
        ]
        .sum()
        .groupby(level=[0, 1])
        .mean()
        .to_string()
    )
    print(r.query('phase=="later" and lag==7').to_string(index=False))

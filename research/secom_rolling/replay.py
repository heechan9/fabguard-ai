import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from fabguard.config import ExperimentConfig
from fabguard.modeling import build_pipeline, candidates

from .experiment import available, perturb, require, snapshot


def choose(s, ids, u=None):
    """Keep nine seats, optionally choosing the last by dispersion among ranks 10–20."""
    require(s.shape == ids.shape == (100,), "rank shape")
    require(
        len(s) == len(ids) == 100 and len(set(ids)) == 100 and np.isfinite(s).all(),
        "rank",
    )
    idx = np.lexsort((ids, -s))
    if u is None:
        return idx[:10]
    require(
        u.shape == (100,) and len(u) == 100 and np.isfinite(u).all() and (u >= 0).all(),
        "uncertainty",
    )
    part = idx[9:20]
    return np.r_[idx[:9], part[np.argmax(u[part])]]


def delta(y, base, sel):
    require(len(sel) == len(base) == len(set(sel)) == len(set(base)) == 10, "budget")
    require(all(0 <= j < len(y) for j in [*sel, *base]), "index")
    lost = set(base) - set(sel)
    gain = set(sel) - set(base)

    def count(a):
        return int(y[list(a)].sum())

    return count(sel), count(gain), count(lost), len(lost)


def trainable(y):
    return len(y) >= 100 and len(np.unique(y)) == 2


def transform(m, test):
    """Pair normal pipeline inputs with an indicator ablation, one closed window at a time."""
    require(len(test) > 0 and len(test) % 100 == 0, "incomplete batch")
    q = m.named_steps["quality"]
    z = q.transform(test)
    im = m.named_steps["imputer"]
    flags = im.indicator_.features_
    a = im.transform(z)
    b = a.copy()
    cols = z.columns[flags]
    drop = z[cols].isna().to_numpy().reshape(len(z) // 100, 100, len(cols)).all(axis=1)
    tail = b[:, len(z.columns) :]
    tail[np.repeat(drop, 100, axis=0)] = 0
    return np.vstack([a, b]).astype("float32"), drop.sum(axis=1)


def task(job):
    source, i, lag = job
    d = snapshot(source)
    part = d.iloc[i : i + 100]
    start = part.timestamp.min()
    use = available(d.timestamp, start, lag)
    require(not use.iloc[i:].any() and d.timestamp.iloc[i - 1] < start, "boundary")
    yt = d.label[use]
    y = part.label.to_numpy()
    ids = part.sample_id.to_numpy()
    phase = "early" if i < 775 else "later"
    info = (phase, i, lag, len(yt), int(yt.sum()), int(y.sum()), int(trainable(yt)))
    if not trainable(yt):
        return info, [], []
    cfg = ExperimentConfig()
    x = d.filter(regex="^feature_")
    candidate = next(
        c for c in candidates(cfg) if c.name == "random_forest_depth_none_leaf_8"
    )
    cases = list(perturb(x.iloc[i : i + 100], i))
    test = pd.concat([z for _, _, z in cases], ignore_index=True)
    rows = []
    models = []
    pieces = []

    def record(label, k, s):
        sel = choose(s, ids)
        models.append(
            (phase, i, lag, label, k, int(y[sel].sum()), average_precision_score(y, s))
        )

    for k in range(3):
        m = build_pipeline(candidate, cfg)
        m.set_params(
            model__n_jobs=1,
            model__random_state=cfg.random_seed + k,
            model__n_estimators=360,
        )
        m.fit(x[use], yt)
        both, nflags = transform(m, test)
        trees = m.named_steps["model"].estimators_
        probs = np.stack(
            [t.predict_proba(both, check_input=False)[:, 1] for t in trees]
        )
        scores = probs.mean(0).reshape(2, -1, 100)
        sd = probs.std(0).reshape(2, -1, 100)
        require(
            np.allclose(
                scores[0, 0], m.predict_proba(test.iloc[:100])[:, 1], rtol=0, atol=1e-12
            ),
            "pipeline",
        )
        chunks = probs[:, :100].reshape(3, 120, 100).mean(1)
        pieces.append(chunks)
        record("RF120", k, chunks[0])
        record("RF360", k, scores[0, 0])
        original = choose(scores[0, 0], ids)
        ref = {
            "rank": original,
            "uncertain": choose(scores[0, 0], ids, sd[0, 0]),
            "noFlag": choose(scores[1, 0], ids),
        }
        for j, (mode, num, _) in enumerate(cases):
            s = scores[0, j]
            base = choose(s, ids)
            order = np.lexsort((ids, -s))
            rand_exp = y[order[:9]].sum() + y[order[9:20]].mean()
            fixed = choose(scores[1, j], ids)
            for policy, sel in [
                ("rank", base),
                ("uncertain", choose(s, ids, sd[0, j])),
                ("noFlag", fixed),
            ]:
                h, g, l, sw = delta(y, base, sel)
                rows.append(
                    (
                        phase,
                        i,
                        lag,
                        k,
                        mode,
                        num,
                        policy,
                        int(nflags[j]),
                        h,
                        g,
                        l,
                        sw,
                        len(set(ref[policy]) - set(sel)),
                        rand_exp,
                    )
                )
    # Three alternative partitions of the same trees. Replicates share observations.
    for j, s in enumerate(np.mean(pieces, axis=0)):
        record("RFmix", j, s)
    return info, models, rows


def save(source, out):
    out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(int(os.getenv("WORKERS", "3"))) as pool:
        items = list(
            pool.map(
                task,
                [(source, i, lag) for i in range(275, 1175, 100) for lag in (0, 7, 30)],
            )
        )
    info = pd.DataFrame(
        [a for a, _, _ in items],
        columns=["phase", "start", "lag", "train", "train_fail", "fail", "eligible"],
    )
    models = pd.DataFrame(
        [r for _, b, _ in items for r in b],
        columns=["phase", "start", "lag", "model", "replicate", "hits", "ap"],
    )
    rows = pd.DataFrame(
        [r for _, _, c in items for r in c],
        columns=[
            "phase",
            "start",
            "lag",
            "seed",
            "mode",
            "run",
            "policy",
            "flags",
            "hits",
            "gained",
            "lost",
            "swaps",
            "moved",
            "random_expected",
        ],
    )
    keys = ["phase", "lag"]
    agg = (
        models.groupby(keys + ["model", "replicate"])
        .agg(hits=("hits", "sum"), ap=("ap", "mean"))
        .groupby(level=[0, 1, 2])
        .mean()
    )
    cols = ["hits", "gained", "lost", "swaps", "moved", "random_expected", "flags"]
    outcomes = (
        rows.groupby(keys + ["mode", "policy", "run", "seed"])[cols]
        .sum()
        .groupby(level=[0, 1, 2, 3])
        .mean()
    )
    for name, t in [
        ("cohorts", info),
        ("models", models),
        ("details", rows),
        ("prediction", agg.reset_index()),
        ("selection", outcomes.reset_index()),
    ]:
        t.to_csv(out / (name + ".csv"), index=False, float_format="%.9f")
    print(info.to_string(index=False))
    print(agg.round(4))
    print(outcomes.round(3).to_string())


if __name__ == "__main__":
    save(Path(sys.argv[1]), Path(sys.argv[2]))

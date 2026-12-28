"""Secondary label-free comparator. Score a closed batch against past features only."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .experiment import perturb, require, snapshot
from .replay import choose, delta


def score(train, test):
    ref = train.loc[:, train.isna().mean() <= 0.5]
    q1, mid, q3 = np.nanpercentile(ref.to_numpy(), [25, 50, 75], axis=0)
    ok = q3 > q1
    require(ok.sum() >= 20, "too few columns")
    a = test[ref.columns[ok]].to_numpy()
    z = np.abs(a - mid[ok]) / (q3[ok] - q1[ok])
    require(np.isfinite(z).sum(axis=1).min() >= 20, "not enough signals")
    return np.nanpercentile(z, 95, axis=1), int(ok.sum())


def save(source, out):
    d = snapshot(source)
    x = d.filter(regex="^feature_")
    rows = []
    for i in range(275, 1175, 100):
        b = d.iloc[i : i + 100]
        require(d.timestamp[i - 1] < b.timestamp.min(), "time")
        ids = b.sample_id.to_numpy()
        y = b.label.to_numpy()
        cases = list(perturb(x.iloc[i : i + 100], i))
        s, n = score(x.iloc[:i], pd.concat([z for _, _, z in cases], ignore_index=True))
        base = choose(s[:100], ids)
        for j, (mode, run, _) in enumerate(cases):
            sel = choose(s[100 * j : 100 * j + 100], ids)
            h, g, l, m = delta(y, base, sel)
            rows.append(
                (
                    "early" if i < 775 else "later",
                    i,
                    mode,
                    run,
                    n,
                    int(y.sum()),
                    h,
                    g,
                    l,
                    m,
                )
            )
    r = pd.DataFrame(
        rows,
        columns=[
            "phase",
            "start",
            "mode",
            "run",
            "features",
            "fail",
            "hits",
            "gain",
            "loss",
            "moved",
        ],
    )
    out.mkdir(exist_ok=True, parents=True)
    r.to_csv(out / "fallback.csv", index=False)
    print(r.query('mode=="clean"').to_string(index=False))
    print(
        r.groupby(["phase", "mode", "run"])[["hits", "gain", "loss", "moved"]]
        .sum()
        .groupby(level=[0, 1])
        .mean()
    )


if __name__ == "__main__":
    save(Path(sys.argv[1]), Path(sys.argv[2]))

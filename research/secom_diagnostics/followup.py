"""Post-primary diagnostics. No additional split of the exposed holdout."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import chain

import study as s

# isort: split
import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

MATCHED = {"ungated_experts": "km_random_", "mask": "mask_random_"}
METHODS = {
    "pooled",
    *MATCHED,
    *(f"rf_{seed}" for seed in s.SEEDS),
    *(f"{prefix}{i:02}" for prefix in MATCHED.values() for i in range(s.REPS)),
}


def check_roster(d, matched):
    expected = {(k, lag, name) for k, lag in s.CELLS for name in METHODS}
    s.need(
        len(d) == len(expected) and set(zip(d.start, d.lag, d.method)) == expected,
        "comparison roster",
    )
    pairs = {(lag, name) for lag in s.LAGS for name in MATCHED}
    s.need(
        len(matched) == len(pairs) and set(zip(matched.lag, matched.method)) == pairs,
        "matched roster",
    )


def availability_groups(x, y, seed):
    miss = x.isna().mean(axis=1).to_numpy()
    keep = np.ones(len(y), bool)
    keep[np.flatnonzero(~y)[4::5]] = False
    cut = np.median(miss[keep])
    lab = (miss[y] > cut).astype(int)
    rng = np.random.default_rng(seed)
    ari = []
    for _ in range(10):
        k = rng.choice(np.flatnonzero(keep), int(0.8 * keep.sum()), replace=False)
        pos = np.isin(np.flatnonzero(y), k)
        sub = (miss[y][pos] > np.median(miss[k])).astype(int)
        ari.append(adjusted_rand_score(lab[pos], sub))
    return lab, np.median(ari), cut


def random_partitions(combine, pos, lab, seed, active, single):
    rng = np.random.default_rng(seed)
    for i in range(s.REPS):
        p = np.split(rng.permutation(pos), [(lab == 0).sum()])
        yield i, combine(p) if active else single


def sensor_test(a, b, seed):
    def fraction(a, b):
        d, _, flags, alarm = s.drift(a, b)
        eligible = np.isfinite(d).sum()
        s.need(eligible > 0, "no eligible sensors for recent comparison")
        return flags.sum() / eligible, alarm

    rng = np.random.default_rng(seed)
    recent = a[-100:]
    z = np.vstack((recent, b))
    frac, active = fraction(recent, b)
    null = []
    for _ in range(10):
        k = rng.permutation(200)
        null.append(fraction(z[k[:100]], z[k[100:]]))
    return {
        "recent_fraction": frac,
        "recent_alarm": active,
        "mixed_mean": np.mean([v for v, _ in null]),
        "mixed_alarms": sum(f for _, f in null),
    }


def run(args):
    path, lag, gates, prior = args
    data = s.load(path)
    x, t, y, _ids = data
    profiles = []
    selected = []
    miss = []
    smallsets = []
    for g in gates[gates.lag == lag].itertuples():
        k = g.start
        seed = 91273 + k * 100 + lag
        key = {"start": k, "lag": lag, "phase": g.phase}
        tr, ty, te, idx = s.batches(data, k, lag)
        true = y[k : k + 100]
        a, b = s.select_inputs(tr, te)
        null = sensor_test(a, b, seed)
        z, by, q = s.expert_inputs(tr, ty, te)
        pos = np.flatnonzero(by)
        lab, ari = s.clusters(z[pos], seed)
        minority = lab == np.bincount(lab).argmin()
        s.need(
            minority.sum() == g.smaller and abs(ari - g.ari) < 1e-9,
            "latent cluster replication",
        )
        members = tr.index.to_numpy()[ty][minority]
        dates = t.iloc[members].dt.date
        if len(members) == 7:
            smallsets.append(set(members))
        mlab, mari, cut = availability_groups(tr, ty, seed + 71)
        groupn = np.bincount(mlab, minlength=2)
        active = s.stable(groupn.min(), mari)
        other = tr.index.to_numpy()[ty][~minority]
        profiles.append(
            dict(
                **key,
                full_fraction=g.shifted / g.eligible,
                **null,
                kmeans_smaller=len(members),
                distinct_dates=dates.nunique(),
                in_initial_275=int((members < 275).sum()),
                top_day_cases=int(dates.value_counts().max()),
                minority_missing=x.iloc[members].isna().to_numpy().mean(),
                other_missing=x.iloc[other].isna().to_numpy().mean(),
                mask_cut=cut,
                lower=groupn[0],
                higher=groupn[1],
                mask_ari=mari,
                mask_active=active,
            )
        )
        combine = s.combiner(z, by, q, idx)
        single = combine([pos])
        km = combine([pos[lab == j] for j in (0, 1)]) if g.smaller >= 2 else single
        mask = combine([pos[mlab == j] for j in (0, 1)]) if active else single
        ranks = {"pooled": single, "ungated_experts": km, "mask": mask}
        for prefix, split, gate in [
            ("km_random", lab, g.smaller >= 2),
            ("mask_random", mlab, active),
        ]:
            for i, r in random_partitions(combine, pos, split, seed + 44, gate, single):
                ranks[f"{prefix}_{i:02}"] = r
        for name, r in ranks.items():
            pair = s.compare(true, r, single)
            selected.append(
                dict(
                    **key,
                    method=name,
                    fail=true.sum(),
                    pooled=true[single <= 10].sum(),
                    **pair,
                )
            )
        # Replicate RF membership for within-block diagnostic only; no placebo reruns.
        rfs = []
        for rs in s.SEEDS:
            rf = s.rank(s.fit_forest(a, ty, rs).predict_proba(b)[:, 1], idx)
            rfs.append(rf)
            checks = prior[
                (prior.start == k) & (prior.lag == lag) & (prior.seed == rs)
            ].set_index("method")
            for name in ("pooled", "ungated_experts"):
                paired = s.compare(true, ranks[name], rf)
                s.need(
                    all(checks.loc[name, m] == v for m, v in paired.items()),
                    "primary pairing",
                )
            selected.append(
                dict(
                    **key,
                    method="rf_" + str(rs),
                    fail=true.sum(),
                    pooled=true[single <= 10].sum(),
                    **s.compare(true, rf, single),
                )
            )
        rfs = np.array(rfs).T
        for i in np.flatnonzero(true):
            miss.append(
                dict(
                    **key,
                    row=k + i,
                    kind=s.category(rfs[i]),
                    minrank=min(rfs[i]),
                    medrank=np.median(rfs[i]),
                    maxrank=max(rfs[i]),
                    missing=te.iloc[i].isna().mean(),
                    single=single[i] <= 10,
                    km=km[i] <= 10,
                    mask=mask[i] <= 10,
                )
            )
        print("diagnosed", lag, k, active, flush=True)
    return profiles, selected, miss, smallsets


def main(path, primary, out):
    out = s.fresh_destination(out)
    s.need(s.versions() == s.ENV, "reference environment")
    tables = s.primary_tables(primary)
    with ProcessPoolExecutor(max_workers=3) as p:
        results = list(
            p.map(
                run, [(path, lag, tables["gates"], tables["paired"]) for lag in s.LAGS]
            )
        )
    profile, d, m, groups = [list(chain.from_iterable(t)) for t in zip(*results)]
    profile = pd.DataFrame(profile)
    d = pd.DataFrame(d)
    m = pd.DataFrame(m)
    s.need(len(groups) > 0, "no seven-case group in replay")
    repeated = {
        "cells": len(groups),
        "unique_sets": len(set(map(frozenset, groups))),
        "union": len(set.union(*groups)),
        "intersection": len(set.intersection(*groups)),
    }
    print("seven-case sets", repeated)
    within = []
    for (lag, k), t in m.groupby(["lag", "start"]):
        missed = t.minrank > 10
        within.append(
            {
                "lag": lag,
                "start": k,
                "n_missed": missed.sum(),
                "n_hit": (~missed).sum(),
                "missing_gap_pp": 100
                * (t.loc[missed, "missing"].mean() - t.loc[~missed, "missing"].mean()),
            }
        )
    within = pd.DataFrame(within)
    ref = tables["misses"]
    for r in ref.itertuples():
        zz = m[(m.phase == r.phase) & (m.lag == r.lag)]
        s.need(
            len(zz) == r.fail
            and all(
                zz.kind.eq(k).sum() == getattr(r, k)
                for k in ["all_hit", "partial", "near", "middle", "deep"]
            ),
            "miss replication",
        )
    late = m[m.phase == "later"]
    persist = late.groupby("row").minrank.min().gt(10)
    cohort = late[late.row.isin(persist[persist].index)]
    overlap = tables["overlap"]
    expected = overlap.loc[
        overlap[["miss_0", "miss_7", "miss_30"]].eq(1).all(axis=1), "failures"
    ].sum()
    s.need(
        len(persist) == overlap.failures.sum()
        and persist.sum() == expected
        and late.groupby("row").lag.nunique().eq(len(s.LAGS)).all()
        and not late.duplicated(["row", "lag"]).any(),
        "common subgroup",
    )
    bycase = cohort.groupby("row").agg(
        best=("minrank", "min"),
        single=("single", "max"),
        km=("km", "max"),
        mask=("mask", "max"),
    )
    repeated.update(
        late_all_nine_missed=len(bycase),
        best_over_20=int(bycase.best.gt(20).sum()),
        best_over_50=int(bycase.best.gt(50).sum()),
        ever_pooled=int(bycase.single.sum()),
        ever_km=int(bycase.km.sum()),
        ever_mask=int(bycase["mask"].sum()),
    )
    same = cohort.groupby("lag")[["single", "km", "mask"]].sum().reset_index()
    s.need(
        len(d) == 22 * 46 and d.groupby(["lag", "start"]).method.nunique().eq(46).all(),
        "controls",
    )
    totals = (
        d.groupby(["lag", "method"])[["hits", "gained", "lost", "swapped", "pooled"]]
        .sum()
        .reset_index()
    )
    results = []
    for lag, t in totals.groupby("lag"):
        for name, prefix in MATCHED.items():
            v = t[t.method.str.startswith(prefix)].hits
            w = t[t.method == name].iloc[0]
            results.append(
                {
                    "lag": lag,
                    "method": name,
                    "rf_mean": t[t.method.str.startswith("rf_")].hits.mean(),
                    "pooled": w.pooled,
                    "hits": w.hits,
                    "gained_over_pooled": w.gained,
                    "lost_from_pooled": w.lost,
                    "swaps": w.swapped,
                    "matched_mean": v.mean(),
                    "matched_p95": v.quantile(0.95),
                    "random_ge": int((v >= w.hits).sum()),
                }
            )
    table = pd.DataFrame(results)
    check_roster(d, table)
    export(
        {
            "diagnostics": profile,
            "comparisons": d,
            "matched": table,
            "within": within,
            "persistent": same,
        },
        repeated,
        out,
    )
    print(table.to_string(index=False))
    print(repeated)


EXPORT_NAMES = ("diagnostics", "comparisons", "matched", "within", "persistent")


def export(tables, groups, out):
    with s.stage_report(out) as stage:
        s.need(set(tables) == set(EXPORT_NAMES), "unexpected export tables")
        # Only fixed names from this module participate in path construction.
        for name in EXPORT_NAMES:
            path = stage / (name + ".csv")
            s.need(path.resolve().parent == stage.resolve(), "invalid report path")
            tables[name].to_csv(
                path,
                mode="x",
                index=False,
                float_format="%.9f",
                lineterminator="\n",
            )
        with (stage / "groups.json").open("x", encoding="utf-8", newline="\n") as dest:
            dest.write(json.dumps(groups, indent=2) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])

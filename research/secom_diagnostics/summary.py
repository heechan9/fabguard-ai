"""Summaries and the prespecified rejection screen. Reads aggregate tables only."""

import sys

import study

# isort: split
import pandas as pd


def demand(x, msg):
    if not x:
        raise ValueError(msg)


def summarize(folder):
    d = study.primary_tables(folder)["paired"]
    d["delta"] = d.hits - d.rf
    keys = ["start", "lag", "seed"]
    demand((d.delta == d.gained - d.lost).all(), "gain/loss")
    demand(
        (d[["lost", "gained"]].le(d.swapped, axis=0)).all().all()
        and d.swapped.between(0, 10).all(),
        "exchanges",
    )
    demand(d.groupby(keys).rf.nunique().eq(1).all(), "reference across methods")
    demand(
        d.loc[d.method.isin(["pooled", "experts", "ungated_experts"])]
        .groupby(["start", "lag", "method"])
        .hits.nunique()
        .eq(1)
        .all(),
        "specialist repeated values",
    )
    main = d[~d.method.str.startswith("shuffle")].copy()
    sums = ["fail", "rf", "hits", "gained", "lost", "swapped", "delta"]
    seeds = main.groupby(["method", "lag", "seed"])[sums].sum()
    phase_seed = main.groupby(["method", "phase", "lag", "seed"])[sums].sum()
    by_phase = phase_seed.groupby(["method", "phase", "lag"]).mean()
    by_lag = seeds.groupby(["method", "lag"]).mean()
    per_cell = d.groupby(["method", "start", "lag"])[sums].mean().reset_index()
    controls = []
    for method, control in [("drift", "shuffle_sensor"), ("experts", "shuffle_group")]:
        for lag in [0, 7, 30]:
            block = per_cell[(per_cell.method == method) & (per_cell.lag == lag)]
            total = block.hits.sum()
            base = block.rf.sum()
            drops = block.delta.sum() - block.delta
            v = (
                per_cell[
                    per_cell.method.str.startswith(control) & (per_cell.lag == lag)
                ]
                .groupby("method")
                .hits.sum()
            )
            demand(len(v) == 20 and len(block) == (4 if lag == 30 else 9), "replicates")
            other = "pooled" if method == "experts" else "ungated_shift"
            otherhit = by_lag.loc[(other, lag), "hits"]
            controls.append(
                {
                    "method": method,
                    "lag": lag,
                    "blocks": len(block),
                    "rf": base,
                    "hits": total,
                    "paired_mean_delta": total - base,
                    "random_mean": v.mean(),
                    "random_p95": v.quantile(0.95),
                    "random_ge": (v >= total - 1e-8).sum(),
                    "leave_one_min": drops.min(),
                    "leave_one_max": drops.max(),
                    "other": other,
                    "other_hits": otherhit,
                    "above_p95": total > v.quantile(0.95) + 1e-8,
                    "all_drops_positive": drops.min() > 1e-8,
                    "over_pooled": (
                        total > otherhit + 1e-8 if method == "experts" else None
                    ),
                }
            )
    controls = pd.DataFrame(controls)
    screens = []
    for name, t in controls.groupby("method"):
        ph = by_phase.loc[name, "delta"]
        sp = phase_seed.loc[name, "delta"]
        screen = {
            "phase_wins": (ph > 1e-8).sum(),
            "phase_ties": (ph.abs() < 1e-8).sum(),
            "phase_losses": (ph < -1e-8).sum(),
            "seed_phase_losses": (sp < 0).sum(),
            "lags_above_random": t.above_p95.sum(),
            "lags_robust": t.all_drops_positive.sum(),
            "pooled_wins": (int(t.over_pooled.sum()) if name == "experts" else None),
        }
        ok = (
            screen["phase_wins"] == 5
            and screen["seed_phase_losses"] == 0
            and screen["lags_above_random"] == 3
            and screen["lags_robust"] == 3
            and screen["pooled_wins"] in (None, 3)
        )
        screens.append(
            dict(
                method=name,
                **screen,
                decision="independent study only" if ok else "HOLD",
            )
        )
    return {
        "by_lag": by_lag.reset_index(),
        "by_seed": seeds.reset_index(),
        "by_phase": by_phase.reset_index(),
        "by_phase_seed": phase_seed.reset_index(),
        "controls": controls,
        "screen": pd.DataFrame(screens),
    }


EXPORT_NAMES = ("by_lag", "by_seed", "by_phase", "by_phase_seed", "controls", "screen")


def export(tables, out):
    with study.stage_report(out) as stage:
        study.need(set(tables) == set(EXPORT_NAMES), "unexpected export tables")
        # Only fixed names from this module participate in path construction.
        for name in EXPORT_NAMES:
            path = stage / (name + ".csv")
            study.need(path.resolve().parent == stage.resolve(), "invalid report path")
            tables[name].to_csv(
                path,
                mode="x",
                index=False,
                float_format="%.8f",
                lineterminator="\n",
            )


if __name__ == "__main__":
    destination = study.fresh_destination(sys.argv[2])
    tables = summarize(sys.argv[1])
    export(tables, destination)
    for name in ("by_lag", "controls", "screen"):
        print(tables[name].round(3).to_string(index=False))

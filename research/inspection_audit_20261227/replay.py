"""Development replay only. Run as a script from the repository root."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from fabguard.config import ExperimentConfig, OFFICIAL_HASHES
from fabguard.data import load_secom, time_holdout
from fabguard.modeling import candidates, build_pipeline


def available(frame, start, days):
    return frame.timestamp + pd.Timedelta(days=days) < start


def summarize(batch, rf, linear, budget):
    blend = (pd.Series(rf).rank() + pd.Series(linear).rank()).to_numpy() / 2
    ids = batch.sample_id.to_numpy()
    truth = batch.label.to_numpy()
    a, b = [np.lexsort((ids, -s))[:budget] for s in (rf, blend)]
    return dict(fail=int(truth.sum()), budget=budget, rf=int(truth[a].sum()),
                blend=int(truth[b].sum()), lost=int(truth[np.setdiff1d(a, b)].sum()),
                gained=int(truth[np.setdiff1d(b, a)].sum()),
                rf_ap=round(average_precision_score(truth, rf), 6),
                blend_ap=round(average_precision_score(truth, blend), 6))


def replay(directory, stress=False):
    config = ExperimentConfig()
    models = {c.name: c for c in candidates(config)}
    # The existing loader validates and parses only these private copies.
    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp)
        for name in OFFICIAL_HASHES:
            copyfile(directory / name, snapshot / name)
        dev, _ = time_holdout(load_secom(snapshot))
    if len(dev) != 1175:
        raise ValueError("Unexpected development split")
    x = dev.filter(regex="^feature_")
    for i in (775, 875, 975, 1075):
        batch = dev.iloc[i:i+100]
        if dev.timestamp.iloc[i-1] >= batch.timestamp.min():
            raise ValueError("Timestamp split")
        test = x.iloc[i:i+100]
        runs = range(20) if stress else range(1)
        masked = [test.mask(np.random.default_rng(config.random_seed+i+1000*j)
                            .random(test.shape) < 0.05) for j in runs]
        for days in (0, 7, 30):
            use = available(dev, batch.timestamp.min(), days)
            rf = build_pipeline(models["random_forest_depth_none_leaf_8"], config)
            rf.set_params(model__n_jobs=1)
            linear = build_pipeline(models["l1_logistic_c_0.1"], config)
            for estimator in (rf, linear):
                estimator.fit(x[use], dev.label[use])
            cases = enumerate(masked) if stress else [(None, test), (0, masked[0])]
            for seed, inputs in cases:
                scores = [m.predict_proba(inputs)[:, 1] for m in (rf, linear)]
                key = {"mask_run": seed} if stress else {}
                yield dict(**key, start=i, lag_days=days, mask_pct=0 if seed is None else 5,
                           train=int(use.sum()),
                           **summarize(batch, *scores, budget=10))


def table(source, stress):
    rows = pd.DataFrame(replay(source, stress))
    if stress:
        rows = rows.groupby(["lag_days", "mask_run"], as_index=False)[
            ["budget", "fail", "rf", "blend", "lost", "gained"]].sum()
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    print(table(args.source, args.stress).to_csv(index=False), end="")

"""SECOM exploratory replay. Run 'python study.py secom.zip NEW_DIRECTORY'."""

# This standalone replay fixes thread counts before importing numeric libraries.
import ctypes
import hashlib
import io
import json
import os
import platform
import stat
import sys
import tempfile
import warnings
import zipfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from itertools import chain
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["BLIS_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("error", category=ConvergenceWarning)
HERE = Path(__file__).resolve().parent
SEEDS = (20260822, 20260823, 20260824)
LAGS = (0, 7, 30)
REPS = 20
CELLS = {
    (k, lag) for k in range(275, 1175, 100) for lag in LAGS if lag != 30 or k >= 775
}
REFERENCE_KEYS = {(k, lag, seed) for k, lag in CELLS for seed in SEEDS}
ARCH = "eea568baf3c2229096d7d294cf0b096b5502bd96d92c0b80a65b84714059be8e"
REF = "449ea2a0c88a1d1e5e95fa7c8c12192a6592f18c1758283b42534090877191e6"


ENV = ["3.12.16", "2.3.5", "2.2.3", "1.17.0", "1.8.0"]
PRIMARY = {
    "gates": "80d5fb359ce96e9a1b6cdeda233214d493607f563e2878f55be09820c773e512",
    "misses": "e9678da73376fa3d7dee4ba56c9cb6f648d156c53dc11828027b4950979db43b",
    "overlap": "8e92d63220ae6518515290208aa15cd2c24733e8807b20582fad2cecf6766825",
    "paired": "e1d63a072b1ebd6efec1854870176393dd51db5dcbe7073528821206549a3aea",
    "profile": "9cc998b3fca168f9691265243e9911b348fd36f4276a6043ea5a36db750d94a5",
    "rf_check": "11df8b4bb4ddeadd58b310585774c087cf5db6a3c8000aec15839b9a686c0f57",
}
METHODS = {
    "rf",
    "pooled",
    "experts",
    "ungated_experts",
    "drift",
    "ungated_shift",
    *(f"shuffle_{kind}_{i:02}" for kind in ("sensor", "group") for i in range(REPS)),
}


def need(b, t):
    if not b:
        raise ValueError(t)


def checked(path, digest, limit):
    path = Path(path)
    need(stat.S_ISREG(path.lstat().st_mode), "regular file")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    need(
        len(data) <= limit and hashlib.sha256(data).hexdigest() == digest,
        "digest or size: " + path.name,
    )
    return data


def subset(meta, lines):
    # Timestamps alone determine membership. Discard all other rows before numeric conversion.
    tm = pd.Series(
        pd.to_datetime(
            [s.split(maxsplit=1)[1].strip(b'"').decode() for s in meta],
            format="%d/%m/%Y %H:%M:%S",
        )
    )
    ix = tm.sort_values(kind="stable").index.to_numpy()
    need(
        len(lines) == len(ix) == 1567 and tm.iloc[ix[1174]] < tm.iloc[ix[1175]], "split"
    )
    ids = ix[:1175].copy()
    y = np.array([int(meta[i].split()[0]) for i in ids])
    x = pd.read_csv(
        io.BytesIO(b"\n".join(lines[i] for i in ids)), sep=r"\s+", header=None
    )
    need(x.shape == (1175, 590) and set(y) == {-1, 1}, "input")
    return x, tm.iloc[ids].reset_index(drop=True), y == 1, ids


def load(path):
    with zipfile.ZipFile(io.BytesIO(checked(path, ARCH, 3 * 1024**2))) as z:
        return subset(
            z.read("secom_labels.data").splitlines(), z.read("secom.data").splitlines()
        )


def history(t, k, lag):
    h = (t + pd.Timedelta(days=lag) < t.iloc[k]).to_numpy()
    need(0 < k <= 1075 and not h[k:].any(), "strict training cutoff")
    return h


def select_inputs(a, b):
    a = a.loc[:, (a.isna().mean() <= 0.5) & (a.nunique() > 1)]
    a = a.loc[:, ~a.T.duplicated()]
    return a.to_numpy(), b.loc[:, a.columns].to_numpy()


def rank(score, ids, second=None):
    need(
        len(score) == len(set(ids)) == len(ids) == 100 and np.isfinite(score).all(),
        "rank input",
    )
    if second is None:
        second = np.zeros(len(ids))
    need(
        np.shape(second) == np.shape(score) == np.shape(ids) == (100,)
        and np.isfinite(second).all(),
        "rank tie",
    )
    order = np.lexsort((ids, -second, -score))
    return np.argsort(order) + 1


def ks(x, y):
    a, b = np.sort(x), np.sort(y)
    v = np.concatenate([a, b])
    # Subtract integer counts first. 0.9 - 0.7 can incorrectly exceed 0.20.
    num = a.searchsorted(v, "right") * len(b) - b.searchsorted(v, "right") * len(a)
    return np.max(np.abs(num)) / (len(a) * len(b))


def flags(d):
    good = np.isfinite(d)
    flag = good & (d > 0.20)
    return flag, bool(good.any() and flag.sum() * 5 >= good.sum())


def drift(a, b):
    d = np.full(a.shape[1], np.nan)
    gap = np.zeros_like(d)
    for j in range(len(d)):
        x = a[np.isfinite(a[:, j]), j]
        v = b[np.isfinite(b[:, j]), j]
        if min(len(x), len(v)) >= 30:
            d[j] = ks(x, v)
            gap[j] = (np.median(v) - np.median(x)) * 0.5
    flag, alarm = flags(d)
    return d, gap, flag, alarm


def correct(b, gap, flag):
    z = b.copy()
    z[:, flag] -= gap[flag]
    need(np.array_equal(np.isnan(z), np.isnan(b)), "missingness")
    return z


def fit_forest(a, y, seed):
    return make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True),
        RandomForestClassifier(
            n_estimators=120,
            min_samples_leaf=8,
            max_features="sqrt",
            class_weight="balanced_subsample",
            random_state=seed,
            n_jobs=1,
        ),
    ).fit(a, y)


def rf_scores(a, b, y, ids, seed, shift, repseed):
    d, gap, flag, alarm = shift
    model = fit_forest(a, y, seed)

    def predict(z):
        return model.predict_proba(z)[:, 1]

    score = predict(b)
    applied = flag if alarm else np.zeros_like(flag)
    moved = predict(correct(b, gap, flag))
    active = predict(correct(b, gap, applied))
    if not alarm:
        need(np.array_equal(active, score), "no-alarm identity")
    else:
        need(np.array_equal(active, moved), "alarm consistency")
    ranks = {
        "rf": rank(score, ids),
        "drift": rank(active, ids),
        "ungated_shift": rank(moved, ids),
    }
    # Match the number of actually adjusted columns, including zero off alarm.
    pool = np.flatnonzero(np.isfinite(d))
    rng = np.random.default_rng(repseed)
    placebos = []
    for _ in range(REPS):
        chosen = rng.choice(pool, applied.sum(), replace=False)
        placebos.append(correct(b, gap, chosen))
    scores = predict(np.vstack(placebos)).reshape(REPS, 100)
    for i, p in enumerate(scores):
        ranks[f"shuffle_sensor_{i:02}"] = rank(p, ids)
    return score, ranks


def expert_inputs(x, y, test):
    cal = np.flatnonzero(~y)[4::5]
    keep = np.ones(len(y), bool)
    keep[cal] = False
    a, b = select_inputs(x.iloc[keep], pd.concat([x.iloc[cal], test]))
    # One common coordinate system for clustering and all matched classifiers.
    transform = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True), StandardScaler()
    ).fit(a)
    return (
        np.clip(transform.transform(a), -4, 4),
        y[keep],
        np.clip(transform.transform(b), -4, 4),
    )


def clusters(p, seed):
    def fit(z, i):
        return KMeans(n_clusters=2, random_state=i, n_init=10).fit(z)

    lab = fit(p, seed).labels_
    rng = np.random.default_rng(seed + 1)
    ari = []
    for i in range(10):
        sub = np.sort(rng.choice(len(p), int(0.8 * len(p)), replace=False))
        ari.append(adjusted_rand_score(lab[sub], fit(p[sub], seed + i + 2).labels_))
    return lab, float(np.median(ari))


def stable(n, ari):
    return n >= 10 and ari >= 0.60


def combiner(z, truth, q, ids):
    neg = np.flatnonzero(~truth)
    nc = len(q) - 100

    def predict(sub):
        k = np.sort(np.r_[neg, sub])
        model = LogisticRegression(
            C=0.01,
            solver="liblinear",
            class_weight="balanced",
            random_state=20260822,
            max_iter=3000,
        )
        logits = model.fit(z[k], truth[k]).decision_function(q)
        past = np.sort(logits[:nc])
        test_scores = logits[nc:]
        return past.searchsorted(test_scores, "right") / nc, test_scores

    def combine(groups):
        p, s = zip(*(predict(g) for g in groups))
        return rank(np.max(p, axis=0), ids, np.max(s, axis=0))

    return combine


def experts(x, y, test, ids, seed):
    z, truth, q = expert_inputs(x, y, test)
    pos = np.flatnonzero(truth)
    nc = len(q) - 100
    need(nc >= 1 and len(pos) >= 3, "support")
    lab, ari = clusters(z[pos], seed)
    size = np.bincount(lab, minlength=2)
    active = stable(size.min(), ari)

    combine = combiner(z, truth, q, ids)
    single = combine([pos])
    raw = combine([pos[lab == j] for j in (0, 1)]) if size.min() >= 2 else single
    ranks = {
        "pooled": single,
        "experts": raw if active else single,
        "ungated_experts": raw,
    }
    rng = np.random.default_rng(seed + 44)
    for i in range(REPS):
        groups = np.split(rng.permutation(pos), [size[0]])
        ranks[f"shuffle_group_{i:02}"] = combine(groups) if active else single
    return ranks, {
        "smaller": size.min(),
        "larger": size.max(),
        "ari": ari,
        "active": active,
        "cal_normals": nc,
    }


def batches(data, k, lag):
    x, t, y, ids = data
    u = slice(k, k + 100)
    h = history(t, k, lag)
    return x.loc[h], y[h], x.iloc[u], ids[u]


def fit(data, k, lag):
    train, y, test, ids = batches(data, k, lag)
    a, b = select_inputs(train, test)
    shift = drift(a, b)
    d, _gap, flag, alarm = shift
    repseed = 91273 + k * 100 + lag
    expert, extra = experts(train, y, test, ids, repseed)
    meta = dict(
        train=len(y),
        train_fail=y.sum(),
        features=a.shape[1],
        eligible=np.isfinite(d).sum(),
        shifted=flag.sum(),
        alarm=alarm,
        **extra,
    )
    outputs = []
    for seed in SEEDS:
        score, ranks = rf_scores(a, b, y, ids, seed, shift, repseed)
        outputs.append((seed, score, {**ranks, **expert}))
    return meta, outputs


def require_budget(before, after):
    for selected in (before, after):
        need(
            selected.shape == (100,)
            and selected.dtype == bool
            and selected.sum() == 10,
            "budget",
        )


def compare(y, r, ref):
    for values in (r, ref):
        need(np.array_equal(np.sort(values), np.arange(1, 101)), "rank permutation")
    need(y.shape == (100,) and y.dtype == bool, "binary target")
    before = ref <= 10
    after = r <= 10
    require_budget(before, after)
    gain = (y & after & ~before).sum()
    loss = (y & ~after & before).sum()
    hits = (y & after).sum()
    need(hits == (before & y).sum() + gain - loss, "pair")
    return {
        "hits": hits,
        "gained": gain,
        "lost": loss,
        "swapped": (after & ~before).sum(),
    }


def category(r):
    n = (r <= 10).sum()
    if n == 3:
        return "all_hit"
    if n:
        return "partial"
    return "near" if min(r) <= 20 else "middle" if min(r) <= 50 else "deep"


def validate_reference(base):
    need(
        base.model.eq("RF120").all()
        and base.phase.eq(np.where(base.start < 775, "early", "later")).all(),
        "RF metadata",
    )
    need(
        len(base) == len(REFERENCE_KEYS)
        and set(zip(base.start, base.lag, base.seed)) == REFERENCE_KEYS,
        "RF keys",
    )
    need(base.gain.eq(0).all() and base.loss.eq(0).all(), "RF self comparison")


def run(args):
    archive, lag = args
    data = load(archive)
    x, t, y, ids = data
    base = pd.read_csv(io.BytesIO(checked(HERE / "rf_saved.csv", REF, 32768)))
    validate_reference(base)
    details = []
    gates = []
    misses = []
    pauc = []
    for k in range(275, 1175, 100):
        h = history(t, k, lag)
        if h.sum() < 100 or len(set(y[h])) < 2:
            continue
        meta, outputs = fit(data, k, lag)
        key = {"phase": "early" if k < 775 else "later", "start": k, "lag": lag}
        u = slice(k, k + 100)
        actual = y[u]
        gates.append({**key, **meta, "fail": actual.sum()})
        for seed, s, ranks in outputs:
            rf = ranks["rf"]
            ctrl = base[
                (base.start == k) & (base.lag == lag) & (base.seed == seed)
            ].iloc[0]
            ap = average_precision_score(actual, s) if actual.any() else 0.0
            need(
                ctrl.train == h.sum()
                and ctrl.fail == actual.sum()
                and ctrl.hits == actual[rf <= 10].sum()
                and abs(ap - ctrl.ap) < 5.1e-10,
                "saved RF comparison",
            )
            pauc.append(
                {
                    **key,
                    "seed": seed,
                    "ap": ap,
                    "rf": ctrl.hits,
                    "ties_at_10": int(np.sort(s)[-10] == np.sort(s)[-11]),
                }
            )
            for name, r in ranks.items():
                details.append(
                    {
                        **key,
                        "seed": seed,
                        "method": name,
                        "fail": actual.sum(),
                        "rf": ctrl.hits,
                        **compare(actual, r, rf),
                    }
                )
        ranks = np.array([r["rf"] for _, _, r in outputs]).T
        alt = np.array([rank(s, -ids[u]) for _, s, _ in outputs]).T
        for i in np.flatnonzero(actual):
            r = ranks[i]
            b = category(r)
            misses.append(
                {
                    **key,
                    "row": k + i,
                    "kind": b,
                    "nearest": min(r),
                    "median": np.median(r),
                    "tie_change": int(b != category(alt[i])),
                    "missing": x.iloc[k + i].isna().mean(),
                    "flagged_fraction": meta["shifted"] / max(meta["eligible"], 1),
                    "alarm": meta["alarm"],
                }
            )
        print("done", k, lag, flush=True)
    return details, gates, misses, pauc


def combine(results):
    detail, gates, m, rf = [
        pd.DataFrame(list(chain.from_iterable(chunk))) for chunk in zip(*results)
    ]
    check_cells(detail, gates, rf)
    kinds = ["all_hit", "partial", "near", "middle", "deep"]
    cols = ["phase", "lag"]
    counts = (
        m.groupby(cols + ["kind"])
        .size()
        .unstack("kind", fill_value=0)
        .reindex(columns=kinds, fill_value=0)
    )
    counts["miss_all"] = counts[kinds[2:]].sum(axis=1)
    counts["median_near"] = (
        (m["nearest"].gt(10) & m["median"].le(20)).groupby([m.phase, m.lag]).sum()
    )
    counts["tie_changes"] = m.groupby(cols).tie_change.sum()
    counts["fail"] = m.groupby(cols).size()
    shared = m[m.phase == "later"].pivot(index="row", columns="lag", values="nearest")
    need(
        shared.shape == (13, 3) and not shared.isna().any().any(),
        "common late failures",
    )
    overlap = (
        (shared > 10)
        .astype(int)
        .groupby(list(LAGS))
        .size()
        .reset_index(name="failures")
    )
    overlap.columns = ["miss_0", "miss_7", "miss_30", "failures"]
    profile = (
        m.assign(outcome=np.where(m.nearest > 10, "missed_all", "hit_any"))
        .groupby(["lag", "outcome"])
        .agg(
            cases=("row", "size"),
            missing_pct=("missing", "mean"),
            mean_batch_shift_pct=("flagged_fraction", "mean"),
            on_alarm=("alarm", "sum"),
        )
        .reset_index()
    )
    profile[["missing_pct", "mean_batch_shift_pct"]] *= 100
    return {
        "paired": detail,
        "gates": gates,
        "misses": counts.reset_index(),
        "overlap": overlap,
        "profile": profile,
        "rf_check": rf,
    }


def check_cells(d, g, r):
    expected = CELLS
    for frame in (g, r, d):
        need(
            frame.phase.eq(np.where(frame.start < 775, "early", "later")).all(), "phase"
        )
        need(not frame.isna().any().any(), "incomplete cells")
    need(len(g) == 22 and set(zip(g.start, g.lag)) == expected, "cell count")
    expected3 = REFERENCE_KEYS
    need(len(r) == 66 and set(zip(r.start, r.lag, r.seed)) == expected3, "RF coverage")
    need(
        len(d) == 66 * len(METHODS) and set(d.method) == METHODS,
        "method coverage",
    )
    for _, v in d.groupby("method"):
        need(
            len(v) == 66 and set(zip(v.start, v.lag, v.seed)) == expected3,
            "pair missing",
        )


def primary_tables(folder):
    """Read one verified snapshot. All tables are frozen aggregates from this replay."""
    root = Path(folder)
    marker = root / "COMPLETE"
    need(marker.is_file() and not marker.is_symlink(), "incomplete")
    need(marker.read_bytes() == (json.dumps(ENV) + "\n").encode(), "primary versions")
    tables = {
        name: pd.read_csv(io.BytesIO(checked(root / f"{name}.csv", digest, 512 * 1024)))
        for name, digest in PRIMARY.items()
    }
    check_cells(tables["paired"], tables["gates"], tables["rf_check"])
    return tables


def versions():
    return [
        platform.python_version(),
        np.__version__,
        pd.__version__,
        scipy.__version__,
        sklearn.__version__,
    ]


def fresh_destination(path):
    out = Path(path)
    need(out.parent.is_dir(), "missing output parent")
    need(not out.exists() and not out.is_symlink(), "use new folder")
    return out


def publish_new(staging, out):
    """Publish atomically. Never use a check followed by a replacing rename."""
    if os.name == "nt":
        # On Windows os.rename refuses existing names, including empty folders.
        os.rename(staging, out)
        return
    source = os.fsencode(staging)
    target = os.fsencode(out)
    need(b"\0" not in source and b"\0" not in target, "invalid path")
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        at_fdcwd, rename_noreplace = -100, 1
        rename = libc.renameat2
        rename.argtypes = (
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_uint,
        )
        rename.restype = ctypes.c_int
        result = rename(at_fdcwd, source, at_fdcwd, target, rename_noreplace)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        rename_excl = 4
        rename = libc.renamex_np
        rename.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
        rename.restype = ctypes.c_int
        result = rename(source, target, rename_excl)
    else:
        raise NotImplementedError("Atomic exclusive directory rename unavailable")
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), os.fspath(out))


@contextmanager
def stage_report(path):
    """Publish a complete report in one rename on the destination filesystem."""
    out = fresh_destination(path)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".secom-") as scratch:
        staging = Path(scratch) / "report"
        staging.mkdir()
        yield staging
        try:
            publish_new(staging, out)
        except FileExistsError as exc:
            raise ValueError("use new folder") from exc


def main(archive, out):
    out = fresh_destination(out)
    need(
        versions() == ENV,
        "reference environment " + str(versions()),
    )
    with ProcessPoolExecutor(max_workers=3) as pool:
        tables = combine(list(pool.map(run, [(archive, l) for l in LAGS])))
    need(tables.keys() == PRIMARY.keys(), "primary table coverage")
    with stage_report(out) as stage:
        for name, df in tables.items():
            raw = df.to_csv(
                index=False, float_format="%.10f", lineterminator="\n"
            ).encode()
            need(
                hashlib.sha256(raw).hexdigest() == PRIMARY[name],
                f"replay drift: {name}",
            )
            with (stage / f"{name}.csv").open("xb") as dest:
                dest.write(raw)
        with (stage / "COMPLETE").open("xb") as marker:
            marker.write((json.dumps(versions()) + "\n").encode())


if __name__ == "__main__":
    main(*sys.argv[1:])

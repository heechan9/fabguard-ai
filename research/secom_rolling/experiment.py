"""Paired development replay. No scoring of the 392-row final split."""

import os
import stat
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

from fabguard.config import OFFICIAL_HASHES, ExperimentConfig
from fabguard.data import load_secom, time_holdout
from fabguard.modeling import build_pipeline, candidates


def require(c, msg):
    if not c:
        raise ValueError(msg)


def read_bounded(path, limit):
    """Read one small regular file with a hard cap even if the file grows."""

    def opener(name, flags):
        return os.open(
            name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        )

    require(stat.S_ISREG(path.lstat().st_mode), "expected a regular file")
    with open(path, "rb", opener=opener) as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode), "expected a regular file")
        require(info.st_size <= limit, "file too large")
        data = stream.read(limit + 1)
        require(len(data) <= limit, "file too large")
        return data


def snapshot(folder):
    with tempfile.TemporaryDirectory() as tmp:
        for name, digest in OFFICIAL_HASHES.items():
            blob = read_bounded(folder / name, 8 * 1024**2)
            require(sha256(blob).hexdigest() == digest, "source " + name)
            (Path(tmp) / name).write_bytes(blob)
        dev, _ = time_holdout(load_secom(Path(tmp)))
    require(len(dev) == 1175, "split")
    return dev


def perturb(z, i):
    yield "clean", -1, z
    for j in range(20):
        start = min(30 * j, 560)
        mask = np.zeros((100, 590), bool)
        mask[:, start : start + 30] = True
        yield "block", j, z.mask(mask)
        mask[:] = False
        mask.flat[
            np.random.default_rng(20261228 + i + j * 10000).choice(
                mask.size, 3000, replace=False
            )
        ] = True
        yield "scatter", j, z.mask(mask)


def available(ts, start, delay):
    return ts + pd.to_timedelta(delay, unit="D") < start


def fit_forest(features, labels, seed_offset):
    """Fit the same RF for every eligible window and allocation policy."""
    require(seed_offset in (0, 1, 2), "seed offset")
    require(features.index.equals(labels.index), "training alignment")
    cfg = ExperimentConfig()
    candidate = next(
        c for c in candidates(cfg) if c.name == "random_forest_depth_none_leaf_8"
    )
    model = build_pipeline(candidate, cfg)
    model.set_params(
        model__n_jobs=1,
        model__random_state=cfg.random_seed + seed_offset,
        model__n_estimators=360,
    )
    model.fit(features, labels)
    return model


def publish(table, path, *, float_format=None):
    """Publish a complete CSV once. Never replace an existing result."""
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        staged = Path(directory) / path.name
        table.to_csv(
            staged, index=False, float_format=float_format, lineterminator="\n"
        )
        os.link(staged, path)

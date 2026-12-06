"""Reproduce exploratory LAM 9600 fixed-budget checks; does not train FabGuard."""
import argparse
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re

import numpy as np
from scipy.io import loadmat
from sklearn.metrics import average_precision_score

BATCHES = ("29", "31", "33")
MACHINE = ("MACHINE_Data.mat", "LAMDATA", "l", "txm",
           "8d4e40f2c692c0a80a3e307665d31207037f52ed4bba89ecad60d8de86aa24c7")
OPTICAL = ("OES_DATA.mat", "OESDATA", "s", "int",
           "785eb082efe0110f5e88cc7bc3f98fe95652e7b82ecdd34b78599c949dbce3d3")


def load_wafers(directory, spec):
    name, var, prefix, ext, digest = spec
    path = directory / name
    hasher = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            hasher.update(chunk)
    actual = hasher.hexdigest()
    if actual != digest:
        raise ValueError(f"Original file checksum mismatch: {name}")
    raw = loadmat(path, squeeze_me=True, struct_as_record=False)[var]
    records = {}
    for names, matrices, labels in (
        (raw.calib_names, raw.calibration, ["normal"] * len(raw.calib_names)),
        (raw.test_names, raw.test, raw.fault_names),
    ):
        for identifier, matrix, label in zip(names, matrices, labels, strict=True):
            match = re.fullmatch(rf"{prefix}((?:29|31|33)[0-9]{{2}})\.{ext}", identifier.strip())
            if match is None or match[1] in records or not np.isfinite(matrix).all():
                raise ValueError("Invalid or duplicate wafer record")
            records[match[1]] = (label.strip(), matrix)
    return records


def deviation(test, train):
    center = np.median(train, axis=0)
    mad = 1.4826 * np.median(np.abs(train - center), axis=0)
    scale = np.where(mad > 1e-12, mad, train.std(axis=0))
    mask = scale > 1e-12
    if not mask.any():
        raise ValueError("No varying training channels")

    def average(features):
        return np.abs((features[:, mask] - center[mask]) / scale[mask]).mean(axis=1)

    normalizer = np.quantile(average(train), .9)
    if not normalizer > 0:
        raise ValueError("Training score cannot be normalized")
    return average(test) / normalizer


def compare(machine, pool, heldout, before_only, methods):
    train = sorted(key for key in pool if machine[key][0] == "normal"
                   and (key[:2] < heldout if before_only else key[:2] != heldout))
    test = sorted(key for key in pool if key.startswith(heldout))
    y = np.array([machine[key][0] != "normal" for key in test])
    budget = ceil(len(test) * .1)
    scores = methods(train, test)
    row = dict(experiment=heldout, held_out=len(test), deliberately_perturbed=int(y.sum()),
               budget=budget, training_normal=len(train), methods={})
    for name, values in scores.items():
        selected = sorted(range(len(test)), key=lambda i: (-values[i], test[i]))[:budget]
        row["methods"][name] = dict(captured=int(y[selected].sum()),
                                    average_precision=float(average_precision_score(y, values)))
    return row


def score_from(records, col_start, points, train, test):
    def features(keys):
        return np.array([np.median(records[key][1][:points, col_start:], axis=0) for key in keys])
    return deviation(features(test), features(train))


def evaluate(directory):
    machine = load_wafers(directory, MACHINE)
    optical = load_wafers(directory, OPTICAL)
    matched = set(machine) & set(optical)
    if (len(machine), len(optical), len(matched)) != (129, 126, 126):
        raise ValueError("Unexpected wafer coverage")
    if any(machine[key][0] != optical[key][0] for key in matched):
        raise ValueError("Disagreement between source scenario labels")

    def sensor_methods(train, test):
        a = score_from(machine, 2, None, train, test)
        b = score_from(optical, 0, None, train, test)
        return {"machine": a, "optical": b, "combined": (a+b)/2}

    def early_methods(train, test):
        return {"full": score_from(machine, 2, None, train, test),
                "first20": score_from(machine, 2, 20, train, test)}

    eligible = {key for key, (_, m) in machine.items() if len(m) >= 20
                and np.all(m[:20, 1] == 4) and np.all(np.diff(m[:20, 0]) > 0)}
    held = set(machine) - eligible
    return {
        "scope": "offline induced etch perturbations; not NAND product failures",
        "matched_wafers": len(matched),
        "sensor_comparison": [compare(machine, matched, batch, False, sensor_methods) for batch in BATCHES],
        "sensor_earlier_numbered_only": [
            compare(machine, matched, batch, True, sensor_methods) for batch in BATCHES[1:]],
        "early_comparison_withheld": len(held),
        "early_comparison_withheld_perturbed": sum(machine[key][0] != "normal" for key in held),
        "early_comparison": [compare(machine, eligible, batch, True, early_methods) for batch in BATCHES[1:]],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.directory), indent=2, allow_nan=False))

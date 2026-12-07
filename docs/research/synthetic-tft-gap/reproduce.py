"""Reconstruct a masked interval on one deterministic, fictional voltage sweep."""
import argparse
import csv
import hashlib
import json
import platform
import sys
from contextlib import nullcontext

import scipy
from scipy.interpolate import PchipInterpolator


def synthetic_sweep():
    # Integer units keep the fixture and its digest platform independent.
    return [(None if k == 20 else 125 * (k - 6),
             25 + 2 * k + max(k - 13, 0) ** 2) for k in range(25)]


def voltage_interval(mv):
    if mv is None:
        return ""
    if mv < 0:
        return "V < 0"
    if mv < 1000:
        return "0 <= V < 1"
    return "V >= 1"


def reconstruct(points, start, length):
    """Use the two brackets and up to one extra contiguous neighbor per side."""
    stop = start + length
    if length < 1 or start < 0 or stop > len(points):
        raise ValueError("Choose a nonempty interval inside the sweep.")
    if start == 0 or stop == len(points):
        return {}, "edge"
    if any(mv is None for mv, _ in points[start-1:stop+1]):
        return {}, "unknown_voltage"

    support = [start - 1, stop]
    if start >= 2 and points[start-2][0] is not None:
        support.insert(0, start - 2)
    if stop + 1 < len(points) and points[stop+1][0] is not None:
        support.append(stop + 1)
    cubic = PchipInterpolator([points[i][0] for i in support],
                              [points[i][1] for i in support], extrapolate=False)
    x0, y0 = points[start-1]
    x1, y1 = points[stop]
    predictions = {}
    for i in range(start, stop):
        mv = points[i][0]
        fraction = (mv - x0) / (x1 - x0)
        predictions[i] = (y0 + fraction * (y1 - y0), float(cubic(mv)))
    return predictions, ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=12, help="First hidden index (zero based)")
    parser.add_argument("--length", type=int, default=4, help="Consecutive samples to hide")
    parser.add_argument("--csv", help="Create a new CSV file (default: standard output)")
    args = parser.parse_args()
    points = synthetic_sweep()
    try:
        predictions, hold = reconstruct(points, args.start, args.length)
    except ValueError as exc:
        parser.error(str(exc))
    digest = hashlib.sha256(json.dumps(points, separators=(",", ":")).encode()).hexdigest()
    print(f"fixture_sha256={digest} python={platform.python_version()} scipy={scipy.__version__}",
          file=sys.stderr)
    try:
        dest = open(args.csv, "x", encoding="utf-8", newline="") if args.csv else nullcontext(sys.stdout)
    except OSError as exc:
        parser.exit(2, f"{exc}\n")
    with dest as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["index", "mV", "status", "available_nA", "linear_nA", "pchip_nA",
                         "gap_length", "voltage_interval", "reference_nA", "reason"])
        for i, (mv, current) in enumerate(points):
            masked = args.start <= i < args.start + args.length
            reason = hold if masked else ("unknown_voltage" if mv is None else "")
            status = "withheld" if reason else ("reconstructed" if masked else "observed")
            linear, pchip = predictions.get(i, (None, None))
            writer.writerow([i, mv, status, current if status == "observed" else None,
                             linear, pchip, args.length if masked else 0, voltage_interval(mv),
                             current if masked else None, reason])


if __name__ == "__main__":
    main()

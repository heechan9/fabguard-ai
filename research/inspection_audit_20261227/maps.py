"""Static reader for a single, pinned WM-811K release. Never unpickle input."""
import hashlib
import pickletools
import numpy as np
import pandas as pd
from tempfile import TemporaryFile

EXPECTED = "1d04fccb3dd3176b276878b926b20fead7e077c5751e4d353ea9741a5e7b5c65"
N = 811457
LOT_COUNT, LABELED, NEGATIVES = 46293, 172950, 147431
MAP_OFFSET = 12983935


def extract(path):
    rates, keys, lots, tags, patterns = [], [], [], [], []
    previous = None
    # Verify and parse the same bytes even if the source path changes mid-run.
    with TemporaryFile() as stream:
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
                stream.write(chunk)
        if digest.hexdigest() != EXPECTED:
            raise ValueError("Unknown layout or digest")
        stream.seek(589)
        sizes, indices = np.frombuffer(stream.read(16 * N), dtype="<f8").reshape(2, N)
        stream.seek(MAP_OFFSET)
        for op, arg, offset in pickletools.genops(stream):
            if op.name in ("BINSTRING", "SHORT_BINSTRING"):
                if previous in ("NEWTRUE", "NEWFALSE"):
                    data = arg.encode("latin1")
                    if len(rates) < N:
                        failed = data.count(b"\x02")
                        total = failed + data.count(b"\x01")
                        if not total or total + data.count(b"\x00") != len(data):
                            raise ValueError((offset, len(rates), total))
                        rates.append(failed / total)
                        keys.append(hashlib.sha256(data).digest())
                    elif len(tags) < N:
                        tags.append(data.decode("utf-32-le").rstrip("\x00"))
                    else:
                        patterns.append(data.decode("utf-32-le").rstrip("\x00"))
                        if len(patterns) == N:
                            break
                elif arg.startswith("l\0\0\0o\0\0\0t\0\0\0"):
                    lots.append(arg.encode("latin1").decode("utf-32-le").rstrip("\x00"))
            previous = op.name
    return pd.DataFrame(dict(lot=lots, wafer=indices, size=sizes, rate=rates,
                             key=keys, tag=tags, pattern=patterns))


def held_out(lot):
    digest = hashlib.sha256(("fabguard-v1-lot/" + lot).encode()).digest()
    return int.from_bytes(digest, "big") % 5 == 0


def rank(frame, budget, spread):
    """Prioritize high fail fractions, optionally taking one per lot per pass."""
    ordered = frame.sort_values(["rate", "lot", "wafer"], ascending=[False, True, True])
    if spread:
        turns = ordered.groupby("lot").cumcount()
        ordered = ordered.loc[turns.sort_values(kind="stable").index]
    return ordered.head(budget)


def unrestricted(frame):
    """Select before consulting label availability. Bound the paired difference."""
    k = len(frame) // 10
    a, b = [rank(frame, k, spread) for spread in (False, True)]
    def known_hits(rows):
        return int((~rows.pattern.isin(["none", ""])).sum())

    only_a = a.loc[a.index.difference(b.index)]
    only_b = b.loc[b.index.difference(a.index)]
    delta = known_hits(b) - known_hits(a)
    return dict(rate_only_unknown=int(only_a.pattern.eq("").sum()),
                spread_only_unknown=int(only_b.pattern.eq("").sum()),
                both_unknown=int(a.loc[a.index.intersection(b.index)].pattern.eq("").sum()),
                budget=k, rows=len(frame), overlap=len(a.index.intersection(b.index)),
                rate_known=known_hits(a), spread_known=known_hits(b),
                rate_unknown=int(a.pattern.eq("").sum()), spread_unknown=int(b.pattern.eq("").sum()),
                lower=delta-int(only_a.pattern.eq("").sum()),
                upper=delta+int(only_b.pattern.eq("").sum()))


def audit(frame):
    if (len(frame) != N or frame.lot.nunique() != LOT_COUNT
            or frame.duplicated(["lot", "wafer"]).any()
            or not frame.lot.str.fullmatch("lot[0-9]+").all()
            or not frame.wafer.isin(range(1, 26)).all()
            or not frame.rate.between(0, 1).all()
            or not (frame.tag.eq("") == frame.pattern.eq("")).all()
            or (frame.pattern != "").sum() != LABELED
            or (frame.pattern == "none").sum() != NEGATIVES):
        raise ValueError("Unexpected release counts or identities")
    hold = frame.lot.map({lot: held_out(lot) for lot in frame.lot.unique()})
    known = frame.pattern != ""
    duplicate = frame.key.duplicated(keep=False)
    cohort = frame[hold & known & ~duplicate]
    k = len(cohort) // 10
    stats = dict(total=len(frame), lots=frame.lot.nunique(), reserved_lots=frame[~hold].lot.nunique(),
                 eval_lots=frame[hold].lot.nunique(), eval_rows=int(hold.sum()),
                 eval_labeled=int((hold & known).sum()),
                 repeated_removed=int((hold & known & duplicate).sum()),
                 eligible=len(cohort), eligible_lots=cohort.lot.nunique(), budget=k)
    a, b = [rank(cohort, k, spread) for spread in (False, True)]
    for name, rows in (("pool", cohort), ("rate", a), ("spread", b)):
        pos = rows[rows.pattern != "none"]
        stats[name] = dict(hits=len(pos), positive_lots=pos.lot.nunique(),
                           selected_lots=rows.lot.nunique(),
                           by_pattern=pos.pattern.value_counts().to_dict())
    counts = [rows[rows.pattern != "none"].groupby("lot").size() for rows in (a, b)]
    change = counts[1].sub(counts[0], fill_value=0)
    stats.update(lots_losing=int((change < 0).sum()), lots_gaining=int((change > 0).sum()),
                 worst=int(min(0, change.min())) if len(change) else 0,
                 best=int(max(0, change.max())) if len(change) else 0)
    stats["all_labels_sensitivity"] = unrestricted(frame[hold & ~duplicate])
    stats["all_maps_sensitivity"] = unrestricted(frame[hold])
    return stats


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    print(json.dumps(audit(extract(parser.parse_args().source)), indent=2, sort_keys=True))

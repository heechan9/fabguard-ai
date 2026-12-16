"""Offline teaching cases. No equipment, model files, network or external inputs."""
import hashlib
import json
import platform
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns


@dataclass(frozen=True)
class Window:
    asset: str
    start: int
    end: int
    known_at: int


def gap_review(asset, now, schedule, approval):
    """A missing-reading alarm is already due. Times are integer UTC offsets."""
    if not isinstance(asset, str) or not asset.strip() or type(now) is not int:
        return "ALERT"
    for window in (schedule, approval):
        if not isinstance(window, Window) or window.asset != asset:
            return "ALERT"
        times = (window.start, window.end, window.known_at)
        if any(type(t) is not int for t in times):
            return "ALERT"
        if window.known_at > now or not window.start <= now < window.end:
            return "ALERT"
    if (schedule.start, schedule.end) != (approval.start, approval.end):
        return "ALERT"
    return "PLANNED_STOP"


@dataclass(frozen=True)
class Receipt:
    number: int
    asset: str
    tick: int
    value: int
    model: str
    generation: int
    original: str


class Study:
    """One ordered stream in memory. Every issued receipt remains historical."""
    def __init__(self):
        self._model = "A"
        self._generation = 1
        self._issued = {}
        self._values = {}

    def activate(self, model):
        if not isinstance(model, str) or not model.strip():
            raise ValueError("missing model name")
        self._model = model
        self._generation += 1

    def observe(self, asset, tick, value):
        if not isinstance(asset, str) or not asset.strip():
            raise ValueError("invalid asset")
        if type(tick) is not int or type(value) is not int:
            raise ValueError("integer measurement time and value required")
        values = self._values.setdefault((asset, tick), {})
        if value in values:
            return values[value]
        receipt = Receipt(len(self._issued) + 1, asset, tick, value, self._model,
                          self._generation, "HOLD" if values else "RECORDED")
        self._issued[receipt.number] = receipt
        values[value] = receipt
        return receipt

    def review(self, receipt):
        # Object identity limits a receipt to this in-memory study.
        if not isinstance(receipt, Receipt) or self._issued.get(receipt.number) is not receipt:
            return "HOLD", "UNKNOWN"
        if len(self._values[receipt.asset, receipt.tick]) > 1:
            return "HOLD", "CONFLICT"
        if (receipt.model, receipt.generation) != (self._model, self._generation):
            return "HOLD", "STALE"
        return "CURRENT", "MATCH"


def scenarios():
    planned = Window("tool-1", 100, 200, 40)
    approvals = {
        "agreed": Window("tool-1", 100, 200, 90),
        "missing": None,
        "different_interval": Window("tool-1", 130, 200, 90),
        "future": Window("tool-1", 100, 200, 160),
    }
    alarms = {k: gap_review("tool-1", 150, planned, v) for k, v in approvals.items()}
    study = Study()
    first = study.observe("tool-1", 10, 7)
    other = study.observe("tool-1", 11, 8)
    study.observe("tool-1", 10, 9)
    conflict = {"issued": first.original, "on_recheck": study.review(first),
                "unaffected": study.review(other)}
    sequence = [study.review(other)]
    for model in ("B", "A"):
        study.activate(model)
        sequence.append(study.review(other))
    fresh = study.observe("tool-1", 12, 8)
    return {"alarm": alarms, "late_conflict": conflict,
            "old_receipt_on_A_B_A": sequence, "new_receipt": study.review(fresh)}


LATEST = """SELECT tick, seq, value FROM event WHERE asset = ?
            ORDER BY tick DESC, seq DESC LIMIT 1"""


def trace(count):
    """Fixed interleaved readings with timestamp ties and late arrivals."""
    return [(i, i % 8, (i // 16) - (3 if i % 13 == 0 else 0), (i * 17) % 101)
            for i in range(count)]


def newest(rows):
    # Separate reference independent of SQL ordering.
    return [max((tick, seq, value) for seq, key, tick, value in rows if key == asset)
            for asset in range(8)]


def measure(db_path, rows, indexed, expected):
    with closing(sqlite3.connect(db_path)) as db:
        db.execute("CREATE TABLE event(seq INTEGER PRIMARY KEY, asset INTEGER, tick INTEGER, value INTEGER)")
        db.executemany("INSERT INTO event VALUES (?, ?, ?, ?)", rows)
        if indexed:
            db.execute("CREATE INDEX recent ON event(asset, tick DESC, seq DESC)")
        db.commit()
        if db.execute("SELECT * FROM event ORDER BY seq").fetchall() != rows:
            raise RuntimeError("history changed")
        timings = []
        for _ in range(10):
            start = perf_counter_ns()
            observed = [db.execute(LATEST, (asset,)).fetchone() for asset in range(8)]
            timings.append(perf_counter_ns() - start)
            if observed != expected:
                raise RuntimeError("latest-row mismatch")
    return {"bytes": db_path.stat().st_size, "median_8_reads_us": median(timings[1:]) / 1000}


def compare(count):
    rows = trace(count)
    expected = newest(rows)
    raw = json.dumps(rows, separators=(",", ":")).encode("ascii")
    with TemporaryDirectory() as folder:
        return {"rows": count, "input_sha256": hashlib.sha256(raw).hexdigest(),
                "plain": measure(Path(folder) / "plain.db", rows, False, expected),
                "indexed": measure(Path(folder) / "indexed.db", rows, True, expected)}


if __name__ == "__main__":
    print(json.dumps({"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
                      "os": platform.system(), **scenarios(),
                      "history": [compare(n) for n in (512, 8192, 32768)]}, indent=2))

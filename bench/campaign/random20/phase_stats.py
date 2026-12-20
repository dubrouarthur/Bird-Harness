"""Offline empirical tool-turn gaps for the original 165 public trajectories.

Run with action-profile.csv as the only argument. Quantiles are nearest ranks.
Missing events are censored and reported separately. An event turn is excluded.
A group is any tagged tool in a turn, regardless of outcome, not proof of progress.
"""

import csv
import hashlib
import io
import sys
from itertools import product
from pathlib import Path

SHA256 = "dfadaa03b23cdacaacec4c5b5cab9163eead234f67d9a9cbe556e930044c2ff5"
GIT = ("review", "stage", "commit")
SIGNALS = ("edit", "suite", "script", *GIT)
GROUPS = {
    "any": SIGNALS,
    "work": ("edit", "suite", "script"),
    "edit_or_suite": ("edit", "suite"),
    "edit": ("edit",),
    "suite": ("suite",),
    "script": ("script",),
    "git": GIT,
    "commit": ("commit",),
}


def load(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Unexpected action-profile.csv revision")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    keys = [(r["harness"], r["task"], r["attempt"]) for r in rows]
    agents, tasks = ({k[i] for k in keys} for i in [0, 1])
    if (
        len(agents) != 5
        or len(tasks) != 11
        or len(keys) != 165
        or set(keys) != set(product(agents, tasks, "123"))
    ):
        raise ValueError("Expected five complete 11-task, three-attempt panels")
    for r in rows:
        if r["status"] != "ok" or r["verdict"] not in ("pass", "fail"):
            raise ValueError("Missing or incomplete observation")
        for k in SIGNALS:
            n, lo, hi = int(r[k]), int(r["first_" + k]), int(r["last_" + k])
            if not (
                n == lo == hi == 0
                or 1 <= lo <= hi <= int(r["turns"])
                and 1 <= n <= hi - lo + 1
            ):
                raise ValueError("Invalid event interval")
    return rows


def gaps(row, tags):
    first = [int(row["first_" + k]) for k in tags if int(row[k])]
    if not first:
        return None
    return min(first) - 1, int(row["turns"]) - max(int(row["last_" + k]) for k in tags)


def quantiles(xs):
    xs = sorted(xs)
    return [xs[(p * len(xs) - 1) // 100] if xs else "" for p in (50, 90, 95, 99, 100)]


def report(rows, out):
    cols = ("median", "p90", "p95", "p99", "max")
    out.writerow(
        [
            "verdict",
            "event",
            "n",
            "missing",
            *("before_" + c for c in cols),
            *("after_" + c for c in cols),
        ]
    )
    for verdict in ("pass", "fail"):
        block = [r for r in rows if r["verdict"] == verdict]
        for name, tags in GROUPS.items():
            spans = [pair for r in block if (pair := gaps(r, tags)) is not None]
            out.writerow(
                [
                    verdict,
                    name,
                    len(spans),
                    len(block) - len(spans),
                    *quantiles(a for a, _ in spans),
                    *quantiles(b for _, b in spans),
                ]
            )


if __name__ == "__main__":
    report(load(sys.argv[1]), csv.writer(sys.stdout, lineterminator="\n"))

"""Frozen task expansion. No model calls, no submissions, no estimated wins."""
from __future__ import annotations

import argparse
import csv
import io
from collections import Counter
from pathlib import Path

from expansion import SWE, TB, audit, inventory, panels
from six_tasks.summary import TASKS

ROOT = Path(__file__).resolve().parent
ADDITIONS = ("raman-fitting", "merge-diff-arc-agi-task", "regex-chess", "overfull-hbox",
             "largest-eigenval", "polyglot-c-py")
# The first two panels exercise the local terminal runner. Then include software issues
# and approach the reference split. The old 18x1 panel is a separate series.
SIZES = ((6, 0), (12, 0), (12, 12), (22, 26), (43, 53), (86, 106), (87, 108))


def manifest():
    rows = {r["task"]: r for r in inventory()}
    order = panels()["full"]
    lead = (*TASKS, *ADDITIONS)
    if len(set(lead)) != 12 or not all(rows[t]["benchmark"] == TB for t in lead):
        raise ValueError("Invalid terminal pilot")
    terminal = list(lead) + [t for t in order if rows[t]["benchmark"] == TB and t not in lead]
    software = [t for t in order if rows[t]["benchmark"] == SWE]
    planned = {}
    for pair in SIZES:
        n, m = pair
        names = terminal[:n] + software[:m]
        if len(set(names)) != n + m or not set(planned).issubset(names):
            raise ValueError("A task was moved or repeated")
        for t in names:
            planned.setdefault(t, n + m)
    return [(size, rows[t]["benchmark"], rows[t]["stratum"], t) for t, size in planned.items()]


def plan(size):
    if size not in {sum(s) for s in SIZES}:
        raise ValueError("Unknown panel size")
    return [t for start, _, _, t in manifest() if start <= size]


def measure(rows, size):
    if rows:
        audit(rows, "full")
    expected = {(t, str(i)) for t in plan(size) for i in range(1, 4)}
    if any((r["task"], r["attempt"]) not in expected for r in rows):
        raise ValueError("Task or attempt outside frozen panel")
    counts = Counter(r["task"] for r in rows if r["verdict"] in {"pass", "fail"})
    return {"target": size, "trials": 3 * size, "scored": sum(counts.values()),
            "complete_tasks": sum(n == 3 for n in counts.values()), "missing": len(expected) - sum(counts.values())}


def publish():
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["first_panel_size", "benchmark", "stratum", "task"])
    w.writerows(manifest())
    return f.getvalue()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    cli.add_argument("--size", type=int, default=6)
    cli.add_argument("--results", type=Path)
    opt = cli.parse_args()
    file = ROOT / "doubling.csv"
    if opt.write:
        file.write_text(publish())
    elif file.read_text() != publish():
        raise ValueError("Panel order changed")
    if opt.results:
        with opt.results.open(encoding="utf-8") as f:
            report = measure(list(csv.DictReader(f)), opt.size)
        print(report)
        raise SystemExit(1 if report["missing"] else 0)
    for task in plan(opt.size):
        print(task)

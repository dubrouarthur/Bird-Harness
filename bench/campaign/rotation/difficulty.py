"""Descriptive Qwen panel check. Never load trajectories or launch a trial."""

import argparse
import csv
import io
import json
from collections import Counter
from math import comb
from pathlib import Path

from rotation import schedule

HERE = Path(__file__).parent
PANEL = HERE.parent / "random20"
DIAGNOSTICS = ("10", "12", "18")
SCORED = {"pass", "fail"}


def ordered_tasks():
    schedule.verify()
    with schedule.FILE.open(encoding="utf-8") as stream:
        return {
            row["task"]: row["stage"] if row["cohort"] == "rotating" else "fixed"
            for row in csv.DictReader(stream)
            if row["attempt"] == "1"
            and (row["stage"] == "1" or row["cohort"] == "rotating")
        }


def percentile(values, size, target):
    """Count all size-subsets below and at the observed total, using integer arithmetic."""
    bins = [Counter({0: 1})] + [Counter() for _ in range(size)]
    for score in values:
        for i in range(size, 0, -1):
            for prior, count in bins[i - 1].items():
                bins[i][prior + score] += count
    total = sum(bins[size].values())
    if total != comb(len(values), size):
        raise ValueError("Incomplete subset count")
    below = sum(count for score, count in bins[size].items() if score < target)
    return below, below + bins[size][target], total


def validate(rows, cell, tasks):
    expected = {(task, attempt) for task in tasks for attempt in ("1", "2", "3")}
    seen = set()
    passed = infra = 0
    for row in rows:
        key = row["task"], row["attempt"]
        if (
            row["task"] not in tasks
            or row["provider"] != "hf-endpoint"
            or any(
                row[k] != cell[k] for k in ("harness", "model", "benchmark", "effort")
            )
        ):
            raise ValueError("Wrong task or provider panel")
        if row["verdict"] == "infra-excluded" and not row["attempt"]:
            infra += 1
            continue
        if key in seen or row["verdict"] not in SCORED:
            raise ValueError("Unknown or duplicate verdict")
        seen.add(key)
        passed += row["verdict"] == "pass"
    board = cell["board"]
    if seen != expected or (len(seen), passed, infra) != (
        board["n_scored"],
        board["n_pass"],
        board["n_infra"],
    ):
        raise ValueError("Task coverage or verdicts differ from the Hub")


def aggregate(index, tables):
    from random20.deep_swe_usage import BENCH, MODEL, local_data

    tasks = ordered_tasks()
    cells = {
        c["harness"]: c
        for c in index["cells"]
        if (c["model"], c["benchmark"], c["effort"]) == (MODEL, BENCH, "high")
    }
    if (
        index["release"] != "0.1.20"
        or len(cells) != 25
        or cells.keys() != tables.keys()
    ):
        raise ValueError("Unexpected release or missing harness")
    passed, first, champions, infra = Counter(), Counter(), Counter(), Counter()
    for name, rows in tables.items():
        validate(rows, cells[name], tasks)
        solved = set()
        for row in rows:
            task = row["task"]
            if row["verdict"] == "pass":
                solved.add(task)
                passed[task] += 1
                first[task] += row["attempt"] == "1"
            elif row["verdict"] == "infra-excluded":
                infra[task] += 1
        champions.update(solved)
    diagnostic, series = local_data(PANEL)
    with (PANEL / "schedule.csv").open(encoding="utf-8") as stream:
        slots = {r["slot"]: r["task"] for r in csv.DictReader(stream)}
    if diagnostic != [slots[k] for k in DIAGNOSTICS]:
        raise ValueError("Diagnostic cohort changed")
    out = io.StringIO()
    for i, (task, cohort) in enumerate(tasks.items()):
        rec = {
            "task": task,
            "cohort": cohort,
            "diagnostic": int(task in diagnostic),
            "hub_pass": passed[task],
            "hub_scored": 75,
            "hub_infra": infra[task],
            "hub_harnesses_with_pass": champions[task],
            "hub_pass_first_attempt": first[task],
        }
        for key, records in series.items():
            status = Counter(r["status"] for r in records if slots[r["slot"]] == task)
            if set(status) - SCORED - {"infra"}:
                raise ValueError("Unrecognized Bird verdict")
            rec[key + "_pass"] = status["pass"] if status else ""
            rec[key + "_scored"] = status["pass"] + status["fail"] if status else ""
            rec[key + "_infra"] = status["infra"] if status else ""
        if i == 0:
            w = csv.DictWriter(out, fieldnames=list(rec), lineterminator="\n")
            w.writeheader()
        w.writerow(rec)
    return out.getvalue()


def download():
    from compare_hlb import checked_read

    from random20.deep_swe_usage import BENCH, MODEL, table
    from random20.turns77 import DIGEST20, VERSION20

    index = json.loads(checked_read(VERSION20, DIGEST20, 1_000_000))
    tables = {}
    for c in index["cells"]:
        if (c["model"], c["benchmark"], c["effort"]) != (MODEL, BENCH, "high"):
            continue
        path = c["path"] + "trials.csv"
        meta = index["files"][path]
        raw = checked_read(path, meta["sha256"], 250_000)
        if len(raw) != meta["bytes"]:
            raise ValueError("Unexpected file size")
        tables[c["harness"]] = table(raw)
    return aggregate(index, tables)


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument(
        "--verify-hub",
        action="store_true",
        help="Read the pinned release index and 25 public CSVs",
    )
    path = HERE / "difficulty.csv"
    if cmd.parse_args().verify_hub and download().encode() != path.read_bytes():
        raise ValueError("Published CSV does not match the pinned release")
    with path.open(encoding="utf-8") as stream:
        records = list(csv.DictReader(stream))
    if [r["task"] for r in records] != list(ordered_tasks()):
        raise ValueError("Unexpected draw order")
    scores = [int(r["hub_pass"]) for r in records]
    print(
        "Below / at or below / all possible panels:",
        percentile(scores, 11, sum(scores[:11])),
    )

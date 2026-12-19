"""Descriptive four-task comparison with the frozen Harness Leaderboard v0.1.19.

Run *after* freezing Bird, its decisions, and the scored attempts. No agents,
graders, answer keys, or trajectories are run or fetched by this script.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
import urllib.request
from pathlib import Path

BUCKET = "https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
INDEX = "releases/v0.1.19/20261218T151346Z/index.json"
INDEX_SHA = "0e4bd31e5082709927fb2dcdc908fb1487aba0fe05b5179262ca09a04ad478b8"
BENCH = "terminal-bench-2.1"
TASKS = ("cancel-async-tasks", "constraints-scheduling", "log-summary-date-ranges", "regex-log")


def checked_read(path, checksum, cap):
    """Read a single aggregate file into bounded memory and verify its version."""
    with urllib.request.urlopen(BUCKET + path, timeout=40) as response:
        payload = response.read(cap + 1)
    if len(payload) > cap or hashlib.sha256(payload).hexdigest() != checksum:
        raise ValueError(f"{path} changed or exceeded its byte limit. No comparison made.")
    return payload


def parse_scores(rows, *, reference=False, expected=None):
    """No dropping missing tasks, cherry-picking attempts or coercing infra into failure."""
    attempts = {task: {} for task in TASKS}
    for row in rows:
        task = row["task"]
        if row.get("benchmark", BENCH) != BENCH:
            raise ValueError("Wrong benchmark")
        if expected and any(row[key] != expected[key] for key in ("model", "effort", "harness")):
            raise ValueError("Mixed HLB cells")
        if task not in TASKS:
            if reference:
                continue
            raise ValueError(f"Unregistered task: {task}")
        verdict, attempt = row["verdict"], row["attempt"]
        if reference and verdict == "infra-excluded" and not attempt:
            continue
        if verdict not in {"pass", "fail"} or attempt not in {"1", "2", "3"}:
            raise ValueError(f"Unscored or invalid record: {task} attempt {attempt}")
        if attempt in attempts[task]:
            raise ValueError(f"Duplicate record: {task} attempt {attempt}")
        attempts[task][attempt] = int(verdict == "pass")
    count = len(attempts[TASKS[0]])
    if (reference and count != 3) or count == 0:
        raise ValueError("Incomplete panel")
    required = {str(i + 1) for i in range(count)}
    if any(set(values) != required for values in attempts.values()):
        raise ValueError("All four tasks need the same consecutive, scored attempts")
    return {task: sum(scores.values()) for task, scores in attempts.items()}, count


def controls(model, effort, fetch=checked_read):
    index = json.loads(fetch(INDEX, INDEX_SHA, 1_000_000))
    cells = [c for c in index["cells"] if c["model"] == model and c["effort"] == effort
             and c["benchmark"] == BENCH]
    if len(cells) != 25 or len({c["harness"] for c in cells}) != len(cells):
        raise ValueError("Choose one of the seven nondeprecated HLB model/effort settings")
    budget = 7_000_000
    result = {}
    for cell in cells:
        name = cell["path"] + "trials.csv"
        meta = index["files"][name]
        budget -= meta["bytes"]
        if budget < 0:
            raise ValueError("Combined data budget exceeded")
        raw = fetch(name, meta["sha256"], meta["bytes"])
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        result[cell["harness"]] = parse_scores(reader, reference=True, expected=cell)
    return result


def compare(candidate, baseline):
    rows = []
    for label, (counts, n) in [("Bird", candidate), *sorted(baseline.items())]:
        rates = {task: counts[task] / n for task in TASKS}
        differences = [candidate[0][task] / candidate[1] - rates[task] for task in TASKS]
        rows.append({"harness": label, "attempts_per_task": n, "passes_by_task": counts,
                     "mean_task_rate": round(statistics.mean(rates.values()), 6),
                     "bird_minus_reference_pp": round(100 * statistics.mean(differences), 5)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path, help="Local CSV or TSV with task,attempt,verdict")
    parser.add_argument("--model", default="Qwen/Qwen4-35B-A3B-FP8", help="Reference model, including organization")
    parser.add_argument("--effort", default="high", help="Reference effort")
    parser.add_argument("--candidate", required=True, help="Exact Bird model, provider, effort, verifier and sandbox")
    parser.add_argument("--freeze", required=True, help="Frozen Bird revision or artifact digest")
    args = parser.parse_args()
    raw = args.scores.read_bytes()
    dialect = "excel-tab" if args.scores.suffix.lower() == ".tsv" else "excel"
    candidate = parse_scores(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), dialect=dialect))
    result = {
        "interpretation": "Descriptive only. Four selected tasks, no claim of official rank or superiority. "
                          "Different serving, quantization, tools, graders, budgets or attempts confound the comparison.",
        "benchmark": BENCH,
        "subset": list(TASKS),
        "reference": {"version": "0.1.19", "model": args.model, "effort": args.effort,
                      "index": BUCKET + INDEX, "sha256": INDEX_SHA},
        "candidate": {"setup": args.candidate, "freeze": args.freeze,
                      "scores_sha256": hashlib.sha256(raw).hexdigest()},
        "results": compare(candidate, controls(args.model, args.effort)),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

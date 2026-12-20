"""Tool metadata from a pinned, already evaluated panel. Descriptive only.

Run from the root with PYTHONPATH=bench:bench/campaign. Writes a CSV to stdout.
For each trajectory retain the SHA, aggregate counts and positions only. No
observations, arguments, code, natural language, or solutions are exported.
"""

import csv
import hashlib
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from random20.deep_swe_usage import local_data, references

from compare_hlb import BUCKET

PANEL = Path(__file__).resolve().parent
tasks = local_data(PANEL)[0]


def fetch(r):
    path = r["trial_path"]
    if ".." in path or not re.fullmatch(r"[-./_a-zA-Z0-9+]+/", path):
        raise ValueError("Unexpected trajectory path")
    with urllib.request.urlopen(
        BUCKET + path + "agent/trajectory.json", timeout=40
    ) as f:
        blob = f.read(16000001)
    if len(blob) > 16000000:
        raise ValueError("Trajectory too large")
    return blob


# Only public tool categories. No response bodies, source code, user messages,
# hidden test contents, thoughts, or solutions are output or retained.
GIT = re.compile(r"(?:^|[;&|\n])\s*git\s+(?:-C\s+\S+\s+)?(commit|status|diff|add)\b")
TEST = re.compile(
    r"\b(?:unittest|pytest|cargo\s+test|go\s+test|jest|vitest|mocha|node\s+--test|(?:pnpm|npm|bun|yarn|make)\s+(?:run\s+)?test)\b"
)
CHANGE = re.compile(
    r"(?:^|[;&|\n])\s*(?:sed\s+-i\b|apply_patch\b|patch\s|cat\s+>\s*[^>&])"
)
TAGS = [
    "plan",
    "view",
    "edit",
    "script",
    "suite",
    "review",
    "stage",
    "commit",
    "finish",
]


def classify(tool):
    key = str(tool.get("function_name", "")).lower()
    args = tool.get("arguments") or {}
    if not isinstance(args, dict):
        return set()
    if key in {"task_tracker", "todo_write", "todowrite", "update_plan"}:
        return {"plan"}
    if key in {"finish", "attempt_completion"}:
        return {"finish"}
    if key in {"read", "read_file", "grep", "glob", "list_files"}:
        return {"view"}
    if key in {
        "edit",
        "write",
        "search_replace",
        "write_file",
        "apply_patch",
        "multiedit",
    }:
        return {"edit"}
    if key == "file_editor":
        return (
            {"view"}
            if args.get("command") == "view"
            else (
                {"edit"}
                if args.get("command") in ("str_replace", "insert", "create", "write")
                else set()
            )
        )
    if key not in {"terminal", "bash", "run_terminal_command", "shell"}:
        return set()
    cmd = args.get("command", "")
    if not isinstance(cmd, str):
        return set()
    tags = set()
    if re.search(
        r"(?:^|[;&|\n])\s*(?:grep|rg|cat|sed\s+-n|nl|head|tail|ls|find|wc)\b", cmd
    ):
        tags.add("view")
    if re.search(r"(?:^|[;&|\n])\s*(?:python3?|node|bash)\b", cmd):
        tags.add("script")
    if CHANGE.search(cmd):
        tags.add("edit")
    if TEST.search(cmd):
        tags.add("suite")
    for item in GIT.findall(cmd):
        tags.add(
            "review"
            if item in ("status", "diff")
            else "stage"
            if item == "add"
            else item
        )
    return tags


def summarize(r):
    row = {k: r[k] for k in ("harness", "task", "attempt", "verdict", "calls")}
    for attempt in range(2):
        try:
            blob = fetch(r)
            steps = json.loads(blob)["steps"]
            if not isinstance(steps, list):
                raise TypeError("expected a list of steps")
            break
        except (OSError, ValueError, TypeError, KeyError) as e:
            if attempt:
                return {**row, "status": type(e).__name__}
            time.sleep(2)
    bursts = []
    for step in steps:
        if step.get("tool_calls"):
            bursts.append([classify(c) for c in step["tool_calls"]])
    if not bursts:
        return {**row, "status": "empty"}
    row.update(
        status="ok",
        file_sha256=hashlib.sha256(blob).hexdigest(),
        turns=len(bursts),
        actions=sum(map(len, bursts)),
        batches=sum(len(b) > 1 for b in bursts),
    )
    # A view signature is descriptive only. Even a shell line containing
    # a read may have side effects. Never use these labels for permissions.
    row["view_groups"] = sum(
        len(b) > 1 and all(tags == {"view"} for tags in b) for b in bursts
    )
    row["mixed_groups"] = sum(
        len(b) > 1 and any("edit" in tags or "commit" in tags for tags in b)
        for b in bursts
    )
    row["plan_early"] = int(any("plan" in t for b in bursts[:10] for t in b))
    for k in TAGS:
        hits = [i for i, b in enumerate(bursts, 1) if any(k in tags for tags in b)]
        row[k] = len(hits)
        row["first_" + k] = min(hits, default=0)
        row["last_" + k] = max(hits, default=0)
    return row


if __name__ == "__main__":
    selected = [
        r["task"]
        for r in csv.DictReader((PANEL / "schedule.csv").open())
        if r["benchmark"] == "deep-swe" and r["attempt"] == "1"
    ]
    if not len(set(selected)) == len(selected) == 11:
        raise ValueError("Unexpected DeepSWE sample")
    refs = list(references())
    rows = [
        table[task, str(n)]
        for n in range(1, 4)
        for task in tasks + [x for x in selected if x not in tasks]
        for _, table, _, _ in refs
    ]
    cols = [
        "harness",
        "task",
        "attempt",
        "verdict",
        "calls",
        "status",
        "file_sha256",
        "turns",
        "actions",
        "batches",
        "view_groups",
        "mixed_groups",
        "plan_early",
    ] + [p + k for k in TAGS for p in ("", "first_", "last_")]
    writer = csv.DictWriter(sys.stdout, fieldnames=cols, lineterminator="\n")
    writer.writeheader()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for record in pool.map(summarize, rows):
            writer.writerow(record)
            sys.stdout.flush()

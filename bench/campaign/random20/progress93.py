"""Requested work and exact repeats on 45 public DeepSWE traces.

Run from the root with PYTHONPATH=bench:bench/campaign. Writes CSV to stdout.
--verify compares that CSV to progress93.csv, including the 45 trace digests.
--summary summarizes the stored CSV offline.

One observation is one ATIF tool call, not a model turn, a file or a shell
subcommand. Positions start at one. Zero means no recognized request.
For direct edits and commits we reuse profile92. "First change" also counts
a narrow set of obvious shell writes. Recognition is lexical, not proof.

Dedicated inspection covers file reads and searches. Shell inspection means a
call containing a known read or search command, excluding calls with a detected
test, explicit change or Git operation. Unknown commands, scripts and session
polls need not be reads. An edit, a different directory or a background process
may change the meaning of repeated arguments. For that reason we also count
identical requests within uninterrupted sequences of inspection calls. Only
aggregate counts and the digest of each *public trace* are written.
"""

import csv
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import median
import sys

from random20.action_profile import fetch
if __package__:
    from . import profile92 as profile
else:
    import profile92 as profile


HERE = Path(__file__).parent
NATIVE_READ = {"read_file", "read_files", "read", "grep", "grep_files", "glob", "list_files", "search_codebase"}
NATIVE_EDIT = {"edit", "editor", "edit_file", "write_file", "write", "apply_patch"}
PREFIX = r"(?:^|[;&|\n])\s*(?:\w+=\S+\s+)*"
READ = re.compile(PREFIX + r"(?:rg|grep|egrep|fgrep|cat|sed|nl|awk|head|tail|ls|find|wc|tree|more|less|bat)\b")
WRITE = re.compile(
    PREFIX + r"(?:apply_patch\b|patch\b|sed\s+-\w*i\w*\b|"
    r"(?:cat|printf|echo)\b[^;&|\n]*?(?<![02])>{1,2}\s*(?![&\s]|/dev/null))"
)
FIELDS = (
    "harness", "task", "attempt", "verdict", "sha", "calls", "first_edit",
    "first_change", "first_test", "first_commit", "last_commit", "later",
    "reads", "dedicated", "shell", "before_change", "before_change_shell",
    "before_change_dedicated", "repeated", "repeated_shell", "repeated_dedicated",
    "repeated_in_streak", "adjacent", "longest_streak", "unclassified_shell",
    "git_shell", "suite_shell", "change_shell",
)


def classify(call):
    tool = call.get("function_name", "").lower()
    if tool in NATIVE_READ:
        return "dedicated"
    if tool in NATIVE_EDIT:
        return "change"
    if tool not in ("shell", "run_commands"):
        return "other"
    commands = profile.commands(call)
    if any(WRITE.search(cmd) for cmd in commands):
        return "change_shell"
    if any(profile.GIT.search(cmd) for cmd in commands):
        return "git_shell"
    if any(profile.SUITE.search(cmd) for cmd in commands):
        return "suite_shell"
    if any(READ.search(cmd) for cmd in commands):
        return "shell"
    return "unclassified_shell"


def inspect(r, blob):
    original = dict(zip(profile.FIELDS, profile.inspect(r, blob), strict=True))
    for k in profile.FIELDS:
        if str(original[k]) != r[k]:
            raise ValueError(f"public reference changed in {k}")
    row = {k: original.get(k, 0) for k in FIELDS}
    seen, streak = set(), set()
    index, length, previous = 0, 0, None
    for step in json.loads(blob)["steps"]:
        for call in step.get("tool_calls") or []:
            index += 1
            kind = classify(call)
            if kind in row:
                row[kind] += 1
            if kind in ("change", "change_shell"):
                row["first_change"] = row["first_change"] or index
            if kind not in ("shell", "dedicated"):
                length, previous = 0, None
                streak.clear()
                continue
            row["reads"] += 1
            if not row["first_change"]:
                row["before_change"] += 1
                row["before_change_" + kind] += 1
            # Keep only an ephemeral key for equality, never a record of the call.
            raw = json.dumps([call["function_name"], call.get("arguments")], sort_keys=True)
            key = hashlib.sha256(raw.encode()).digest()
            if key in seen:
                row["repeated"] += 1
                row["repeated_" + kind] += 1
            row["repeated_in_streak"] += int(key in streak)
            row["adjacent"] += int(key == previous)
            length += 1
            row["longest_streak"] = max(length, row["longest_streak"])
            previous = key
            seen.add(key)
            streak.add(key)
    return row


def report():
    with (HERE / "profile92.csv").open(encoding="utf-8") as fp:
        rows = list(csv.DictReader(fp))
    labels = ("harness", "task", "attempt", "verdict")
    source = profile.release_rows()
    if [[r[k] for k in labels] for r in rows] != [[r[k] for k in labels] for r in source]:
        raise ValueError("unexpected control slots")
    result = io.StringIO()
    writer = csv.DictWriter(result, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for r, ref in zip(rows, source, strict=True):
        writer.writerow(inspect(r, fetch(ref)))
    return result.getvalue()


def summary():
    with (HERE / "progress93.csv").open(encoding="utf-8") as fp:
        rows = list(csv.DictReader(fp))
    for name in (*profile.HARNESS, "all", "pass", "fail"):
        group = [r for r in rows if name in ("all", r["harness"], r["verdict"])]
        medians = {}
        for k in ("calls", "first_edit", "first_change", "first_test", "first_commit",
                  "last_commit", "longest_streak"):
            vals = [int(r[k]) for r in group if int(r[k]) > 0]
            medians[k] = (median(vals), len(vals)) if vals else (None, 0)
        totals = {k: sum(int(r[k]) for r in group) for k in FIELDS[FIELDS.index("reads"):]
                  if k != "longest_streak"}
        print(name, len(group), medians, totals)


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        if report().encode() != (HERE / "progress93.csv").read_bytes():
            raise SystemExit("public control profile changed")
        print("Verified 45 public trajectories.")
    elif sys.argv[1:] == ["--summary"]:
        summary()
    elif len(sys.argv) == 1:
        sys.stdout.write(report())
    else:
        raise SystemExit("usage: progress93.py [--verify|--summary]")

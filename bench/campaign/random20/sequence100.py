"""Public action sequences on a fixed DeepSWE sample. No trajectory text is exported.

Run at the repo root with PYTHONPATH=bench:bench/campaign. Only tool names
and structural indicators are inspected. Lexical signals do not authorize actions.
"""

import collections
import concurrent.futures as cf
import csv
import hashlib
import json
import re
import sys
import time

from random20 import controls79 as hub, action_profile as ap, audit99 as audit

TASKS = {name: slot for slot, name in audit.SLOTS.items()}


def sources():
    index = json.loads(hub.checked_read(hub.INDEX, hub.INDEX_SHA, 1000000))
    cells = sorted(
        [
            c
            for c in index["cells"]
            if c["benchmark"] == "deep-swe"
            and c["model"] == hub.MODEL
            and c["effort"] == "high"
        ],
        key=lambda c: (-c["board"]["n_pass"], c["harness"]),
    )
    hub.require(
        len(cells) == 25 and all(c["board"]["n_scored"] == 324 for c in cells),
        "public roster",
    )
    for c in cells:
        if c not in cells[:7] and c["harness"] not in ["hermes", "mini-swe-agent"]:
            continue
        p = c["path"] + "trials.csv"
        m = index["files"][p]
        hub.require(p.startswith("results/") and 0 < m["bytes"] <= 200000, "table")
        data = hub.table(hub.checked_read(p, m["sha256"], m["bytes"]))
        rows = [
            r for r in data if r["task"] in TASKS and r["attempt"] in ("1", "2", "3")
        ]
        hub.require(
            len(rows) == len({(r["task"], r["attempt"]) for r in rows}) == 33,
            "missing trials",
        )
        for r in sorted(rows, key=lambda r: (TASKS[r["task"]], int(r["attempt"]))):
            i = TASKS[r["task"]] + 20 * (int(r["attempt"]) - 1)
            hub.require(
                all(r[k] == c[k] for k in ("benchmark", "effort", "model", "harness"))
                and r["provider"] == "hf-endpoint"
                and r["verdict"] in ("pass", "fail")
                and (r["verdict"] == "pass")
                == audit.paired88.REFERENCE[r["harness"]][i],
                "mismatch",
            )
            yield r, c["board"]["n_pass"]


def tags(t):
    key = str(t.get("function_name", "")).lower()
    if key in {
        "job_output",
        "process",
        "get_command_or_subagent_output",
        "taskoutput",
        "task_output",
    }:
        return {"background"}
    if key in {"search_files", "grep_search", "list_directory", "read_many_files"}:
        return {"view"}
    if key in {"patch", "replace", "edit_file", "apply_patch", "write_to_file"}:
        return {"edit"}
    if key in {"exec", "run_shell_command"}:
        t = dict(t, function_name="bash")
    result = ap.classify(t)
    args = t.get("arguments")
    if key in {
        "exec",
        "run_shell_command",
        "shell",
        "terminal",
        "run_terminal_command",
        "bash",
    } and isinstance(args, dict):
        cmd = args.get("command")
        if isinstance(cmd, str):
            if re.search(r"(?:^|[;&|\n])\s*git(?:\s+(?:-c|-C)\s+\S+)*\s+commit\b", cmd):
                result.add("commit")
            if re.search(
                r"(?:^|[;&|\n])\s*(?:cat|tee)\s*(?:<<[^\n]*?)?\s*>{1,2}\s*[\w./]", cmd
            ):
                result.add("edit")
    return result


def describe(groups):
    hub.require(groups and all(groups), "empty actions")
    positions = collections.defaultdict(list)
    for i, batch in enumerate(groups, 1):
        for label in set.union(*batch):
            positions[label].append(i)

    def first(label):
        return min(positions[label], default=0)

    def last(label):
        return max(positions[label], default=0)

    changes, checks = positions["edit"], positions["suite"]
    after = [i for i in checks if changes and i > changes[-1]]
    # E=edit, T=suite. Count returns from a test to an edit, regardless of verdict.
    previous = None
    cycles = 0
    for i in sorted(set(changes) | set(checks)):
        if i in changes and i in checks:
            previous = None
            continue
        if i in changes and previous == "test":
            cycles += 1
        previous = "test" if i in checks else "edit"
    return dict(
        turns=len(groups),
        actions=sum(map(len, groups)),
        batches=sum(len(b) > 1 for b in groups),
        read_batches=sum(len(b) > 1 and all(a == {"view"} for a in b) for b in groups),
        edit_batches=sum(len(b) > 1 and any("edit" in a for a in b) for b in groups),
        edits_only_batches=sum(
            len(b) > 1 and all(a == {"edit"} for a in b) for b in groups
        ),
        plans=len(positions["plan"]),
        background=len(positions["background"]),
        edits=len(changes),
        first_edit=first("edit"),
        last_edit=last("edit"),
        tests=len(checks),
        first_test=first("suite"),
        last_test=last("suite"),
        checks_after_edit=len(after),
        test_to_edit=cycles,
        first_stage=first("stage"),
        last_commit=last("commit"),
        last_review=last("review"),
        commit_after_check=int(bool(after) and last("commit") > after[0]),
    )


def pair_counts(groups):
    counts = dict(same_file=0, distinct_files=0, explicit_pairs=0, edit_groups=0)
    for group in groups:
        if not 2 <= len(group) <= 3:
            continue
        paths = []
        for t in group:
            key = str(t.get("function_name", "")).lower()
            a = t.get("arguments") or {}
            if not isinstance(a, dict):
                break
            if key not in {"edit", "search_replace", "patch"} and not (
                key == "file_editor" and a.get("command") == "str_replace"
            ):
                break
            path = a.get("file_path") or a.get("path")
            if not isinstance(path, str) or not path:
                break
            paths.append(path)
        if len(paths) == len(group):
            counts["edit_groups"] += 1
            if len(paths) == 2:
                counts["explicit_pairs"] += 1
                counts["same_file" if paths[0] == paths[1] else "distinct_files"] += 1
    return counts


def go_counts(groups):
    counts = dict(go_run=0, go_test=0, go_build=0, go_list=0, focus=0)
    for group in groups:
        for tool in group:
            if str(tool.get("function_name", "")).lower() not in {
                "exec",
                "terminal",
                "run_terminal_command",
                "shell",
                "bash",
                "run_shell_command",
            }:
                continue
            args = tool.get("arguments")
            if not isinstance(args, dict) or not isinstance(args.get("command"), str):
                continue
            cmd = args["command"]
            for verb in ("run", "test", "build", "list"):
                if re.search(r"\bgo\s+" + verb + r"\b", cmd):
                    counts["go_" + verb] += 1
            if re.search(r"\bgo\s+test\b[^\n;|]*\s-run(?:\s|=)", cmd):
                counts["focus"] += 1
    return counts


def extract(item):
    r, n = item
    for attempt in range(3):
        try:
            blob = ap.fetch(r)
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    steps = json.loads(blob)["steps"]
    seq = [[tags(t) for t in s["tool_calls"]] for s in steps if s.get("tool_calls")]
    return dict(
        harness=r["harness"],
        version=r["harness_version"],
        full_pass=n,
        slot=TASKS[r["task"]],
        attempt=int(r["attempt"]),
        verdict=r["verdict"],
        calls=int(r["calls"]),
        sha256=hashlib.sha256(blob).hexdigest(),
        **describe(seq),
        **pair_counts(s["tool_calls"] for s in steps if s.get("tool_calls")),
        **go_counts(s["tool_calls"] for s in steps if s.get("tool_calls")),
    )


def write():
    rows = list(sources())
    hub.require(len(rows) == 297, "comparison")
    writer = None
    with cf.ThreadPoolExecutor(5) as pool:
        for record in pool.map(extract, rows):
            if writer is None:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=list(record), lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(record)
            sys.stdout.flush()


if __name__ == "__main__":
    write()

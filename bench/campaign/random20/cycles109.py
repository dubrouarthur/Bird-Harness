"""Compare public command patterns without retaining code, outputs, arguments or thoughts.
Run from the root with PYTHONPATH=bench:bench/campaign. Only the matching SHA is accepted.
An edit is a detected editing tool call, not necessarily a change to the working tree.
"""
import csv
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from random20 import sequence100 as seq, phases100


def measure(steps):
    tests, longest, identical, selectors, broad, edits_after_tests = 0, 0, 0, 0, 0, 0
    burst = 0
    seen = set()
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        if any("edit" in seq.tags(t) for t in tools):
            # Mixed turns have no clear execution order.
            edits_after_tests += int(bool(burst))
            burst = 0
            seen.clear()
            continue
        for t in tools:
            tags = seq.tags(t)
            if "suite" not in tags:
                continue
            args = t.get("arguments") or {}
            cmd = args.get("command", "")
            if not isinstance(cmd, str) or not cmd.strip():
                continue
            key = json.dumps([t.get("function_name"), args], sort_keys=True)
            identical += int(key in seen)
            seen.add(key)
            tests += 1
            burst += 1
            longest = max(longest, burst)
            if seq.go_counts([[t]])["go_test"]:
                if re.search(r"\bgo\s+test\b[^\n;|]*\s-run(?:\s|=)", cmd):
                    selectors += 1
                else:
                    broad += 1
    return dict(test_commands=tests, longest_between_edits=longest,
                repeated_between_edits=identical, after_last_edit=burst,
                edit_returns=edits_after_tests, go_run_selector=selectors, go_no_run_selector=broad)


def extract(item):
    trial, known = item
    for attempt in range(3):
        try:
            blob = seq.ap.fetch(trial)
            break
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if hashlib.sha256(blob).hexdigest() != known["sha256"]:
        raise ValueError("trajectory changed")
    summary = measure(json.loads(blob)["steps"])
    return {k: known[k] for k in ("harness", "slot", "attempt", "verdict", "sha256")} | summary


def main():
    lookup = {(r["harness"], int(r["slot"]), int(r["attempt"])): r for r in phases100.read()}
    inputs = []
    for r, _ in seq.sources():
        key = (r["harness"], seq.TASKS[r["task"]], int(r["attempt"]))
        inputs.append((r, lookup.pop(key)))
    if lookup or len(inputs) != 297:
        raise ValueError("incomplete panel")
    with ThreadPoolExecutor(5) as pool:
        writer = None
        for rec in pool.map(extract, inputs):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=list(rec), lineterminator="\n")
                writer.writeheader()
            writer.writerow(rec)


if __name__ == "__main__":
    main()

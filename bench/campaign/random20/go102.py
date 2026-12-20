"""Classify public Go observations without exporting commands, paths, output or model text."""

import concurrent.futures as cf
import csv
import hashlib
import json
import re
import sys
import time

from random20 import sequence100 as seq, phases100 as panel

VIEW = re.compile(r"\b(?:rg|git grep|grep|cat|sed -n|awk|head|tail|ls|find|wc|nl)\b")
DISPLAY = re.compile(
    r"(?P<base>go test(?: [a-zA-Z0-9_./:=,+-]+)*)(?: 2>&1)?[ \t]*\|[ \t]*(?:head|tail)"
    r"(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?"
)
FOCUS = re.compile(r"\bgo\s+test\b[^\n;|]*\s-run(?:\s|=)")
FAIL = re.compile(
    r"(?:^|\n)[ \t]*(?:--- FAIL:|FAIL(?:[ \t]|\r?\n|$)|# \S+ \[\S+\.test\])"
)
OK = re.compile(r"(?:^|\n)[ \t]*ok[ \t]+\S+[ \t]+(?:[0-9.]+s|\(cached\))")
ESC = re.compile(r"\x1b\[[0-9;]*m")


def observations(steps):
    edits = []
    tests = []
    turn = 0
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        turn += 1
        if any("edit" in seq.tags(t) for t in tools):
            edits.append(turn)
        outputs = (step.get("observation") or {}).get("results") or []
        for t in tools:
            if not seq.go_counts([[t]])["go_test"]:
                continue
            command = t["arguments"]["command"]
            # Link by id, never by order. Ambiguous results give no evidence.
            match = [
                r
                for r in outputs
                if t.get("tool_call_id")
                and r.get("source_call_id") == t["tool_call_id"]
            ]
            text = match[0].get("content") if len(match) == 1 else None
            linked = isinstance(text, str)
            clean = ESC.sub("", text) if linked else ""
            signal = (
                "fail"
                if FAIL.search(clean)
                else "ok" if OK.search(clean) else "unknown"
            )
            # Exact command text, with the explicit directory if present. Never emit this key.
            key = (
                command,
                tuple(
                    t["arguments"].get(k)
                    for k in ("cwd", "workdir", "directory", "working_directory")
                ),
            )
            tests.append(
                (turn, int(bool(FOCUS.search(command))), int(linked), signal, key)
            )
    for pos, (n, focus, linked, signal, key) in enumerate(tests):
        edit = next((e for e in edits if e > n), 0)
        after = [item for item in tests[pos + 1 :] if edit and item[0] > edit]
        yield dict(
            turn=n,
            focused=focus,
            prefix_cd=int(bool(re.search(r"\bcd\s", key[0]))),
            has_redirect=int("2>&1" in key[0]),
            tail=int(bool(re.search(r"\|\s*tail\b", key[0]))),
            head=int(bool(re.search(r"\|\s*head\b", key[0]))),
            has_view_word=int(bool(VIEW.search(key[0]))),
            has_pipe=int("|" in key[0]),
            simple_tail=int(
                len(key[0].strip()) <= 512 and bool(DISPLAY.fullmatch(key[0].strip()))
            ),
            output_filter=int(
                bool(re.search(r"\|[ \t]*(?:head|tail|grep|sed|awk)\b", key[0]))
            ),
            linked=linked,
            signal=signal,
            next_edit=edit,
            next_test_after_edit=after[0][0] if after else 0,
            later_ok_after_edit=int(any(t[3] == "ok" for t in after)),
            repeated=int(any(t[4] == key for t in tests[:pos])),
            same_after_edit=int(any(t[4] == key for t in after)),
            same_ok_after_edit=int(any(t[4] == key and t[3] == "ok" for t in after)),
        )


def extract(item, inspect_steps=None):
    r, expected = item
    for attempt in range(3):
        try:
            blob = seq.ap.fetch(r)
            break
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if hashlib.sha256(blob).hexdigest() != expected["sha256"]:
        raise ValueError("trajectory changed")
    steps = json.loads(blob)["steps"]
    if inspect_steps is not None:
        inspect_steps(steps)
    result = list(observations(steps))
    if len(result) != int(expected["go_test"]):
        raise ValueError("test count changed")
    return expected, result


def main():
    lookup = {
        (r["harness"], int(r["attempt"])): r for r in panel.read() if r["slot"] == "19"
    }
    inputs = [
        (r, lookup[r["harness"], int(r["attempt"])])
        for r, _ in seq.sources()
        if seq.TASKS[r["task"]] == 19
    ]
    if len(inputs) != 27:
        raise ValueError("incomplete")
    with cf.ThreadPoolExecutor(5) as pool:
        writer = None
        for row, observations in pool.map(extract, inputs):
            for i, rec in enumerate(observations, 1):
                report = dict(
                    harness=row["harness"], attempt=row["attempt"], test=i, **rec
                )
                if writer is None:
                    writer = csv.DictWriter(
                        sys.stdout, fieldnames=list(report), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(report)


if __name__ == "__main__":
    main()

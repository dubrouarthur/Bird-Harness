"""Public command shapes, never executed. Use the same detectors as the H120 host."""

import csv
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from random20 import events121 as e
from random20.study121 import load

GO = re.compile(r"\bgo\s+test\b")
FOCUS = re.compile(r"\bgo\s+test\b[^\n;|]*\s-run(?:\s|=)")
EXACT = re.compile(
    r"go test -v -run[ =](Test[A-Za-z0-9_]{1,120})(?: \./[A-Za-z0-9_/-]+)?"
)
DISPLAY = re.compile(
    r"(?P<base>go test(?: [a-zA-Z0-9_./:=,+-]+)*)(?: 2>&1)?[ \t]*\|[ \t]*(?:head|tail)(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?"
)
VERBOSE = re.compile(
    r"go test(?: -(?:race|count=1))* -v(?: -(?:race|count=1))*(?: [\w.][\w./-]*)*"
)
FIELDS = (
    "n_go",
    "focus",
    "piped",
    "display",
    "exact",
    "verbose",
    "replayed",
    "no_test",
    "cached",
    "failed",
    "ok_footer",
    "other",
    "unknown",
    "early",
    "final",
    "broad_after_focus",
    "build",
    "go_test_file_edits",
)


# Literal Go subset of the H122 worker's checked-tail grammar. A candidate,
# never a claim about the target shell, captured output or pass status.
TAIL = re.compile(
    r"(?:cd [A-Za-z0-9_./-]{1,255} && )?go test"
    r"(?:[ \t]+(?:[A-Za-z0-9_./:=,+@%-]+|'[A-Za-z0-9_./:=,+@%|^$() -]+'))*"
    r"(?:[ \t]+2>&1)?[ \t]*\|[ \t]*tail(?:[ \t]+-(?:n[ \t]*)?[1-9][0-9]{0,4})?[ \t]*"
)
FIELDS += (
    "tail_possible",
    "has_tail",
    "has_head",
    "has_filter",
    "has_dir",
    "json_flag",
    "zero_cache",
    "combined",
    "single_suite",
    "parallel_case",
    "go_file",
    "multi_package",
    "cmdlines",
)


def count(steps):
    c = Counter()
    seen = set()
    changed = False
    for step in steps:
        tools = step.get("tool_calls") or []
        tags = [e.classify(t) for t in tools]
        results = (step.get("observation") or {}).get("results") or []
        mapped = {r["source_call_id"]: r for r in results if r.get("source_call_id")}
        mixed = any("edit" in a for a, _ in tags)
        if mixed:
            changed = True
            c["final"] = 0
        for t, (a, cmd) in zip(tools, tags, strict=True):
            if (
                "edit" in a
                and isinstance(t.get("arguments"), dict)
                and any(
                    str(v).endswith("_test.go")
                    for k, v in t["arguments"].items()
                    if k in ("path", "file_path", "target_file")
                )
            ):
                c["go_test_file_edits"] += 1
            if re.search(r"\bgo\s+(?:build|run)\b", cmd):
                c["build"] += 1
            if not GO.search(cmd):
                continue
            c["n_go"] += 1
            c["early"] += not changed
            c["final"] += changed and not mixed
            c["tail_possible"] += bool(len(cmd) <= 1024 and TAIL.fullmatch(cmd))
            c["has_tail"] += bool(re.search(r"\|\s*tail\b", cmd))
            c["has_head"] += bool(re.search(r"\|\s*head\b", cmd))
            c["has_filter"] += bool(re.search(r"\|\s*(?:grep|rg|awk|sed)\b", cmd))
            c["has_dir"] += bool(re.search(r"\bcd\s", cmd))
            c["json_flag"] += bool(re.search(r"\s-json\b", cmd))
            c["zero_cache"] += bool(re.search(r"\s-count(?:=| )1\b", cmd))
            c["combined"] += bool(re.search(r"(?:;|\n|&&|\|\|)", cmd))
            c["single_suite"] += len(GO.findall(cmd)) == 1
            c["parallel_case"] += bool(re.search(r"\s-(?:p|parallel)\b", cmd))
            c["go_file"] += bool(re.search(r"\.go(?:$|\s)", cmd))
            c["multi_package"] += "/..." in cmd
            c["cmdlines"] += cmd.count("\n") + 1
            c["piped"] += "|" in cmd
            c["display"] += bool(DISPLAY.fullmatch(cmd))
            c["exact"] += bool(EXACT.fullmatch(cmd))
            c["verbose"] += bool(VERBOSE.fullmatch(cmd))
            c["replayed"] += cmd in seen
            seen.add(cmd)
            if FOCUS.search(cmd):
                c["focus"] += 1
            elif c["focus"]:
                c["broad_after_focus"] = 1
            match = mapped.get(t.get("tool_call_id"))
            if (
                not match
                and len(tools) == len(results) == 1
                and not results[0].get("source_call_id")
            ):
                match = results[0]
            text = (match or {}).get("content")
            if not isinstance(text, str) or not text:
                c["unknown"] += 1
                continue
            c["cached"] += "(cached)" in text
            c["no_test"] += bool(re.search(r"\[no tests? (?:to run|files)\]", text))
            if re.search(r"(?m)^(?:--- FAIL:|FAIL(?:\s|$)|panic:)", text):
                c["failed"] += 1
            elif re.search(r"(?m)^ok\s+\S+\s+\d+(?:\.\d+)?s", text):
                c["ok_footer"] += 1
            else:
                c["other"] += 1
    return {k: c[k] for k in FIELDS}


def profile(pair):
    digest, trial = pair
    for i in range(3):
        try:
            raw = e.a.fetch(trial)
            break
        except (ValueError, OSError, TimeoutError):
            if i == 2:
                raise
            time.sleep(i + 1)
    if e.HASH(raw) != digest:
        raise ValueError("unmatched digest")
    return dict(sha256=digest, **count(json.loads(raw)["steps"]))


if __name__ == "__main__":
    table = {(r["harness"], r["slot"], r["attempt"]): r["sha256"] for r in load()}
    selected = [
        (table[t["harness"], i, int(t["attempt"])], t)
        for i, t in e.rows()
        if i in (14, 19)
    ]
    if len(selected) != 72:
        raise ValueError("incomplete")
    out = csv.DictWriter(
        sys.stdout, fieldnames=["sha256", *FIELDS], lineterminator="\n"
    )
    out.writeheader()
    with ThreadPoolExecutor(5) as pool:
        out.writerows(pool.map(profile, selected))

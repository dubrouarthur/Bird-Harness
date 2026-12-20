"""Sensitivity analysis on the same public DeepSWE bytes. Never export commands or observations."""

import csv
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from random20 import events121 as e
from random20.study121 import load

# Only classify *indications*. No hidden grader is consulted by this counter.
SUITE = re.compile(
    r"(?m)(?:^|[;&|\n])\s*(?:(?:timeout +[0-9]+[sm]?|uv run|npx|env|\w+=\S+|python[3]? -m)\s+)*(pytest|unittest|cargo\s+test|go\s+test|jest|vitest|mocha|node\s+--test|(?:pnpm|npm|bun|yarn|make)\s+(?:run\s+)?test)\b([^|;&\n]{0,512})"
)
FAILED = re.compile(
    r"(?im)(?:^--- FAIL:|^FAIL(?:\s|\t)|\b[1-9]\d* (?:failed|failures?|errors?)\b|^FAILED\s|^AssertionError\b|^test result: FAILED|^❯ .* failed|^× )"
)
OK = re.compile(
    r"(?im)(?:\b[1-9]\d* passed\b|^ok\s+\S+|^PASS\s|^test result: ok|^OK\s*$|^Tests:.*\d+ passed|[1-9]\d* tests? passed)"
)
ASSERTION = re.compile(
    r"(?m)(?:^\s*(?:assert\s|assert\.\w+\s*\(|expect\(|\w+\.(?:assert\w*|Equal\w*|Fatalf?|Errorf?)\()|\b(?:it|test|describe)\s*\(|def test_|func Test[A-Z]|\bpytest.raises\()"
)
FIELDS = [
    "suite_actions",
    "scopes",
    "with_result",
    "failures",
    "greens",
    "ambiguous",
    "before_red",
    "changed_after_red",
    "green_after_edit",
    "green_after_last",
    "local_failed_last",
    "recovered_scope",
    "authored_case",
    "assertions_after_edit",
    "authored_early",
]


def measure(steps):
    counter, scopes, red = Counter(), set(), {}
    state = 0
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        obs = (step.get("observation") or {}).get("results") or []
        mapping = {o["source_call_id"]: o for o in obs if o.get("source_call_id")}
        events = [e.classify(t) for t in tools]
        if any("edit" in tags for tags, _ in events):
            if red:
                counter["changed_after_red"] = 1
            state += 1
            counter["green_after_last"] = counter["local_failed_last"] = 0
            for t, (tags, cmd) in zip(tools, events, strict=True):
                if "edit" not in tags:
                    continue
                args = t.get("arguments") or {}
                payload = (
                    [cmd]
                    if cmd
                    else [
                        args.get(k)
                        for k in (
                            "content",
                            "file_text",
                            "new_str",
                            "new_string",
                            "new_text",
                            "newString",
                            "replacement",
                            "text",
                            "patch",
                            "diff",
                            "input",
                        )
                    ]
                )
                if any(isinstance(v, str) and ASSERTION.search(v) for v in payload):
                    counter["authored_case"] += 1
                    if state <= 2:
                        counter["authored_early"] = 1
            continue
        for t, (_, cmd) in zip(tools, events, strict=True):
            if state and ASSERTION.search(cmd):
                counter["assertions_after_edit"] += 1
            matches = SUITE.findall(cmd)
            if len(matches) != 1:
                continue
            scope = e.HASH(" ".join(matches[0]).strip().encode())
            counter["suite_actions"] += 1
            scopes.add(scope)
            o = mapping.get(t.get("tool_call_id"))
            if (
                not o
                and len(tools) == len(obs) == 1
                and not obs[0].get("source_call_id")
            ):
                o = obs[0]
            text = (o or {}).get("content")
            if not isinstance(text, str) or not text:
                continue
            counter["with_result"] += 1
            good, bad = bool(OK.search(text)), bool(FAILED.search(text))
            if bad:
                counter["failures"] += 1
                red[scope] = state
                if state:
                    counter["local_failed_last"] = 1
                else:
                    counter["before_red"] = 1
            elif good:
                counter["greens"] += 1
                if state:
                    counter["green_after_edit"] = counter["green_after_last"] = 1
                if scope in red and red[scope] < state:
                    counter["recovered_scope"] = 1
            else:
                counter["ambiguous"] += 1
    counter["scopes"] = len(scopes)
    return {k: counter[k] for k in FIELDS}


def profile(pair):
    digest, trial = pair
    for i in range(3):
        try:
            raw = e.a.fetch(trial)
            break
        except (ValueError, OSError, TimeoutError):
            if i == 2:
                raise
            time.sleep(2**i)
    if e.HASH(raw) != digest:
        raise ValueError("unmatched digest")
    return dict(sha256=digest, **measure(json.loads(raw)["steps"]))


if __name__ == "__main__":
    table = {(r["harness"], r["slot"], r["attempt"]): r["sha256"] for r in load()}
    selected = [
        (table[t["harness"], i, int(t["attempt"])], t)
        for i, t in e.rows()
        if t["benchmark"] == "deep-swe"
    ]
    if len(selected) != 396:
        raise ValueError("incomplete")
    out = csv.DictWriter(
        sys.stdout, fieldnames=["sha256", *FIELDS], lineterminator="\n"
    )
    out.writeheader()
    with ThreadPoolExecutor(5) as pool:
        out.writerows(pool.map(profile, selected))

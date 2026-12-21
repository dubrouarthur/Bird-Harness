"""Aggregate observable action sequences, never command text or model output."""

import csv
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from random20 import events121 as events
from random20 import study121

_DIRECT_MODULE = re.compile(
    r"(?:(?:python3? -m )?(?:pytest|unittest)(?: -[qv])? "
    r"(?P<py>(?:[A-Za-z_]\w*/)*(?:test_\w+|\w+_test)\.py)"
    r"|node --test (?P<js>(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.(?:spec|test)\.[cm]?js))",
    re.ASCII,
)

FIELDS = [
    "edited",
    "committed",
    "commands",
    "distinct",
    "suite",
    "review",
    "grouped",
    "review_after_suite",
    "longest",
    "longest_distinct",
    "max_repeat",
    "eight_unbroken",
    "eight_unique",
    "modules",
    "module_peak",
    "suite_peak",
]


def measure(steps):
    # The final edit and first later commit are exclusive boundaries. Do not
    # infer ordering inside groups. A terminal command can contain many actions.
    spans = []
    tail, counts, previous = None, 0, None
    longest_repeat = 0
    tagged = False
    for step in steps:
        tools = [events.classify(t) for t in (step.get("tool_calls") or [])]
        if not tools:
            continue
        if any("edit" in tags for tags, _ in tools):
            tagged = True
            tail = []
            spans.append(tail)
            counts, previous = 0, None
            continue
        if tail is None:
            continue
        if any("commit" in tags for tags, _ in tools):
            tail = None
            continue
        rows = [(tags, cmd) for tags, cmd in tools if cmd]
        if len(tools) == 1 and rows:
            cmd = rows[0][1]
            counts = counts + 1 if cmd == previous else 1
            previous = cmd
            longest_repeat = max(longest_repeat, counts)
        else:
            counts, previous = 0, None
        tail.append((rows, len(tools) > 1))

    def width(entries):
        commands = [cmd for rows, _ in entries for _, cmd in rows]
        return len(commands), len(set(commands))

    def selections(entries):
        # A lexical upper bound on this trace only. We cannot attest a successful,
        # stable foreground observation or infer Bird's exact idle count here.
        cmds = [cmd for rows, _ in entries for tags, cmd in rows if "suite" in tags]
        modules = {
            m["py"] or m["js"] for cmd in cmds if (m := _DIRECT_MODULE.fullmatch(cmd))
        }
        return len(modules), len(set(cmds))

    final = spans[-1] if spans else []
    positions = {
        tag: [
            n
            for n, (rows, _) in enumerate(final)
            if any(tag in tags for tags, _ in rows)
        ]
        for tag in ("suite", "review")
    }
    suites, reviews = positions.values()
    commands, distinct = width(final)
    longest = max((width(s)[0] for s in spans), default=0)
    longest_distinct = max((width(s)[1] for s in spans), default=0)
    return dict(
        edited=int(tagged),
        committed=int(tagged and tail is None),
        commands=commands,
        distinct=distinct,
        suite=len(suites),
        review=len(reviews),
        grouped=sum(multi for rows, multi in final if rows),
        review_after_suite=int(bool(suites and reviews and max(reviews) > min(suites))),
        longest=longest,
        longest_distinct=longest_distinct,
        max_repeat=longest_repeat,
        eight_unbroken=int(commands >= 8),
        eight_unique=int(distinct >= 8),
        modules=selections(final)[0],
        module_peak=max((selections(s)[0] for s in spans), default=0),
        suite_peak=max((selections(s)[1] for s in spans), default=0),
    )


def fetch(pair):
    digest, trial = pair
    for attempt in range(3):
        try:
            raw = events.a.fetch(trial)
            break
        except (ValueError, OSError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if events.HASH(raw) != digest:
        raise ValueError("unmatched trajectory")
    return dict(sha256=digest, **measure(json.loads(raw)["steps"]))


if __name__ == "__main__":
    table = {
        (r["harness"], r["slot"], r["attempt"]): r["sha256"] for r in study121.load()
    }
    selected = [
        (table[t["harness"], i, int(t["attempt"])], t)
        for i, t in events.rows()
        if t["benchmark"] == "deep-swe"
    ]
    if len(selected) != 396 or len({d for d, _ in selected}) != 396:
        raise ValueError("incomplete")
    out = csv.DictWriter(
        sys.stdout, fieldnames=["sha256", *FIELDS], lineterminator="\n"
    )
    out.writeheader()
    with ThreadPoolExecutor(5) as pool:
        for record in pool.map(fetch, selected):
            out.writerow(record)
            sys.stdout.flush()

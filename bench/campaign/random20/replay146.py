"""Offline context lookup. Run this file once per checkout via PYTHONPATH.

Only generated Python fixtures, literal queries and local Project tool calls.
Each strategy must expose exactly the requested five lines on both sides of
every hit (within file bounds). Report actions, not provider turns or tokens.
The single-command grep control is deliberately available on both versions.
"""

import csv
import os
import re
import sys
import tempfile
from pathlib import Path

from birds.standalone import Project

# Positions are for fixture construction and independent grading only. No
# location is passed to the reader; all queries start at the beginning.
CASES = (
    ("single", 90, (42,)),
    ("ends", 660, (1, 660)),
    ("overlap", 640, (143, 145, 151, 155)),
    ("disjoint", 800, (50, 350, 750)),
    ("mixed", 830, (3, 10, 657, 800, 809)),
    ("paged", 1040, tuple(range(30, 1010, 70))),
    ("absent", 445, ()),
)
NEEDLE = "dispatch_total"
FILE = "module.py"
PAGE = re.compile(
    r"(?:Next page: project_read|More matches possible: repeat find with) start=(\d+)"
)


def require(ok):
    if not ok:
        raise ValueError("unexpected context, paging or execution status")


def source(n, positions):
    lines = [f"offset_{i} = {i} * 2" for i in range(1, n + 1)]
    for j, i in enumerate(positions):
        lines[i - 1] = (
            "def dispatch_total(value): return value + 1"
            if j == 0
            else f"result_{i} = dispatch_total({i})"
        )
    code = "\n".join(lines) + "\n"
    compile(code, FILE, "exec")
    Path(FILE).write_text(code, encoding="utf-8")
    return {
        i: lines[i - 1]
        for hit in positions
        for i in range(max(1, hit - 5), min(n, hit + 5) + 1)
    }


def lookup(method):
    project = Project([], [])
    tools = {t.name: t for t in project.tools(plan=True)}
    enabled = "find" in tools["project_read"].parameters["properties"]
    if method == "auto":
        method = "find" if enabled else "grep_then_read"
    observed = {}

    def add(idx, text):
        require(idx not in observed or observed[idx] == text)
        observed[idx] = text

    def read(**kwargs):
        while True:
            output = tools["project_read"].run({"path": FILE, **kwargs})
            for idx, text in re.findall(r"^(\d+): (.*)$", output, re.MULTILINE):
                add(int(idx), text)
            nxt = PAGE.search(output)
            if not nxt:
                break
            require(int(nxt[1]) > kwargs.get("start", 1) and len(project.records) < 64)
            kwargs["start"] = int(nxt[1])

    if method == "find":
        read(find=NEEDLE)
    else:
        # Fixed test-only strings. Command takes no user input.
        context = " -C5" if method == "grep_context" else ""
        out = tools["project_run"].run(
            {"command": f"grep -nF{context} -- {NEEDLE} {FILE}"}
        )
        require(out.splitlines()[0] in ("exit 0", "exit 1"))
        hits = []
        for idx, mark, text in re.findall(r"^(\d+)([:-])(.*)$", out, re.MULTILINE):
            if mark == ":":
                require(NEEDLE in text)
                hits.append(int(idx))
            if method == "grep_context":
                add(int(idx), text)
        require(bool(hits) == out.startswith("exit 0\n"))
        if method == "grep_then_read":
            # Coalesce touching windows so the baseline does not reread overlaps.
            intervals = []
            for hit in hits:
                if intervals and hit - 5 <= intervals[-1][1] + 1:
                    intervals[-1][1] = hit + 5
                else:
                    intervals.append([max(1, hit - 5), hit + 5])
            for lo, hi in intervals:
                read(start=lo, to_line=hi)
    return (
        method,
        len(project.records),
        sum(len(x["result"]) for x in project.records),
        observed,
    )


def replay():
    original = Path.cwd()
    rows = []
    with tempfile.TemporaryDirectory() as root:
        try:
            os.chdir(root)
            for name, n, positions in CASES:
                expected = source(n, positions)
                for strategy in ("auto", "grep_context"):
                    method, actions, chars, got = lookup(strategy)
                    require(got == expected)
                    rows.append((name, method, actions, chars, len(got)))
        finally:
            os.chdir(original)
    return rows


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("case", "method", "actions", "characters", "verified_lines"))
    writer.writerows(replay())

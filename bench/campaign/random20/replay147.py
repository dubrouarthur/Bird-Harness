"""Model-free test of context after a save. Supply a Bird checkout via PYTHONPATH.

The same deterministic decision rule drives each version: observe the target
pages, then edit each requested location in turn, reading a page again only
if the needed row is missing from the actual conversation. Verify file bytes.
The batched strategy is the control for edits that were independent up front.
"""

import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from birds import standalone as cli


def test_run(positions, grouped):
    original = Path.cwd()
    with tempfile.TemporaryDirectory() as root:
        try:
            os.chdir(root)
            return exercise(positions, grouped)
        finally:
            os.chdir(original)


def exercise(positions, grouped):
    def git(*args):
        return subprocess.run(
            ["git", *args], check=True, capture_output=True, timeout=10
        )

    path = Path("example.py")
    git("init", "-b", "main", "-q")
    lines = [f"flag = {i}\n" for i in range(1, 151)]
    path.write_text("".join(lines))
    git("add", "--", path.name)
    git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "init",
    )
    visits = list(positions)
    remaining = list(positions)
    history = []
    returned = []
    sizes = []

    def send(payload, timeout):
        tools = [m["content"] for m in payload["messages"] if m["role"] == "tool"]
        if len(history) > 24:
            raise RuntimeError("Decision rule failed to make progress")
        if tools:
            last = tools[-1]
            returned.append(len(last))
            if history[-1] == "project_edit" and not any(
                "Saved" in line for line in last.splitlines()
            ):
                raise RuntimeError("Save failed")
        if not visits and not remaining:
            return {
                "choices": [
                    {"message": {"content": "Changes saved."}, "finish_reason": "stop"}
                ]
            }
        sizes.append(sum(map(len, tools)))
        wanted = remaining if grouped else remaining[:1]
        missing = [
            n
            for n in wanted
            if not any(f"{n}: flag = {n}" in text.splitlines() for text in tools)
        ]
        if visits or missing:
            n = visits.pop(0) if visits else missing[0]
            args = {"path": path.name, "start": n - 1, "to_line": n + 1}
            name = "project_read"
        else:
            args = {
                "path": path.name,
                "edits": [{"line": n, "old": "flag", "new": "done"} for n in wanted],
            }
            del remaining[: len(wanted)]
            name = "project_edit"
        history.append(name)
        call = {
            "id": "a" + str(len(history)),
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    cli.session(
        "Edit the flags on a new branch from main and commit the changes.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=["env"],
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    for n in positions:
        lines[n - 1] = lines[n - 1].replace("flag", "done")
    if remaining or path.read_bytes() != "".join(lines).encode() or not returned:
        raise RuntimeError("File bytes do not match")
    # Count tool actions only, not provider requests, Git delivery or completion.
    return (len(history), history.count("project_read") - len(positions), sum(sizes))


if __name__ == "__main__":
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ("lines", "strategy", "tool_actions", "rereads", "tool_chars_before_actions")
    )
    for positions in ((4, 98), (6, 60, 130), (120, 60, 40, 4)):
        for grouped in (False, True):
            writer.writerow(
                (
                    len(positions),
                    "batched" if grouped else "sequential",
                    *test_run(positions, grouped),
                )
            )

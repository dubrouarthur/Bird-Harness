"""Offline behavior probe. A menu-following fixture, never a benchmark score."""

import json
import os
import tempfile
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from birds import standalone as cli


def simulate(tries=23, *, obey=True, write=True):
    # A user requests 23 independent entries. The driver always gathers the
    # same lines, but may keep asking for extra commands it sees advertised.
    steps = [("project_run", {"command": f"echo probe-{i}"}) for i in range(8)]
    for i in range(tries):
        steps.append(
            ("project_read", {"path": "samples.txt", "start": i + 1, "to_line": i + 1})
        )
        steps.append(("project_run", {"command": f"echo inspect-{i}"}))
    if write:
        steps.append(
            (
                "project_write",
                {"path": "summary.txt", "content": "Observations collected.\n"},
            )
        )
        steps.append(("project_run", {"command": "cat summary.txt"}))
    asked = skipped = reads = 0

    def send(payload, timeout):
        nonlocal asked, skipped, reads
        asked += 1
        menu = {t["function"]["name"] for t in payload.get("tools", [])}
        while menu and steps:
            name, args = steps.pop(0)
            if name == "project_run" and name not in menu and obey:
                skipped += 1
                continue
            reads += int(name == "project_read")
            call = {
                "id": f"s{asked}",
                "type": "function",
                "function": {"name": name, "arguments": args},
            }
            return {
                "choices": [
                    {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
                ]
            }
        return {
            "choices": [
                {"message": {"content": "Review complete."}, "finish_reason": "stop"}
            ]
        }

    with (
        tempfile.TemporaryDirectory() as d,
        chdir(d),
        patch.dict(os.environ, {"HOME": d}),
    ):
        Path("samples.txt").write_text(
            "".join(f"Item {i}: observed {chr(65 + i % 26)}.\n" for i in range(tries))
        )
        out = cli.session(
            "Inspect the data and save the findings in summary.txt.",
            transport=send,
            model="fixture",
            effort="high",
            prefix=["env"],
            max_steps=100,
            external_limits=True,
            context_window=65536,
            max_output_tokens=2048,
        )
        saved = Path("summary.txt").is_file()
    if steps or reads != tries or saved != write:
        raise RuntimeError("The simulated session did not finish its original work.")
    counters = out["work_counters"]
    return {
        "obey": obey,
        "asked": asked,
        "skipped": skipped,
        "read_requests": reads,
        "saved": saved,
        "ran": counters.get("runs"),
        "idle": counters.get("refused_idle", 0),
        "reason": out["stop"],
    }


if __name__ == "__main__":
    for obey in (True, False):
        print(json.dumps(simulate(obey=obey)))

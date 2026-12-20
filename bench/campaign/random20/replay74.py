"""Offline developer probe. Use one fresh interpreter per checkout.

No file, RPC, terminal, model or network is accessed by the simulated agent.
Inputs depend on the scenario and step number, never on a harness verdict.
"""

import csv
import json
import sys
from unittest.mock import patch

from birds import standalone as b
from birds.harness.chatroute import call_text


def trial(title, calls, files=None):
    counts = {"calls": 0, "reads": 0, "shell": 0, "wire_bytes": 0}
    files = files or {}
    steps = iter(calls)
    paths = []

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r0"}
        if kind == "git_receipt":
            return {
                "head": "r0",
                "status": "clean",
                "oid": "a" * 40,
                "branch": "main",
                "changed": False,
            }
        if kind == "project_read":
            paths.append(args["path"])
            counts["reads"] += 1
            return {"head": "r0", "output": "Total lines: 1\n1: demo\n"}
        assert kind == "project_run" and args["command"] in files
        counts["shell"] += 1
        return {
            "head": "r0",
            "exit": 0,
            "timed_out": False,
            "output": files[args["command"]],
        }

    def send(payload, timeout):
        counts["calls"] += 1
        counts["wire_bytes"] += len(json.dumps(payload, ensure_ascii=False).encode())
        assert counts["calls"] <= len(calls) + 8
        msg = next(steps, {"content": "Stopped."})
        return {
            "choices": [
                {
                    "message": msg,
                    "finish_reason": "tool_calls" if "tool_calls" in msg else "stop",
                }
            ]
        }

    with patch.object(b.Project, "rpc", rpc):
        outcome = b.session(
            "Fix it and commit your changes." if files else "Explain the format.",
            transport=send,
            model="fixture",
            effort="high",
            prefix=[],
            context_window=1048576,
            max_output_tokens=393216,
            external_limits=True,
        )
    return dict(
        version=b.VERSION,
        scenario=title,
        **counts,
        demo_reads=paths.count("demo.md"),
        requested_reads=paths.count("requested.md"),
        stop=outcome["stop"],
    )


def action(n, name, args):
    return {
        "tool_calls": [
            {
                "id": f"tool{n}",
                "type": "function",
                "function": {"name": name, "arguments": args},
            }
        ]
    }


def cases():
    for order in ["tail", "head"]:
        for mode in ["nested", "sliding", "numeric"]:
            data = [
                f"def index_{i}(): return {7 * i}  # synthetic fixture"
                for i in range(1, 121)
            ]
            if mode == "sliding":
                data = [
                    f"def item_{chr(97 + i // 26)}{chr(97 + i % 26)}(): return {7 * i}  # synthetic fixture"
                    for i in range(1, 121)
                ]
            files = {}
            for start in range(1, 97):
                end = 120 if mode == "nested" else start + 10
                cmd = (
                    f"tail -n +{start} example.py | head -n {end - start + 1}"
                    if order == "tail"
                    else f"head -n {end} example.py | tail -n +{start}"
                )
                files[cmd] = "\n".join(data[start - 1 : end]) + "\n"
            messages = [
                action(i, "project_run", {"command": cmd})
                for i, cmd in enumerate(files, 1)
            ]
            yield trial(order + "-" + mode, messages, files)
    demo = call_text("project_read", {"path": "demo.md"})
    read = action(1, "project_read", {"path": "requested.md"})
    for key, text in [
        ("xml", "```xml\n" + demo + "\n```"),
        (
            "json",
            '```json\n{"name":"project_read","arguments":{"path":"demo.md"}}\n```',
        ),
        ("python", 'project_read(path="demo.md")'),
    ]:
        yield trial(key, [{"content": text}])
    yield trial("structured", [read])
    yield trial("ambiguous-then-structured", [{"content": demo}, read])


if __name__ == "__main__":
    rows = list(cases())
    out = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)

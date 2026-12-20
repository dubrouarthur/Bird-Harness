"""Non-provider real command traces on synthetic source files. Execute from scratch."""

import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from birds import standalone as b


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


def proposals(mode):
    commands = []
    sliding = mode.endswith("-sliding")
    if not sliding:
        commands.append("cd pkg && sed -n '1,150p' demo.py")
    for n in range(1, 121):
        kind = mode.partition("-")[0]
        if kind == "mix":
            kind = ["grep", "awk", "ctx", "sed" if sliding else "nested"][n % 4]
        if kind == "awk":
            cmd = f"""awk 'NR>={n} && NR<={n + 9} {{print}}' demo.py"""
        elif kind == "grep":
            cmd = f"""grep -nH -F 'def' demo.py | head -n {n + 9} | tail -n 10"""
        elif kind == "ctx":
            cmd = f"""grep -n -A9 "def item_{n:03}(" demo.py"""
        elif kind == "sed":
            cmd = f"sed -n '{n},{n + 9}p' demo.py"
        elif kind == "nested":
            cmd = f"""awk 'NR>={n} && NR<=150' demo.py"""
        else:
            raise ValueError(mode)
        commands.append("cd ./pkg && " + cmd)
    return commands


def one(mode, recover=False):
    types = []
    checks = []
    events = []
    changed = False

    def rpc(self, kind, args):
        nonlocal changed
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
        if kind == "project_write":
            assert args["path"] == "reproduce.py"
            changed = True
            return {"head": "r1", "output": "saved"}
        assert kind == "project_run"
        types.append(args["command"].split(" && ", 1)[-1].split()[0])
        return {
            "head": "r1" if changed else "r0",
            "exit": 0,
            "timed_out": False,
            "output": cache[args["command"]],
        }

    def send(payload, timeout):
        events.append(len(json.dumps(payload)))
        triggered = any(
            "No new source lines" in row.get("content", "")
            for row in payload["messages"]
            if row["role"] == "user"
        )
        if triggered and not checks:
            checks.append(len(events))
        if recover and triggered and not changed:
            output = action(
                len(events),
                "project_write",
                {"path": "reproduce.py", "content": "assert 1+1==2\n"},
            )
        elif len(events) <= len(commands) and not changed:
            output = action(
                len(events), "project_run", {"command": commands[len(events) - 1]}
            )
        else:
            assert len(events) < len(commands) + 10
            output = {"content": "Stopped."}
        return {
            "choices": [
                {
                    "message": output,
                    "finish_reason": "tool_calls" if "tool_calls" in output else "stop",
                }
            ]
        }

    commands = proposals(mode)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "pkg"
        path.mkdir()
        (path / "demo.py").write_text(
            "".join(
                f"def item_{i:03}(): return {i}  # synthetic rows only\n"
                for i in range(1, 151)
            )
        )
        cache = {
            cmd: subprocess.check_output(cmd, cwd=d, shell=True, text=True, timeout=3)
            for cmd in commands
        }
    with patch.object(b.Project, "rpc", rpc):
        outcome = b.session(
            "Fix it and commit your changes.",
            transport=send,
            model="fixture",
            effort="high",
            prefix=[],
            context_window=1048576,
            max_output_tokens=393216,
            external_limits=True,
        )
    return {
        "version": b.VERSION,
        "scenario": mode,
        "recover": int(recover),
        "proposals": len(commands),
        "distinct_outputs": len(set(cache.values())),
        "calls": len(events),
        "runs": len(types),
        "notice_at": checks[0] if checks else 0,
        "writes": int(changed),
        "stop": outcome["stop"],
    }


if __name__ == "__main__":
    writer = None
    for mode in (
        "grep",
        "ctx",
        "awk",
        "mix",
        "nested",
        "grep-sliding",
        "ctx-sliding",
        "awk-sliding",
        "mix-sliding",
    ):
        row = one(mode)
        if writer is None:
            writer = csv.DictWriter(
                sys.stdout, fieldnames=row.keys(), lineterminator="\n"
            )
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()

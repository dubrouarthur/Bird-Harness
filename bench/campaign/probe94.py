#!/usr/bin/env python3
"""Compare .session's behavior under scripted, repeated shell reads.

Run from the root of BirdHarness with the usual venv and python -B.
No live provider, RPC, task, billing or external traffic. Full prompts never logged.
By default only invariant controls are asserted; --require-tail/--require-slide
opt into checking rejection of duplicate suffixes and near-zero novelty.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd().resolve()))
from birds import standalone
from birds.canvas import work

def commands(mode, rounds):
    total = 120 if mode in ("sed", "tail", "tailplus") else max(1800, 10 * rounds)
    rows = [f"def sample_{i}(): return {i * 7} # arbitrary text" for i in range(1, total+1)]
    plan = []
    for n in range(1, rounds+1):
        command, start, end = {
            "sed": (f"sed -n '{n},120p' src.py", n, 120),
            "tail": (f"tail -n {121-n} src.py", n, 120),
            "tailplus": (f"tail -n +{n} src.py", n, 120),
            "slide": (f"sed -n '{n},{n+119}p' src.py", n, n+119),
            "fresh": (f"sed -n '{10*n-9},{10*n}p' src.py", 10*n-9, 10*n),
            "expand": (f"tail -n {n+1} src.py", total-n, total),
        }[mode]
        plan.append((command, rows[start-1:end]))
    return rows, plan


def run(mode, rounds, verify_commands=False):
    rows, plan = commands(mode, rounds)
    if verify_commands:
        import shlex
        with tempfile.TemporaryDirectory(dir="/dev/shm") as folder:
            Path(folder, "src.py").write_text("\n".join(rows)+"\n")
            for cmd, data in plan:
                out = subprocess.check_output(shlex.split(cmd), cwd=folder, text=True)
                assert out == "\n".join(data)+"\n", cmd
    calls = reads = wire = seen = 0
    alerts = []
    report = {}
    viewed = set()

    def rpc(self, name, args):
        nonlocal reads, seen
        if name == "head":
            return dict(head="r0")
        if name == "git_receipt":
            return dict(head="r0", status="clean", oid="a"*40, branch="main", changed=False)
        assert name == "project_run", name
        command, data = plan[calls-1]
        assert args["command"] == command, args
        reads += 1
        seen += len(data)
        viewed.update(data)
        return dict(head="r0", exit=0, timed_out=False, output="\n".join(data))

    def send(payload, timeout):
        nonlocal calls, wire
        calls += 1
        wire += len(json.dumps(payload, ensure_ascii=False).encode())
        for row in payload["messages"][-2:]:
            if row.get("role") == "user" and "source lines were new" in str(row):
                alerts.append(calls)
        if calls > rounds:
            assert calls <= rounds+8
            return {"choices": [{"message": {"content": "Stopped."}, "finish_reason": "stop"}]}
        cmd = plan[calls-1][0]
        tool = {"id": f"t{calls}", "type": "function",
                "function": {"name": "project_run", "arguments": {"command": cmd}}}
        return {"choices": [{"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}]}

    orig = work.Loop.run
    def track(self, *args, **kwargs):
        out = orig(self, *args, **kwargs)
        report.update(out.report["work"])
        return out

    with patch.object(work.Loop, "run", track), patch.object(standalone.Project, "rpc", rpc):
        standalone.session("Fix it and commit your changes.", transport=send, model="fixture",
                           effort="high", prefix=[], context_window=1048576,
                           max_output_tokens=393216, external_limits=True)
    stats = dict(mode=mode, steps_planned=rounds, provider_calls=calls, reads=reads,
                 payload_bytes=wire, total_rows=seen, unique_rows=len(viewed),
                 low_novelty_alerts=alerts)
    for k in ("reason", "stop_detail", "microcompactions", "shell_overlaps",
              "source_rows", "new_rows", "inspection_prompts"):
        stats[k] = report.get(k)
    print(json.dumps(stats), flush=True)
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slide", type=int, default=96, help="length of one-line sliding sequence")
    parser.add_argument("--verify-commands", action="store_true", help="verify synthetic receipts using actual sed/tail")
    parser.add_argument("--require-tail", action="store_true")
    parser.add_argument("--require-slide", action="store_true")
    args = parser.parse_args()
    assert 20 <= args.slide <= 1024
    controls = [commands(mode, 96)[1] for mode in ("sed", "tail", "tailplus")]
    for triplet in zip(*controls):
        assert triplet[0][1] == triplet[1][1] == triplet[2][1]
    result = {mode: run(mode, args.slide if mode == "slide" else 96, args.verify_commands)
              for mode in ("sed", "tail", "tailplus", "fresh", "slide", "expand")}
    for mode in ("sed", "tailplus"):
        assert result[mode]["reason"] == "no_progress" and result[mode]["reads"] == 9, mode
    assert result["fresh"]["reads"] == 96 and result["fresh"]["unique_rows"] == 960
    if args.require_tail:
        assert result["tail"]["reason"] == "no_progress" and result["tail"]["reads"] <= 12
    if args.require_slide:
        assert result["slide"]["reason"] == "no_progress" and result["slide"]["reads"] < 20

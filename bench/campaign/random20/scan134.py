"""Scripted model, real worker and Qwen compatibility template. No credentials or model calls."""
import csv
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from birds import standalone as cli
from random20.token_count79 import count


def run(rows, width, target, *, bounded=False, cache=None, delay=None):
    """Stop when the target is observed. Never consult the file from the transport."""
    path = Path("sample.py")
    path.write_text("".join(f"v_{i:04d} = '{'Y' if i == target else 'N'}{'x'*width}'\n"
                           for i in range(1, rows + 1)))
    other = []
    if delay:
        for i in range(delay):
            extra = Path(f"other{i}.py")
            size = 6050 if delay == 5 else 4050 if i == 0 else 4950
            extra.write_text(f"#other_{i} " + "x" * size)
            other.append(extra.name)
    sent = []
    cursor = 1
    delivered = False
    restored = 0

    def send(payload, timeout):
        nonlocal cursor, delivered, restored
        assert len(sent) < 32
        sent.append(count(payload))
        tools = [m["content"] for m in payload["messages"] if m["role"] == "tool"]
        visible = any(f"v_{target:04d} = 'Y" in text for text in tools)
        if not delivered:
            if tools and not visible:
                match = re.search(r"Next page: project_read start=([0-9]+)", tools[-1])
                assert match and int(match[1]) > cursor
                cursor = int(match[1])
            delivered = visible
        if not delivered:
            args = {"path": path.name, "start": cursor}
            if bounded:
                args["to_line"] = target
        elif other:
            args = {"path": other.pop(0)}
        elif not visible:
            start = target - 10 + restored
            assert start <= target
            args = {"path": path.name, "start": start, "to_line": start}
            restored += 1
        else:
            return {"choices": [{"message": {"content": "Observed."}, "finish_reason": "stop"}]}
        fn = {"name": "project_read", "arguments": json.dumps(args)}
        usage = {} if cache is None else {"cached_tokens": cache}
        tool = {"type": "function", "function": fn}
        return {"choices": [{"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}], "usage": usage}

    original = cli.Project.rpc

    def rpc(project, kind, args):
        # The compacting control simulates a clean Git receipt. No commit is attempted.
        if delay and kind == "git_receipt":
            return {"head": project.state["head"], "oid": "a" * 40, "branch": "main",
                    "status": "clean", "changed": False}
        assert kind in ("head", "project_read", "git_receipt")
        return original(project, kind, args)

    with patch.object(cli.Project, "rpc", rpc):
        result = cli.session("Fix this bug. Commit your changes." if delay else "Inspect sample.py.",
            model="fixture", effort="high", prefix=[], transport=send, external_limits=True,
            context_window=65536 if delay else 1048576, max_output_tokens=8192 if delay else 393216)
    assert result["provider_requests"] == len(sent) and result["stop"] == "answer"
    return (rows, width, target, int(bounded), delay or 0, result["calls"], len(sent), sum(sent),
            max(sent), result["work_counters"]["microcompactions"], restored)


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("lines,padding,target,bounded,other_files,tools,requests,compat_input,peak,micro,restore".split(","))
    with tempfile.TemporaryDirectory() as temp:
        old = Path.cwd()
        try:
            os.chdir(temp)
            for total in (199, 200, 300, 383, 384, 600):
                for target in (15, total):
                    out.writerow(run(total, 10, target))
            for total, width, target in [(300, 80, 250), (600, 10, 250), (600, 10, 15)]:
                out.writerow(run(total, width, target, bounded=True))
            for delay in (5, 6):
                out.writerow(run(360, 5, 360, delay=delay))
        finally:
            os.chdir(old)


if __name__ == "__main__":
    main()

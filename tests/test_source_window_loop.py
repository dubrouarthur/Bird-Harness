"""Replay synthetic Qwen-shaped sed/grep proposals through the real standalone loop.

The transport never changes its proposals in response to guidance. The probe
observes results after execution without changing any controller decision.
"""

import json
from collections import Counter

import pytest

from birds import standalone
from birds.canvas.work_evidence import source_window


@pytest.mark.parametrize("mode", ["nested", "sliding", "new", "mixed"])
def test_shell_windows(monkeypatch, mode):
    counts, memo = Counter(), {}
    data = [f"def index_{i}(): return {7 * i}  # synthetic fixture" for i in range(1, 1201)]
    proposals = {}
    for n in range(1, 97):
        if mode == "new":
            a, b = (n - 1) * 10 + 1, n * 10
        elif mode == "sliding":
            a, b = n, n + 10
        elif mode == "nested":
            a, b = n, 120
        else:
            a, b = (1, 120) if n == 1 else (n, n + 10)
        cmd = f"sed -n '{a},{b}p' example.py"
        output = data[a - 1 : b]
        if mode == "mixed" and n % 2 == 0:
            cmd = f"grep -nF 'index_{n}()' ./example.py"
            output = [f"{n}:{data[n - 1]}"]
        proposals[cmd] = "\n".join(output) + "\n"
    plan = list(proposals)
    notices = []

    def rpc(self, name, args):
        if name == "head":
            return {"head": "r0"}
        if name == "git_receipt":
            return dict(head="r0", status="clean", oid="a" * 40, branch="main", changed=False)
        assert name == "project_run"
        counts["runs"] += 1
        return dict(head="r0", exit=0, timed_out=False, output=proposals[args["command"]])

    execute = standalone.Project.execute

    def observe(self, name, args):
        head = self.state["head"]
        result = execute(self, name, args)
        if name == "project_run":
            pair = source_window(self.state, memo, head, args, result)
            assert pair is not None
            total, new = pair
            counts["shown"] += total
            counts["new"] += new
            counts["repeated"] += new == 0
            counts["one_more"] += new == 1
        return result

    def send(payload, timeout):
        counts["generations"] += 1
        n = counts["generations"]
        if "source lines were new across the last three reads" in str(payload["messages"]):
            assert "Only 3 of 33" in payload["messages"][-1]["content"]
            notices.append(n)
        counts["wire_bytes"] += len(json.dumps(payload, ensure_ascii=False).encode("utf8"))
        if n > len(plan):
            assert n <= len(plan) + 8
            return {"choices": [{"message": {"content": "Stopped."}, "finish_reason": "stop"}]}
        tool = {
            "id": f"tool{n}",
            "type": "function",
            "function": {"name": "project_run", "arguments": {"command": plan[n - 1]}},
        }
        return {"choices": [{"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    monkeypatch.setattr(standalone.Project, "execute", observe)
    result = standalone.session(
        "Fix it and commit your changes.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=[],
        context_window=1048576,
        max_output_tokens=393216,
        external_limits=True,
    )
    print(mode, result["stop"], dict(counts))
    assert notices == ([5] if mode == "sliding" else [])
    assert counts["runs"] >= 2
    if mode in ("nested", "mixed"):
        assert counts["generations"] == 10 and result["stop"] == "no_progress"
    else:
        assert counts["runs"] == 96 and result["stop"] == "answer"
    if mode in ("nested", "mixed"):
        assert counts["new"] == 120
        assert counts["repeated"] == counts["runs"] - 1
    elif mode == "new":
        assert counts["new"] == counts["shown"] == counts["runs"] * 10
    else:
        assert counts["new"] == 10 + counts["runs"]
        assert counts["one_more"] == counts["runs"] - 1

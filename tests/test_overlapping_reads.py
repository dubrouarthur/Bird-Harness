"""Scripted provider, synthetic files. No imports from benchmark environments."""

import json
from collections import Counter

import pytest

from birds import standalone
from birds.canvas import work, work_evidence as evidence

PATCH = hasattr(evidence, "repeated_read")


def read(a, b, path="example.py"):
    return "project_read", {"start": a, "to_line": b, "path": path}


def simulate(monkeypatch, plan, *, track=True, hook=None, window=1048576):
    counts = Counter()
    state = {"r": "r0"}
    report = {}
    fixture_lines = 1800
    for action in plan:
        if isinstance(action, tuple) and action[0] == "project_read":
            fixture_lines = max(fixture_lines, action[1].get("to_line", 0) + 1)
    lines = [f"def sample_{i}(): return {i * 7} # arbitrary text" for i in range(1, fixture_lines + 1)]

    def rpc(self, name, args):
        counts[name] += 1
        head = state["r"]
        if name == "head":
            return dict(head=head)
        if name == "git_receipt":
            return dict(head=head, status="clean", oid="a" * 40, branch="main", changed=False)
        if name == "project_write":
            state["r"] = "r1"
            lines[:] = args["content"].splitlines()
            return dict(head="r1", output="Saved.")
        if name == "project_run":
            assert args["command"] == "pytest -q"
            return dict(head=head, exit=0, timed_out=False, output="1 passed in 0.1s")
        assert name == "project_read"
        if args.get("full"):
            return dict(head=head, output="\n".join(lines))
        first, last = args["start"], args["to_line"]
        rows = [f"Total lines: {len(lines)}"]
        rows += [f"{i}: " + lines[i - 1] for i in range(first, last + 1)]
        rows.append(f"Range complete. To read on: project_read start={last + 1}")
        return dict(head=head, output="\n".join(rows))

    def send(payload, timeout):
        counts["sent"] += 1
        n = counts["sent"]
        counts["wire_bytes"] += len(json.dumps(payload, ensure_ascii=False).encode("utf8"))
        if hook:
            hook(n, payload)
        if n > len(plan):
            assert n <= len(plan) + 8
            return {"choices": [{"message": {"content": "Stopped."}, "finish_reason": "stop"}]}
        item = plan[n - 1]
        group = item if isinstance(item, list) else [item]
        calls = [{"id": f"tool{n}_{i}", "type": "function", "function": {"name": name, "arguments": args}}
                 for i, (name, args) in enumerate(group)]
        return {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}

    original = work.Loop.run

    def track_run(self, *args, **kwargs):
        out = original(self, *args, **kwargs)
        report.update(out.report["work"])
        return out

    monkeypatch.setattr(work.Loop, "run", track_run)
    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    task = "Fix it and commit your changes." if track else "Read the examples."
    standalone.session(
        task,
        transport=send,
        model="fixture",
        effort="high",
        prefix=[],
        context_window=window,
        max_output_tokens=393216,
        external_limits=True,
    )
    return report, counts


@pytest.mark.parametrize("mode", ["repeat", "shrinking", "slide", "alias", "fresh"])
def test_windows(monkeypatch, mode):
    plan = []
    for n in range(1, 97):
        plan.append(
            {
                "repeat": read(1, 120),
                "shrinking": read(n, 120),
                "slide": read(1, 120) if n == 1 else read(n, n + 10),
                "alias": read(1, 20, "./" * n + "example.py"),
                "fresh": read(n * 10 - 9, n * 10),
            }[mode]
        )
    rep, c = simulate(monkeypatch, plan)
    print(
        mode,
        rep["reason"],
        "generations",
        c["sent"],
        "reads",
        c["project_read"],
        "micro",
        rep["microcompactions"],
        "wire_bytes",
        c["wire_bytes"],
    )
    stop = mode == "repeat" or (PATCH and mode != "fresh")
    assert rep["reason"] == ("no_progress" if stop else "answer")
    if stop:
        assert rep["stop_detail"] == "idle" and c["sent"] == 10
    else:
        assert c["project_read"] == len(plan)
    if PATCH and mode in ("slide", "shrinking", "alias"):
        assert rep["read_overlaps"] == 8


def test_no_git_no_change(monkeypatch):
    rep, c = simulate(monkeypatch, [read(n, 70) for n in range(1, 25)], track=False)
    assert rep["reason"] == "answer" and c["project_read"] == 24
    assert not rep.get("read_overlaps")


def test_changed_line_is_fresh(monkeypatch):
    edit = (
        "project_edit",
        {"path": "example.py", "edits": [{"old": "def sample_7():", "new": "def fresh():"}]},
    )
    seen = []

    def capture(n, payload):
        if n == 4:
            seen.append(payload["messages"][-1]["content"])

    rep, c = simulate(monkeypatch, [read(1, 20), edit, read(3, 12)], hook=capture)
    assert c["project_write"] == 1 and "def fresh():" in seen[0]
    assert not rep.get("read_overlaps")


@pytest.mark.parametrize("window,stop", [(1048576, 201), (131072, 1501), (1048576, 1501), (1048576, 4401)])
def test_reread_after_test_and_compaction(monkeypatch, window, stop):
    # Exercise the original workload on a smaller window and exceed the
    # large-window retention threshold with additional distinct source lines.
    extra = [read(n, n + 135) for n in range(201, stop, 140)]
    plan = [read(1, 120), ("project_run", {"command": "pytest -q"}), *extra, read(10, 15)]
    last = []

    def capture(n, payload):
        if n in (len(plan), len(plan) + 1):
            last.append([m["content"] for m in payload["messages"] if m["role"] == "tool"])

    rep, c = simulate(monkeypatch, plan, hook=capture, window=window)
    if window == 1048576 and stop == 1501:
        assert rep["microcompactions"] == 0 and "def sample_10():" in last[0][0]
    elif extra:
        assert rep["microcompactions"] > 0 and work.CLEARED in last[0][0]
    assert c["project_run"] == 1 and c["project_read"] == 2 + len(extra)
    assert "def sample_10():" in last[1][-1] and rep["reason"] == "answer"
    if PATCH:
        assert rep["read_overlaps"] == 1


@pytest.mark.skipif(not PATCH, reason="candidate API")
def test_real_worker_receipts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = standalone.Project([], [])
    path = tmp_path / "sample.txt"
    path.write_text("abc\n" * 512)
    state = {}

    def again(first, last):
        args = {"path": path.name, "start": first, "to_line": last}
        data = p.rpc("project_read", args)["output"]
        return evidence.repeated_read(state, args, data)

    assert not again(1, 500)
    assert again(1, 199)
    assert not again(200, 220)
    assert again(190, 210)
    path.write_text("x" * 14000 + "\nsecond\n")
    assert not again(1, 2) and not again(1, 2)
    path.write_text("x" * 9000 + "\nsecond\n")
    assert not again(1, 2) and again(1, 2)
    assert "abc" not in str(state.keys()) and path.name not in str(state) and "second" not in str(state)


@pytest.mark.skipif(not PATCH, reason="candidate API")
def test_incomplete_or_malformed_data():
    state = {}
    for text in [
        "Total lines: 0",
        "Total lines: 2\n1: text\n3: data",
        "note\n1: text",
        "Total lines: 50\n1: abc\n[clip]",
        "Total lines: 5\n2: wrong offset",
    ]:
        assert not evidence.repeated_read(state, {"path": "sample.txt", "start": 1}, text)
    assert not state


@pytest.mark.parametrize("track", [True, False])
def test_sliding_ranges_keep_every_read_and_do_not_dispatch_an_action(monkeypatch, track):
    notices = []

    def capture(n, payload):
        if "source lines were new across the last three reads" in str(payload["messages"]):
            notices.append(n)
            assert "Only 3 of 33" in payload["messages"][-1]["content"]
            assert "def sample_14():" in payload["messages"][-2]["content"]

    plan = [read(n, n + 10) for n in range(1, 13)]
    report, counts = simulate(monkeypatch, plan, track=track, hook=capture)
    assert notices == ([5] if track else [])
    assert counts["project_read"] == len(plan) and not report.get("read_overlaps")
    assert not counts["project_run"] and not counts["project_write"]


@pytest.mark.parametrize("width,track", [(2, True), (3, True), (2, False)])
def test_complete_read_batches_are_one_decision_per_generation(monkeypatch, width, track):
    notices = []

    def capture(n, payload):
        if "source lines were new across the last three read rounds" in str(payload["messages"]):
            notices.append(n)
            assert f"Only {3 * width} of {33 * width} " in payload["messages"][-1]["content"]
            assert "def sample_14():" in payload["messages"][-2]["content"]

    plan = [[read(n, n + 10, f"source_{i}.py") for i in range(width)] for n in range(1, 7)]
    report, counts = simulate(monkeypatch, plan, track=track, hook=capture)
    assert notices == ([5] if track else [])
    assert counts["project_read"] == width * len(plan) and not report.get("read_overlaps")
    assert not counts["project_run"] and not counts["project_write"]

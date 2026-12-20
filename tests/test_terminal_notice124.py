"""Announce a terminal pause once while retaining all dispatch checks and tools."""

import pytest

from birds import standalone as cli
from birds.canvas import work


def run(monkeypatch, tmp_path, mode):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "source.txt").write_text("real observation\n")
    offered, requests = [], []
    original = work.Loop.run

    def start(self, *args, **kwargs):
        if mode in ("tainted", "ask_runs"):
            setattr(self.policy, mode, True)
        if mode == "custom":
            self.policy.runs_idle = (5, 9)
        if mode == "page":
            self.extra["page"] = True
        if mode == "repo":
            self.live["repo_milestones"] = True
            self.live["git_check"] = lambda *_: ""
        return original(self, *args, **kwargs)

    write = ("project_write", {"path": "report.txt", "content": "Real result.\n"})
    actions = [("project_run", {"command": f"echo probe-{i}"}) for i in range(8)]
    if mode == "ignore":
        actions += [("project_run", {"command": f"echo retry-{i}"}) for i in range(12)]
    if mode == "write":
        actions.extend([("project_read", {"path": "source.txt"}), write,
                        ("project_run", {"command": "cat report.txt"})])
    if mode == "after":
        actions.insert(0, write)

    def send(payload, timeout):
        i = len(requests)
        requests.append(payload)
        offered.append({t["function"]["name"] for t in payload.get("tools", [])})
        if i >= len(actions) or not offered[-1]:
            return {"choices": [{"message": {"content": "Remaining checks were not run."}, "finish_reason": "stop"}]}
        name, args = actions[i]
        fn = {"type": "function", "id": f"id{i}", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [fn]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(work.Loop, "run", start)
    out = cli.session("Inspect the files and save the findings in report.txt.", transport=send,
                      model="fixture", effort="high", prefix=[], max_steps=40, external_limits=mode != "local")
    return out, offered, requests


def notices(requests):
    return [i for i, payload in enumerate(requests) if any(
        msg["role"] == "user" and "Shell checks are paused." in msg["content"]
        for msg in payload["messages"]
    )]


def test_paused_until_a_real_write(monkeypatch, tmp_path):
    out, offered, requests = run(monkeypatch, tmp_path, "write")
    assert all("project_run" in menu for menu in offered[:11])
    assert notices(requests) == [8]
    assert "project_read" in requests[8]["messages"][-1]["content"]
    assert sum(m["role"] == "tool" for m in requests[8]["messages"]) == 8
    assert out["work_counters"]["runs"] == 9
    assert not out["work_counters"].get("runs_refused")
    assert (tmp_path / "report.txt").read_text() == "Real result.\n"


def test_retries_are_still_refused(monkeypatch, tmp_path):
    out, offered, requests = run(monkeypatch, tmp_path, "ignore")
    assert notices(requests) == [8]
    assert "project_run" in offered[8] and "project_read" in offered[8]
    assert out["work_counters"]["runs"] == 8
    assert out["work_counters"]["runs_refused"] == 8
    assert out["stop"] == "no_progress"


@pytest.mark.parametrize("mode", ["local", "tainted", "ask_runs", "page", "repo", "custom", "after"])
def test_other_paths_omit_the_advice(monkeypatch, tmp_path, mode):
    out, offered, requests = run(monkeypatch, tmp_path, mode)
    assert notices(requests) == []
    assert out["work_counters"]["runs"] == 8
    assert "project_run" in offered[9 if mode == "after" else 8]

"""When the host has already blocked a shell call, the menu should reflect it."""

from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work


@pytest.mark.parametrize("mode", ["adaptive", "ignores", "shell_write", "invalid_edit", "no_change", "reserved", "local", "custom", "git", "read_only"])
def test_idle_menu_tracks_real_progress(tmp_path, monkeypatch, mode):
    monkeypatch.chdir(tmp_path)
    Path("source.txt").write_text("first\nsecond\nthird\n")
    menus, messages = [], []
    original = work.Loop.run

    def start(self, *args, **kwargs):
        if mode == "custom":
            self.policy.runs_idle = (3, 8)
        elif mode == "git":
            self.live["git_check"] = lambda *_: ""
        return original(self, *args, **kwargs)

    monkeypatch.setattr(work.Loop, "run", start)

    def send(payload, timeout):
        i = len(menus)
        menus.append({t["function"]["name"] for t in payload.get("tools", [])})
        messages.append(payload["messages"])
        if not menus[-1] or i >= 13:
            return {"choices": [{"message": {"content": "Checks remaining."}, "finish_reason": "stop"}]}
        if mode == "reserved" and i == 0:
            name, args = "project_write", {"path": "report.txt", "content": "Summary.\n"}
        elif mode == "reserved" and i == 10:
            name, args = "project_run", {"command": "python -m unittest"}
        elif mode == "shell_write" and i < 8:
            name, args = "project_run", {"command": f"echo content > created-{i}.txt"}
        elif mode == "invalid_edit" and i == 10:
            name, args = "project_edit", {"path": "source.txt", "old": "absent", "new": "replacement"}
        elif mode == "no_change" and i == 10:
            name, args = "project_write", {"path": "source.txt", "content": Path("source.txt").read_text()}
        elif i == 9 and mode != "reserved":
            name, args = "project_read", {"path": "source.txt"}
        elif i == 11 and mode == "adaptive":
            name, args = "project_write", {"path": "report.txt", "content": "Three entries.\n"}
        elif i == 10 and mode == "adaptive" and "project_run" not in menus[-1]:
            name, args = "project_read", {"path": "source.txt", "start": 2, "to_line": 3}
        else:
            name, args = "project_run", {"command": f"echo probe-{i}"}
        call = {"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    out = cli.session("Inspect the files and write a summary.", transport=send, model="fixture",
                      effort="high", prefix=["env"], max_steps=40, external_limits=mode != "local",
                      read_only=mode == "read_only", context_window=65536, max_output_tokens=2048)
    if mode == "read_only":
        assert not any("project_run" in menu for menu in menus)
        return
    assert all("project_run" in menu for menu in menus[:9])
    if mode == "reserved":
        assert "project_run" in menus[10]
        assert out["work_counters"]["runs"] == 9
        return
    if mode == "shell_write":
        assert len(list(tmp_path.glob("created-*.txt"))) == 8
    if mode in {"custom", "git", "local"}:
        assert "project_run" in menus[10]
        return
    assert all("project_run" not in menu and "project_read" in menu for menu in menus[9:12])
    assert "project_write" in menus[10]
    assert "cosmetic" in str(messages[9][-1])
    counts = out["work_counters"]
    if mode == "adaptive":
        assert counts["refused_idle"] == 1 and counts["runs"] == 9
        assert "project_run" in menus[12]
        assert Path("report.txt").read_text() == "Three entries.\n"
    else:
        assert counts["runs"] == 8

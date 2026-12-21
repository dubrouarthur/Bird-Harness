"""Reproducible transport comparison with a real temporary Git checkout.

No model calls. The scripted client requests the same observations and falls
back to independent single calls when a batch was rejected in its entirety.
Never reuse this driver to repeat writes or commands in a live session.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from birds import standalone as cli


def simulate(tmp_path, grouped):
    import hashlib

    folder = tmp_path / "example"
    folder.mkdir(parents=True)
    prefix = ["env", "-i", f"PATH={Path(sys.executable).parent}:{os.defpath}", f"HOME={tmp_path}",
              "LANG=C.UTF-8", "GIT_CONFIG_NOSYSTEM=1", "PYTHONDONTWRITEBYTECODE=1"]

    def git(*args):
        return subprocess.check_output(prefix + ["git", *args], cwd=folder, timeout=12)

    def shell(command):
        return "project_run", {"command": command}

    def read(name):
        return "project_read", {"path": name}

    files = {"calc.py": "def twice(x):\n    return x + 2\n",
             "caller.py": "from calc import twice\nvalue = twice(5)\n",
             "test_calc.py": ("import unittest, calc\nclass Test(unittest.TestCase):\n"
                              "    def test_value(self):\n        self.assertEqual(calc.twice(5), 10)\n")}
    git("init", "-q", "-b", "main")
    for name, body in files.items():
        (folder / name).write_text(body)
    git("add", "--", *files)
    git("-c", "user.name=Sample", "-c", "user.email=user@example.invalid", "commit", "-qm", "Initial")
    views = [shell("cat caller.py"), read("calc.py"), read("test_calc.py")]
    steps = [
        [shell("git switch -c update")],
        views if grouped else [views[0]],
        *([] if grouped else [[v] for v in views[1:]]),
        [("project_edit", {"path": "calc.py", "edits": [{"old": "x + 2", "new": "x * 2"}]})],
        [shell("python3 -B -m unittest -q test_calc")],
        [shell("git diff --stat")],
        [shell("git add -- calc.py")],
        [shell("git diff --cached --stat")],
        [shell("git commit -m 'Fix doubling' -- calc.py")],
        [shell("git status --short")],
    ]
    snapshots = []
    annotation = "The caller depends on the public function."

    def send(payload, timeout):
        messages = payload["messages"]
        snapshots.append(messages)
        # Only a synthetic, entirely denied opening inspection group
        # can enter this branch. No commands are parsed from the model.
        if len(snapshots) == 3 and grouped and not any(
                t["role"] == "tool" and "from calc import twice" in t["content"] for t in messages):
            steps[:0] = [[v] for v in views[1:]] + [[views[0]]]
        assert len(snapshots) < 19
        message = {"role": "assistant", "content": "Done."}
        if steps:
            calls = steps.pop(0)
            message = {"content": annotation if read("calc.py") in calls else "",
                       "tool_calls": [{"id": f"tool{n}", "type": "function",
                                       "function": {"name": name, "arguments": json.dumps(args)}}
                                      for n, (name, args) in enumerate(calls)]}
        return {"choices": [{"message": message, "finish_reason": "tool_calls" if "tool_calls" in message else "stop"}]}

    previous = Path.cwd()
    try:
        os.chdir(folder)
        result = cli.session("Fix twice on a new branch from main, run unittest and commit your changes.",
                             model="scripted", effort="high", transport=send, prefix=prefix, direct_git=True,
                             external_limits=True, record_decisions=True,
                             context_window=1048576, max_output_tokens=393216)
    finally:
        os.chdir(previous)
    assert not steps and result["stop"] == "answer"
    assert git("status", "--short") == b""
    assert git("rev-list", "--count", "HEAD").strip() == b"2"
    assert git("diff", "--name-only", "main..HEAD").strip() == b"calc.py"
    assert git("show", "HEAD:calc.py") == b"def twice(x):\n    return x * 2\n"
    trail = [m["content"] for rows in snapshots for m in rows if m["role"] == "tool"]
    for fragment in ("from calc import twice", "def twice", "self.assertEqual", "Ran 1 test"):
        assert any(fragment in body for body in trail), fragment
    assert any("exit 0" in body and "Ran 1 test" in body for body in trail)
    assert annotation not in str(result["decision_log"])
    counts = result["work_counters"]
    if counts.get("core160"):
        assert any("Local Git delivery verified" in body for body in trail)
    return {"calls": len(snapshots), "retained": any(m["role"] == "assistant" and m["content"] == annotation
                                                  for rows in snapshots for m in rows),
                "inspections": counts.get("turn_inspection_groups", 0), "malformed": counts.get("malformed_calls", 0),
                "patch": hashlib.sha256(git("diff", "main..HEAD")).hexdigest(), "outstanding": bool(result["outstanding"])}


def test_real_git_check_and_transport(tmp_path):
    single = simulate(tmp_path / "single", False)
    group = simulate(tmp_path / "group", True)
    assert group["retained"] and single["retained"]
    assert group["inspections"] == 1
    assert not group["malformed"] and not group["outstanding"]
    assert group["patch"] == single["patch"] and group["calls"] == single["calls"] - 2


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for mode in (False, True):
            print(mode, json.dumps(simulate(Path(tmp) / str(mode), mode)))


def test_terminal_staged_files_are_not_a_delivery(tmp_path, monkeypatch):
    folder = tmp_path / "checkout"
    folder.mkdir()
    prefix = ["env", "-i", f"PATH={Path(sys.executable).parent}:{os.defpath}", f"HOME={tmp_path}",
              "LANG=C.UTF-8", "GIT_CONFIG_NOSYSTEM=1", "PYTHONDONTWRITEBYTECODE=1"]

    def git(*args):
        return subprocess.check_output(prefix + ["git", *args], cwd=folder, timeout=12)

    git("init", "-q", "-b", "main")
    paths = ["first.txt", "second.txt", "third.txt"]
    for path in paths:
        (folder / path).write_text("before\n")
    git("add", "--", *paths)
    git("-c", "user.name=Sample", "-c", "user.email=user@example.invalid", "commit", "-qm", "Initial")
    monkeypatch.chdir(folder)
    commands = ["git switch -c feature", "echo updated | tee first.txt second.txt third.txt",
                "git add -- first.txt second.txt third.txt", "git diff --cached --stat", "git status --short"]
    requests = []

    def send(payload, timeout):
        requests.append(payload)
        assert len(requests) < 14
        assert "project_commit" not in {t["function"]["name"] for t in payload.get("tools", [])}
        if not commands:
            return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}
        tool = {"name": "project_run", "arguments": json.dumps({"command": commands.pop(0)})}
        return {"choices": [{"message": {"tool_calls": [{"id": "c", "type": "function", "function": tool}]},
                             "finish_reason": "tool_calls"}]}

    result = cli.session("Update the three text files on a new branch from main and commit your changes.",
                         model="scripted", effort="high", transport=send, prefix=prefix, direct_git=True,
                         external_limits=True, record_decisions=True)
    assert not commands
    assert git("diff", "--binary", "main", "HEAD") == b""
    assert git("diff", "--cached", "--name-only").decode().splitlines() == paths
    assert result["outstanding"] and result["work_counters"]["gap_git"] == 1
    assert "Local Git delivery verified" not in str(requests)

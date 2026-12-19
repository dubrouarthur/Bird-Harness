"""Offline timeout controls. Fixed replies, real temporary files and Python subprocesses.

Run with a clean Bird environment and the intended revision on PYTHONPATH.
No network, user files, long sleeps, external datasets or model requests.
"""
import csv
import os
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from birds import standalone


def observe(directory, seconds, failing, follow):
    # The first check is a real foreground command. The first handoff follows
    # a real edit. If requested, the fake model explicitly checks the new tree.
    commands, sent, notes = [], [], []
    original = standalone.Project.rpc

    def inspect(self, name, args):
        result = original(self, name, args)
        if name == "project_run":
            assert not result.get("timed_out")
            assert (args.get("directory") or "") == directory
            assert result["exit"] == int(failing and not commands)
            commands.append(args.get("timeout_s", 60))
        return result

    spec = {"command": "python3 -m unittest -q", "directory": directory}
    if seconds:
        spec["timeout_s"] = seconds
    path = (Path(directory) / "value.py").as_posix()
    actions = [("project_run", spec), ("project_write", {"path": path, "content": "value = 1\n"})]

    def transport(body, timeout):
        assert len(sent) < 10
        sent.append(1)
        if actions:
            move = actions.pop(0)
        elif follow and len(commands) == 1 and len(sent) > 3:
            move = "project_run", spec
        else:
            notes[:] = [m["content"] for m in body["messages"] if m["role"] == "user"]
            return {"choices": [{"message": {"content": "Hand off."}, "finish_reason": "stop"}]}
        name, args = move
        call = {"type": "function", "id": str(len(sent)), "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    old = Path.cwd()
    with tempfile.TemporaryDirectory() as folder, patch.object(standalone.Project, "rpc", inspect):
        try:
            os.chdir(folder)
            Path(directory).mkdir(exist_ok=True)
            Path(path).write_text(f"value = {int(not failing)}\n")
            (Path(directory) / "test_value.py").write_text(
                "import unittest, value\nclass Test(unittest.TestCase):\n"
                "    def test_value(self): self.assertEqual(value.value, 1)\n"
            )
            with redirect_stdout(StringIO()):
                result = standalone.session("Fix the value.", model="fixture", effort="high", prefix=[],
                                            transport=transport, max_steps=16)
            assert result["stop"] == "answer"
        finally:
            os.chdir(old)
    custom = seconds not in (0, 60)
    want = [seconds or 60] * (1 if custom and not follow else 2)
    open_check = int(bool(result["outstanding"]))
    notice = sum("explicit timeout" in item for item in notes)
    correct = commands == want and open_check == int(len(want) == 1) and notice == int(custom)
    return [directory or ".", seconds or "default", int(failing), int(follow),
            " ".join(map(str, commands)), len(sent), notice, open_check, int(correct)]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["folder", "timeout_requested", "first_failed", "allow_explicit_recheck",
                     "seconds_requested_per_command", "model_turns", "notices", "outstanding", "correct"])
    for directory in ("", "package"):
        for seconds in (0, 3, 60, 150):
            for failing in (False, True):
                for follow in (False, True):
                    writer.writerow(observe(directory, seconds, failing, follow))


if __name__ == "__main__":
    main()

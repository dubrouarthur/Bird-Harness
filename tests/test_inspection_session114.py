"""End-to-end inspection trace with real local tool executions and no provider."""
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("short", [True, False])
def test_review_during_inspection_not_at_stop(tmp_path, monkeypatch, short):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    prefix = "feature_" if short else "feature_configuration_setting_"
    Path("calc.py").write_text("n=1\n" + "".join(f"{prefix}{n} = {n}\n" for n in range(140)))
    git("add", "calc.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    script = [
        ("project_run", {"command": "git switch -c revision"}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "n=1", "new": "n=2"}]}),
    ]
    script.extend(("project_run", {"command": f"sed -n '{3*i+2},{3*i+4}p' calc.py"}) for i in range(7 if short else 32))
    turns = []
    observed = set()

    def send(payload, timeout):
        turns.append(1)
        assert len(turns) < 44
        for message in payload["messages"]:
            if message["role"] == "user" and "Review the current diff before more broad reading" in message["content"]:
                observed.add(message["content"])
                assert len(turns) >= (8 if short else 26)
        if not script:
            return {"choices": [{"message": {"content": "Review."}, "finish_reason": "stop"}]}
        name, args = script.pop(0)
        call = {"id": "p" + str(len(turns)), "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    report = cli.session("Fix calc on a new branch from main and commit your changes.",
                         model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    assert not script and len(observed) == 1, (len(script), len(observed), report.get("work_counters"), report.get("stop"))
    assert git("rev-parse", "HEAD") == git("rev-parse", "main") == base
    assert git("status", "--porcelain") == "M calc.py" and not git("diff", "--cached")

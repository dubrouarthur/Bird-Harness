"""End-to-end regression. Only the proposed model actions are synthetic."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

from birds import standalone


BASE = "python3 -m unittest -q test_base.py"
FOCUS = "python3 -m unittest -q test_new.py"


def git(*args):
    return subprocess.check_output(["git", *args], timeout=10).decode().strip()


@pytest.mark.parametrize("case", ["deliver", "old-fails", "new-fails", "wrong", "no-commit",
                                  "dirty", "background", "unrequested", "local"])
def test_revalidate_two_suites(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("LANG", "C.UTF-8")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("PATH", str(Path(sys.executable).parent)+":/usr/bin:/bin")
    git("init", "-q", "-b", "main")
    Path("quote.py").write_text("PRICE=10\n")
    intro = "import unittest, quote\nclass Test(unittest.TestCase):\n def test_price(self): "
    Path("test_new.py").write_text(intro+"self.assertEqual(quote.PRICE,20)\n")
    Path("test_base.py").write_text(intro+("self.assertEqual(quote.PRICE,10)\n" if case == "old-fails"
                                            else "self.assertGreater(quote.PRICE,0)\n"))
    Path("lines.txt").write_text("".join(f"{n}\n" for n in range(9)))
    git("add", "--", "quote.py", "test_base.py", "test_new.py", "lines.txt")
    git("-c", "user.name=Local", "-c", "user.email=test@example.invalid", "commit", "-qm", "Init")
    initial = git("rev-parse", "HEAD")
    if case == "dirty":
        Path("unrelated.txt").touch()
    ops = []
    def propose(command, **kw):
        ops.append(("project_run", dict(command=command, **kw)))
    propose("git switch -c fix-price")
    propose(BASE)
    value = "19" if case == "new-fails" else "20"
    ops.append(("project_edit", dict(path="quote.py", edits=[dict(old="PRICE=10", new="PRICE="+value)])))
    propose(FOCUS)
    for i in range(1, 8):
        propose(f"sed -n '{i}p' lines.txt")
    if case != "unrequested":
        propose(BASE+" -q" if case == "wrong" else BASE, **({"background": True} if case=="background" else {}))
    if case in ("deliver", "old-fails", "new-fails"):
        for cmd in ("git status --short", "git diff --stat", "git add -- quote.py", "git commit -m fix -- quote.py"):
            propose(cmd)
    plan = iter(ops)
    runs = []
    attempts = []
    rpc = standalone.Project.rpc
    def record(self, name, args):
        result = rpc(self, name, args)
        if name == "project_run":
            attempts.append(len(dispatched))
            runs.append((args["command"], result["exit"]))
        return result
    dispatched = []
    def model(payload, timeout):
        dispatched.append(True)
        op = next(plan, None)
        if not op:
            return dict(choices=[dict(message=dict(content="Finished."), finish_reason="stop")])
        call = dict(type="function", function=dict(name=op[0], arguments=op[1]))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    monkeypatch.setattr(standalone.Project, "rpc", record)
    standalone.session("Fix price." if case=="no-commit" else "Fix price on a new branch and commit your changes.",
                       transport=model, model="fixture", prefix=[], effort="high", external_limits=case != "local")
    print(case, [r for c,r in runs if c.startswith(BASE)], len(runs), git("diff","--name-only",initial,"HEAD"))
    assert [r for c,r in runs if c == FOCUS] == [int(case=="new-fails")]
    # A later, independently scheduled end-of-turn gate may recheck an
    # approved literal. It must not be confused with the original proposal.
    assert [r for (c,r),n in zip(runs, attempts) if c.startswith(BASE) and n <= min(len(ops),12)] == (
        [0, 0] if case=="deliver" else [0, 1] if case=="old-fails" else [0])
    if case == "deliver":
        assert git("diff", "--name-only", initial, "HEAD") == "quote.py"
        assert git("branch","--show-current") == "fix-price"
        assert git("rev-parse","main") == initial
        assert not git("status","--porcelain")
    else:
        assert git("rev-parse","HEAD") == initial

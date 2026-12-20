"""Use a disposable repository, real test runner, and fixed model proposals."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from birds import standalone


def git(*args):
    return subprocess.check_output(["git", *args], timeout=10).decode().strip()


@pytest.mark.parametrize("case", [
    "single", "pair", "sequential", "failing", "dirty", "foreign", "no-request", "local",
    "subset", "wrong-commit", "staged", "mixed", "mode", "extra", "duplicate", "index-after",
    "index-before", "tracked-after", "extra-after", "mode-after", "new-branch", "no-add", "after-add",
    "no-commit", "review-staged", "extra-command", "early-commit", "restaged", "hardlink",
])
def test_shell_delivery(tmp_path, monkeypatch, case):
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
    Path("test_price.py").write_text("import unittest, quote\nclass Test(unittest.TestCase):\n"
                                    " def test_price(self): self.assertEqual(quote.PRICE,20)\n")
    Path("lines.txt").write_text("".join(f"{n}\n" for n in range(9)))
    git("add", "--", "quote.py", "test_price.py", "lines.txt")
    git("-c", "user.name=Local", "-c", "user.email=test@example.invalid", "commit", "-qm", "Init")
    initial = git("rev-parse", "HEAD")
    if case == "dirty":
        Path("other.txt").touch()
    value = "19" if case == "failing" else "20"
    source = f"sed -i s/PRICE=10/PRICE={value}/ quote.py"
    test_edit = "echo ' def test_double(self): self.assertEqual(2*quote.PRICE,40)' >> test_price.py"
    single = case in {"single","index-before","index-after","extra-command","early-commit"}
    steps = [source]
    if case == "sequential":
        steps.append(test_edit)
    elif not single:
        steps[0] += " && " + test_edit
    steps[-1] += {"mode": " && chmod +x quote.py", "hardlink": " && ln quote.py .git/other",
                  "staged": " && git add -- quote.py test_price.py", "mixed":" && git add -- quote.py",
                  "extra": " && touch extra"}.get(case, "")
    test = "python3 -m unittest -q test_price.Test"
    paths = "quote.py" if single else "test_price.py quote.py"
    stage = {"subset":"quote.py","foreign":"quote.py lines.txt", "duplicate":"quote.py quote.py"}.get(case, paths)
    exact = "quote.py" if single else "quote.py test_price.py"
    commit = "git commit -m repair -- " + ("quote.py" if case == "wrong-commit" else exact)
    steps.extend(f"sed -n '{i}p' lines.txt" for i in range(1, 9))
    steps.append(test)
    if case == "extra-command":
        steps.append("cat lines.txt")
    elif case == "early-commit":
        steps.append(commit)
    else:
        steps.append("git status --short")
        if case != "review-staged":
            steps.append("git diff --stat")
        if case != "no-add":
            steps.append("git add -- "+stage)
        if case == "review-staged":
            steps.append("git diff --cached")
        if case != "no-commit":
            steps.append(commit)
    plan = iter(steps)
    history = []
    rpc = standalone.Project.rpc
    def record(self, name, args):
        result = rpc(self, name, args)
        if name == "project_run":
            history.append((args["command"], result["exit"]))
        if name == "git_receipt" and args.get("pending"):
            assert "quote.py" not in repr(result) and "test_price.py" not in repr(result)
        return result
    def model(payload, timeout):
        cmd = next(plan, None)
        if not cmd:
            return dict(choices=[dict(message=dict(content="Finished."), finish_reason="stop")])
        if cmd == commit or (case == "index-before" and cmd.startswith("git add")):
            if case == "index-after" or case == "index-before" and cmd.startswith("git add"):
                git("update-index", "--chmod=+x", "--", "quote.py")
            elif case == "after-add":
                git("update-index", "--add", "--cacheinfo", "100644,"+git("rev-parse","HEAD:lines.txt")+",other.txt")
            elif case == "restaged":
                git("update-index", "--cacheinfo", "100644,"+git("rev-parse","HEAD:lines.txt")+",quote.py")
            elif case == "tracked-after":
                Path("quote.py").write_text("PRICE=99\n")
            elif case == "extra-after":
                Path("other.txt").touch()
            elif case == "mode-after":
                Path("quote.py").chmod(0o755)
            elif case == "new-branch":
                git("switch", "-qc", "other")
        call = dict(type="function", function=dict(name="project_run", arguments=dict(command=cmd)))
        return dict(choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")])
    monkeypatch.setattr(standalone.Project, "rpc", record)
    standalone.session("Correct price." if case == "no-request" else "Fix it and commit your changes.",
                       transport=model, model="fixture", prefix=[], effort="high", external_limits=case != "local")
    if case not in ("tracked-after", "failing"):
        assert subprocess.run(test.split(), timeout=10, capture_output=True).returncode == 0
    checked = [code for cmd,code in history if cmd == test]
    added = [code for cmd,code in history if cmd.startswith("git add")]
    committed = [code for cmd,code in history if cmd.startswith("git commit")]
    print(case, "suite", checked, "add", added, "commit", committed)
    assert ("cat lines.txt",0) not in history
    if case in {"staged", "mixed", "mode", "extra", "no-request", "local", "dirty", "hardlink"}:
        assert not checked
    else:
        assert checked == ([1] if case == "failing" else [0])
    assert added == ([0] if case in {"single","pair","sequential","wrong-commit","index-after","tracked-after",
                     "extra-after","mode-after","new-branch","after-add","no-commit","restaged","review-staged"} else [])
    if case == "review-staged":
        assert ("git diff --cached", 0) in history
    if case in {"single","pair","sequential","review-staged"}:
        assert committed == [0]
        assert git("diff", "--name-only", initial, "HEAD").splitlines() == exact.split()
        assert not git("status", "--porcelain")
    else:
        assert not committed
        assert git("rev-parse", "HEAD") == initial

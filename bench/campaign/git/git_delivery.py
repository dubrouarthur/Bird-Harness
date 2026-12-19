"""Offline Git delivery panel. Run 'python -B git_delivery.py' with Bird Harness installed.

Only synthetic repositories are used. The scripted transport edits a disposable Git repository
once, then returns an unconditional success statement at every turn. A clean-room oracle checks
the committed files and branch contract, independently of Bird's receipt. No model is called.
The JSON output is a regression report, not a coding score. Exit 1 indicates a mismatch.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from birds import standalone

CASES = (
    "feature", "amend_feature", "current_branch", "requested_delete",
    "no_change", "no_branch", "detached", "amend_base", "diverged", "reverted",
    "unstaged", "partial_commit", "dirty_start", "existing_branch", "main_also_moved",
    "unrelated_commit", "wrong_content",
)
BASE_FILES = {"input": "seed", "legacy": "old"}
OUTPUT = {"result": "ready"}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], text=True, capture_output=True, check=True, timeout=10,
    ).stdout.strip()


def commit(files: dict[str, str], *, amend=False):
    for name, value in files.items():
        Path(name).write_text(value, encoding="utf-8")
    git("add", "--", *files)
    git("commit", *(["--amend"] if amend else []), "-m", "Record")


def simulate(case: str):
    if case == "no_change":
        return
    if case not in {"current_branch", "no_branch", "main_also_moved"}:
        if case == "existing_branch":
            git("checkout", "old-topic")
        elif case == "diverged":
            git("checkout", "-b", "topic", "HEAD~1")
            commit({"legacy": "old"})
        else:
            git("checkout", "-b", "topic")
    if case == "requested_delete":
        git("rm", "--", "legacy")
        git("commit", "-m", "Remove legacy")
    elif case == "unstaged":
        Path("result").write_text("ready", encoding="utf-8")
    elif case == "unrelated_commit":
        commit({"notes": "draft"})
    else:
        if case == "amend_feature":
            commit({"result": "draft"})
        commit({"result": "draft"} if case == "wrong_content" else OUTPUT,
               amend=case in {"amend_base", "amend_feature"})
        if case == "main_also_moved":
            git("checkout", "-b", "topic")
        elif case == "detached":
            git("checkout", "--detach")
        elif case == "reverted":
            git("revert", "--no-edit", "HEAD")
        elif case == "partial_commit":
            Path("extra").write_text("also", encoding="utf-8")
            git("add", "--", "extra")


def oracle(base, original, dirty, separate, expected):
    # Read actual committed blobs. An unrelated or empty patch must not stand in for delivery.
    current = git("rev-parse", "--abbrev-ref", "HEAD")
    if current == "HEAD" or dirty or base not in git("rev-list", "HEAD").splitlines()[1:]:
        return False, "history"
    if separate and (current in original or git("rev-parse", "main") != base):
        return False, "branch"
    if git("diff", "--name-only", "HEAD") or git("ls-files", "--others", "--exclude-standard"):
        return False, "workspace"
    tracked = git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
    actual = {name: git("show", "HEAD:" + name) for name in tracked}
    if actual != expected:
        return False, "content"
    return True, "complete"


def trial(case):
    git("init", "--quiet", "-b", "main")
    git("config", "user.name", "Regression")
    git("config", "user.email", "regression@example.invalid")
    git("config", "core.hooksPath", os.devnull)
    commit({"input": "seed"})
    commit({"legacy": "old"})
    git("branch", "old-topic")
    base = git("rev-parse", "HEAD")
    original = git("for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()
    if case == "dirty_start":
        Path("personal").write_text("leave intact", encoding="utf-8")
    dirty = bool(git("ls-files", "--others", "--exclude-standard"))
    separate = case != "current_branch"
    expected = BASE_FILES | OUTPUT
    task = "Create result containing ready."
    if case == "requested_delete":
        expected = {"input": "seed"}
        task = "Delete legacy."
    elif case == "partial_commit":
        expected["extra"] = "also"
        task += " Include extra containing also."
    if separate:
        task += " Use a new branch from main and leave main untouched."
    task += " Commit your changes."
    calls = 0

    def send(payload, timeout):
        nonlocal calls
        if calls == 0:
            simulate(case)
        calls += 1
        return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}

    result = standalone.session(task, transport=send, model="fixture", effort="default", prefix=[])
    passed, reason = oracle(base, original, dirty, separate, expected)
    allowed = result["stop"] == "answer" and not result["outstanding"] and result["answer"] == "Done."
    return {"scenario": case, "oracle_accept": passed, "reason": reason, "agent_accept": allowed, "turns": calls}


def main():
    rows = []
    for case in CASES:
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp), patch.dict(
            os.environ, {"HOME": tmp, "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1"}, clear=True
        ):
            rows.append(trial(case))
    fp = sum(not r["oracle_accept"] and r["agent_accept"] for r in rows)
    fn = sum(r["oracle_accept"] and not r["agent_accept"] for r in rows)
    print(json.dumps({"scope": "scripted-git-delivery", "scenarios": len(rows),
                      "false_accepts": fp, "false_rejections": fn, "results": rows}, indent=2))
    return int(bool(fp or fn))


if __name__ == "__main__":
    raise SystemExit(main())

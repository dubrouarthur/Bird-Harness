"""Offline check of one trusted Bird Harness checkout, with disposable Git repositories.

Usage from the repository root: python -B bench/campaign/random20/git_stress.py
The transport proposes fixed operations. No benchmark image, secret or inference is needed.
"""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile

# name, inspections after editing, ask for new branch, execute switch, start detached, fail test
CASES = [
    ("plain", 0, False, False, False, False),
    ("detached", 0, False, False, True, False),
    ("after-seven", 7, False, False, False, False),
    ("new-branch", 0, True, True, False, False),
    ("new-branch-seven", 7, True, True, False, False),
    ("new-branch-failing", 7, True, True, False, True),
    ("new-branch-skipped", 0, True, False, True, False),
]
TEST = "python3 -B -m unittest -q"
COMMIT = "git commit -m repair -- fixture.py"
FIELDS = ("version case inspections requested_branch switched start_detached "
          "proposed_shell executed_shell unittest_exit commit_exit head_changed "
          "main_unchanged worktree_clean patch_bytes patch_sha256 remaining_bytes "
          "stop outstanding detached_warning").split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(["git", *args], timeout=15, stderr=subprocess.DEVNULL)


def scenario(cli, version, case):
    name, inspections, requested, switch, detached, fail = case
    git("init", "-qb", "main")
    git("config", "core.hooksPath", "/dev/null")
    git("config", "commit.gpgsign", "false")
    Path("fixture.py").write_text("value = 1\n")
    Path("test_fixture.py").write_text("import unittest\nfrom fixture import value\n"
                                      "class T(unittest.TestCase):\n    def test_it(self): self.assertEqual(value,2)\n")
    git("add", "--", "fixture.py", "test_fixture.py")
    git("-c", "user.name=Seed", "-c", "user.email=test@example.invalid", "commit", "-qm", "seed")
    initial = git("rev-parse", "HEAD").decode().strip()
    if detached:
        git("checkout", "--detach", "-q")
    task = ("Fix the fixture. Create a new branch. Run the tests and commit your changes."
            if requested else "Fix the fixture. Run the tests and commit your changes.")
    actions = [("project_run", {"command": "git switch -c fix-fixture"})] if switch else []
    actions.append(("project_edit", {"path": "fixture.py", "edits": [
        {"old": "value = 1", "new": "value = 3" if fail else "value = 2"}]}))
    commands = [f"echo inspect-{i}" for i in range(inspections)]
    commands += [TEST, "git status --short", "git diff --stat", "git add -- fixture.py", COMMIT]
    actions.extend(("project_run", {"command": cmd}) for cmd in commands)
    proposed = []
    executed = {}
    original = cli.Project.rpc

    def rpc(self, method, args):
        answer = original(self, method, args)
        if method == "project_run":
            executed[args["command"]] = answer.get("exit")
        return answer

    def model(_request, _timeout):
        if not actions:
            return {"choices": [{"finish_reason": "stop", "message": {"content": "Done."}}]}
        action, args = actions.pop(0)
        if action == "project_run":
            proposed.append(args["command"])
        call = {"type": "function", "function": {"name": action, "arguments": args}}
        return {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [call]}}]}

    cli.Project.rpc = rpc
    try:
        result = cli.session(task, transport=model, model="fixture", effort="high",
                             prefix=[], external_limits=True)
    finally:
        cli.Project.rpc = original
    require(not actions, "Requested sequence incomplete")
    require(executed.get(TEST) == int(fail), "Unexpected unittest outcome")
    patch = git("diff", "--binary", initial, "HEAD")
    remaining = git("diff", "--binary", "HEAD")
    head_changed = git("rev-parse", "HEAD").decode().strip() != initial
    main_unchanged = git("rev-parse", "main").decode().strip() == initial
    clean = not git("status", "--porcelain")
    switched = git("branch", "--show-current").strip() == b"fix-fixture"
    require(switched == switch, "Branch switch failed")
    require(not switch or main_unchanged, "Unexpected change on original branch")
    require(bool(patch) == head_changed == clean and clean == (not remaining), "Unexplained Git state")
    if patch:
        require(git("diff", "--name-only", initial, "HEAD") == b"fixture.py\n", "Unexpected commit scope")
    require(not fail or not patch, "Failed test was followed by a commit")
    return dict(zip(FIELDS, [version, name, inspections, int(requested), int(switched), int(detached),
                              len(proposed), len(executed), executed[TEST], executed.get(COMMIT, "skipped"),
                              int(head_changed), int(main_unchanged), int(clean), len(patch),
                              sha256(patch).hexdigest(), len(remaining), result["stop"], int(bool(result["outstanding"])),
                              int("detached HEAD" in result["outstanding"])], strict=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, default=Path(__file__).resolve().parents[3])
    checkout = parser.parse_args().checkout.resolve()
    require((checkout/"birds/standalone.py").is_file(), "Expected a trusted checkout with birds/standalone.py")
    sys.path.insert(0, str(checkout))
    from birds import standalone
    require(Path(standalone.__file__).resolve().parent == checkout/"birds", "Unexpected checkout")
    output = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    output.writeheader()
    for case in CASES:
        with tempfile.TemporaryDirectory() as repo:
            original = Path.cwd()
            try:
                os.chdir(repo)
                output.writerow(scenario(standalone, standalone.VERSION, case))
            finally:
                os.chdir(original)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        env = dict(PATH=os.environ["PATH"], HOME=home, TMPDIR=home, LANG="C.UTF-8",
                   PYTHONDONTWRITEBYTECODE="1")
        os.environ.clear()
        os.environ.update(env)
        main()

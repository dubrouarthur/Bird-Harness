"""No inference. Actual host CLI with a scripted transport and a local stand-in for Go."""

import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def sample(head="current", cmd="go run . | head", **flags):
    return {
        "head": head,
        "made": [head],
        "last_run": dict(
            head=head, command=cmd, complete=True, ok=True, exit=0, **flags
        ),
        "check_evidence": {
            "old": {"runner": "go test", "status": "failed", "head": "previous"}
        },
    }


def observe(watch, project, gen):
    last = project["last_run"]
    args = {"command": last["command"], "directory": last.get("directory", "")}
    watch.observe(project, args, gen)


@pytest.mark.parametrize("runner", ["go run .", "cargo run", "dotnet run"])
@pytest.mark.parametrize("old", [True, False])
def test_examples_across_changes_are_never_proof(runner, old):
    w, mem = rules.DemonstrationWatch(), {}
    sent = []
    for gen in range(1, 10):
        p = sample(str(gen // 2), f"cd pkg && {runner} hidden_{gen} 2>&1 | tail -n 3")
        if not old:
            del p["check_evidence"]
        before = deepcopy(p)
        for _ in range(2):
            observe(w, p, gen)
            if note := w.hint(p, mem, gen, "en"):
                sent.append((gen, note))
            assert w.count == min(gen, 4)
        assert p == before
        assert not rules.current_test(p, p["head"])
        assert rules.retry(p, p["head"], subdirectories=True) is None
    assert len(sent) == 1 and sent[0][0] == 4
    assert "assertions" in sent[0][1]
    assert "hidden_" not in str(sent) + str(mem)
    assert not rules.first_check_hint(p, mem, 10, "project_run")


@pytest.mark.parametrize(
    "cmd",
    [
        "go test ./...",
        "go build .",
        "git status --short",
        "go run . && true",
        "cd ../../outside && go run .",
        "echo go run .",
        "cd /private && go run .",
        "go run . | tee out",
        "go run . | head; true",
        "go run .\ntrue",
    ],
)
def test_other_commands_dont_count(cmd):
    w = rules.DemonstrationWatch()
    for i in range(1, 7):
        observe(w, sample(cmd=cmd), i)
    assert w.count == 0


@pytest.mark.parametrize(
    "flag",
    [
        "background",
        "timed_out",
        "changed_during_run",
        "unverified",
        "capture_incomplete",
        "clipped",
        "truncated",
        "omitted",
        "error",
        "suite_issue",
        "empty_suite",
        "checked_tail",
    ],
)
def test_other_receipts_dont_count(flag):
    w = rules.DemonstrationWatch()
    for i in range(1, 6):
        observe(w, sample(**{flag: True}), i)
    assert w.count == 0


@pytest.mark.parametrize("status", ["failed", "unknown", "ok"])
def test_check_resets_even_when_stale_after_next_change(status):
    w = rules.DemonstrationWatch()
    p = sample("before")
    for gen in range(1, 4):
        observe(w, p, gen)
    assert w.count == 3
    q = sample("before", "go test ./...")
    row = q["check_evidence"]["old"]
    row.update(status=status, head="before")
    observe(w, q, 4)
    assert not w.count
    p = sample("after")
    p["check_evidence"] = q["check_evidence"]
    observe(w, p, 5)
    assert w.count == 1
    assert not w.hint(p, {}, 5, "en")


def test_only_latest_turn_no_duplicate_or_steering():
    w = rules.DemonstrationWatch()
    p = sample()
    for gen in range(1, 5):
        observe(w, p, gen)
    assert not w.hint(p, {}, 5, "fr")
    for flag in (
        "steer_seen",
        "partial",
        "finish_review",
        "build_test_hint",
        "example_test_hint",
        "delivery_review",
    ):
        assert not w.hint(p, {flag: 1}, 4, "fr")
    p["save_uncertain"] = True
    assert not w.hint(p, {}, 4, "fr")
    del p["save_uncertain"]
    assert "démonstrations" in w.hint(p, {}, 4, "fr")


@pytest.mark.parametrize(
    "allowed,lead",
    [(True, "plain"), (False, "plain"), (True, "error"), (True, "build_error")],
)
def test_cli_cross_revision_demos(tmp_path, monkeypatch, allowed, lead):
    repo = tmp_path / "repo"
    (repo / "pkg").mkdir(parents=True)
    monkeypatch.chdir(repo)
    go = tmp_path / "go"
    go.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = test ]; then echo "FAIL  demo [build failed]"; exit 1; fi\n'
        "printf 'Demo preview %s on a local project with no verification\\nEnd of preview\\n' \"$3\"\n"
    )
    go.chmod(0o700)
    env = {
        "PATH": f"{tmp_path}:{Path(sys.executable).parent}:{os.defpath}",
        "HOME": str(tmp_path),
        "LANG": "C.UTF-8",
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def git(*args):
        return subprocess.check_output(
            ["git", *args], env=env, text=True, timeout=10
        ).strip()

    git("init", "-q", "-b", "main")
    Path("pkg/demo.txt").write_text("start\n")
    git("add", "--", "pkg/demo.txt")
    git(
        "-c",
        "user.name=Demo",
        "-c",
        "user.email=demo@example.invalid",
        "commit",
        "-qm",
        "start",
    )
    original = git("rev-parse", "HEAD")
    actions = [("project_run", {"command": "git switch -c demo"})]
    if lead != "plain":
        actions.append(
            ("project_write", {"path": "pkg/demo.txt", "content": "first\n"})
        )
        if lead == "build_error":
            for pkg in ("one", "two", "three"):
                actions.append(("project_run", {"command": f"go build ./{pkg}"}))
        actions.append(("project_run", {"command": "go test ./... 2>&1 | tail -n 4"}))
    for h in ("amber", "silver", "copper"):
        actions.append(("project_write", {"path": "pkg/demo.txt", "content": h + "\n"}))
        for suffix in ("dark", "light"):
            actions.append(
                ("project_run", {"command": f"cd pkg && go run . {h}_{suffix} | head"})
            )
    prompts = []
    dispatched = []
    rpc = cli.Project.rpc

    def track(self, name, args):
        if name == "project_run":
            dispatched.append(args["command"])
        return rpc(self, name, args)

    def send(payload, timeout):
        turn = len(prompts)
        prompts.append(payload["messages"][-1].get("content", ""))
        assert turn < len(actions) + 9
        if turn >= len(actions):
            return {
                "choices": [
                    {"message": {"content": "Unverified."}, "finish_reason": "stop"}
                ]
            }
        name, args = actions[turn]
        call = {
            "id": f"tool{turn}",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", track)
    request = "Update the demo on a new branch from main and commit your changes."
    if not allowed:
        request += " Do not run tests."
    result = cli.session(
        request,
        model="fixture",
        effort="high",
        prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        transport=send,
        trajectory=tmp_path / "trace.json",
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    if lead != "plain":
        assert sum("failed check on an earlier revision" in t for t in prompts) == 1
        assert result["work_counters"]["tracked_checks"] == 1
        assert result["work_counters"]["stale_checks"] == 1
        assert result["work_counters"]["open_checks"] == 1
        assert bool(result["work_counters"].get("build_test_hint")) == (
            lead == "build_error"
        )
    assert dispatched == [a["command"] for t, a in actions if t == "project_run"]
    assert git("rev-parse", "HEAD") == original
    assert sum("Several demonstrations" in s for s in prompts) == int(allowed)
    assert result["work_counters"].get("demonstration_hint", 0) == int(allowed)
    assert result["outstanding"]


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"background": True},
        {"timed_out": True},
        {"exit": True},
        {"head": "foreign"},
        {"complete": False},
        {"capture_incomplete": True},
        {"command": "other"},
        {"directory": "other"},
        {"changed_during_run": True},
        {"unverified": True},
    ],
)
def test_build_reminder_only_reopens_for_matching_failed_check(change):
    import hashlib
    import json

    w = rules.DemonstrationWatch()
    p = sample("before", "go test ./...")
    last = p["last_run"]
    cmd = last["command"]
    last.update(exit=1, ok=False)
    last.update(change)
    key = hashlib.sha256(json.dumps(["", cmd]).encode()).hexdigest()[:32]
    row = {"status": "failed", "head": "before", "runner": "go test"}
    p["check_evidence"] = {key: row}
    w.observe(p, {"command": cmd}, 1)
    q = sample("after")
    q["check_evidence"] = p["check_evidence"]
    for gen in range(2, 6):
        observe(w, q, gen)
    mem = {"build_test_hint": 1}
    before = deepcopy(q)
    assert not w.hint(q, {**mem, "example_test_hint": 1}, 5, "fr")
    note = w.hint(q, mem, 5, "fr")
    assert bool(note) == (not change)
    if note:
        assert "échec sur une version antérieure" in note
    assert q == before and not w.hint(q, mem, 5, "fr")
    row["status"] = "ok"
    assert not w.hint(q, {"build_test_hint": 1}, 5, "en")

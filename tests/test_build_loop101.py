"""Successful builds do not verify behavior."""

import copy
import pytest
from birds.canvas import work_evidence as rules


def project(command):
    return {
        "head": "v1",
        "made": ["v1"],
        "last_run": {
            "head": "v1",
            "command": command,
            "ok": True,
            "complete": True,
            "exit": 0,
        },
    }


def check(state, mem, n):
    return rules.first_check_hint(state, mem, n, "project_run")


@pytest.mark.parametrize(
    "cmd,runner",
    [
        ("go run ./cmd/example", "go test"),
        ("go build ./...", "go test"),
        ("go list ./...", "go test"),
        ("cd pkg && go run .", "go test"),
        ("cargo run --example test_cli", "cargo test"),
        ("cargo build", "cargo test"),
        ("cargo check", "cargo test"),
        ("dotnet build", "dotnet test"),
        ("npm run build", "npm test"),
        ("pnpm build", "pnpm test"),
        ("yarn run build", "yarn test"),
    ],
)
def test_one_nudge_after_three_probes(cmd, runner):
    p, mem = project(cmd), {}
    original = copy.deepcopy(p)
    assert not check(p, mem, 4)
    assert not check(p, mem, 4)
    assert not check(p, mem, 5)
    text = check(p, mem, 6)
    assert runner in text and "example" not in text and "test_cli" not in text
    assert not any(check(p, mem, n) for n in range(7, 22))
    assert p == original
    assert not rules.current_test(p, "v1")
    assert mem["build_test_hint"] == 1


@pytest.mark.parametrize(
    "bad",
    [
        "go run . && go test ./...",
        "echo go run .",
        "go run .; rm file",
        "go run $(x)",
        "go test ./...",
        "cargo test",
        "pnpm test",
        "git status",
        "go run . | head",
        "go run .\ntrue",
        "go run ./a > out",
        "go run \x60echo .\x60",
        "go runner file",
        "sudo go run .",
    ],
)
def test_no_shell_inference(bad):
    p, mem = project(bad), {}
    assert not any(check(p, mem, n) for n in range(1, 7))
    assert not mem.get("build_test_hint")


@pytest.mark.parametrize(
    "delta,receipt,state",
    [
        ({"made": []}, {}, {}),
        ({"made": ["v0"]}, {}, {}),
        ({}, {"exit": 1}, {}),
        ({}, {"changed_during_run": True}, {}),
        ({}, {}, {"steer_seen": True}),
        ({}, {}, {"partial": "partial"}),
        ({}, {"unverified": True}, {}),
        ({"check_evidence": {"cmd": {"head": "v1", "status": "failed"}}}, {}, {}),
        ({}, {"head": "v0"}, {}),
        ({}, {}, {"steer_pending": True}),
        ({}, {"background": True}, {}),
        ({}, {"timed_out": True}, {}),
        ({}, {"directory": "../elsewhere"}, {}),
    ],
)
def test_require_evidence(delta, receipt, state):
    p = project("go run .")
    p.update(delta)
    p["last_run"].update(receipt)
    assert not any(check(p, state, n) for n in range(1, 7))
    assert not state.get("build_test_hint")


def test_no_transfer_between_revisions_or_workspaces():
    p, mem = project("go run ."), {}
    for n in range(1, 4):
        p["last_run"]["directory"] = "sub" + str(n)
        assert not check(p, mem, n)
    for n in range(4, 8):
        p["head"] = p["last_run"]["head"] = "v" + str(n)
        p["made"].append(p["head"])
        assert not check(p, mem, n)

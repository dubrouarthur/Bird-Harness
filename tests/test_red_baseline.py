"""One advisory when an actual pre-edit assertion remains untested on saved files."""

from copy import deepcopy

import pytest

from birds import standalone
from birds.canvas import work_evidence as ev

RED = "exit 1\nE   assert 2 == 3\n1 failed, 2 passed in 0.02s\n"
UNIT = "AssertionError: 2 != 3\nRan 1 test in 0.02s\n\nFAILED (failures=1)\n"
CMD = "python3 -m pytest -q test_secret.py"


def record(project, command=CMD, output=RED, cwd="", **delta):
    receipt = {
        "head": project["head"],
        "command": command,
        "directory": cwd,
        "complete": True,
        "exit": 1,
        "ok": False,
        **delta,
    }
    project["last_run"] = receipt
    ev.observe(project, {"command": command, "directory": cwd}, receipt, output)


def edited(**opts):
    project = {"head": "original"}
    record(project, **opts)
    project.update(head="after", made=["after"])
    return project


@pytest.mark.parametrize(
    ("cmd", "body"),
    [
        (CMD, RED),
        ("pytest -q", RED.replace("E   assert 2 == 3", "E   AssertionError")),
        ("python -m unittest -q", UNIT),
        ("pytest -q src/test_x.py::test_total", RED),
    ],
)
def test_one_advisory_only(cmd, body):
    project = edited(command=cmd, output=body)
    before = deepcopy(project)
    flags = {}
    text = ev.red_baseline_prompt(project, flags, "en")
    assert "pre-edit assertion failed" in text and "same command" in text
    assert "assertion a échoué" in ev.red_baseline_prompt(project, {}, "fr")
    assert not ev.red_baseline_prompt(project, flags, "en")
    assert project == before
    assert ev.pending(project, "after") and not ev.current_test(project, "after")
    assert cmd not in text and cmd not in str(project["red_origin"])
    assert "2 == 3" not in str(project) and "secret" not in text


@pytest.mark.parametrize(
    "changes",
    [
        {"complete": False},
        {"ok": True},
        {"exit": True},
        {"exit": 2},
        {"head": "other"},
        {"timed_out": True},
        {"unverified": True},
        {"omitted": True},
        {"empty_suite": True},
        {"changed_during_run": True},
        {"background": True},
        {"truncated": True},
        {"clipped": True},
        {"suite_issue": "bad"},
        {"output": "E assert 2 == 3\n1 error in 1.2s"},
        {"output": "ModuleNotFoundError: foo\n" + RED},
        {"output": "1 failed in 0.02s"},
        {"output": "x" * 8192 + RED},
        {"output": RED + "another message\n"},
        {"command": "pytest || true"},
        {"command": "cd sub && pytest"},
        {"command": "env A=1 pytest"},
        {"command": "pytest --collect-only"},
        {"command": "pytest -q | head"},
        {"command": "pytest", "output": UNIT},
        {"command": "python3 -m unittest", "output": RED},
    ],
)
def test_uncertain_reports_cannot_trigger_advice(changes):
    assert not ev.red_baseline_prompt(edited(**changes), {}, "en")


@pytest.mark.parametrize(
    "mode",
    [
        "same-head",
        "prior-turn",
        "overflow",
        "steer",
        "another-failure",
        "ambiguous",
        "new-pass",
        "no-change",
    ],
)
def test_clear_or_suppress_advice(mode):
    p = edited()
    mem = {}
    if mode == "same-head":
        p.update(head="original", made=["original"])
    if mode == "prior-turn":
        p = {
            "head": "after",
            "made": ["after"],
            "check_evidence": deepcopy(p["check_evidence"]),
        }
    if mode == "overflow":
        p["check_overflow"] = True
    if mode == "steer":
        mem["steer_seen"] = True
    if mode == "another-failure":
        record(p, command="pytest -q")
    if mode == "ambiguous":
        record(p, complete=False)
    if mode == "new-pass":
        record(p, exit=0, ok=True, output="1 passed in 0.02s")
    if mode == "no-change":
        p["made"] = []
    assert not ev.red_baseline_prompt(p, mem, "en")


def test_same_command_in_another_directory_does_not_clear():
    p = edited(cwd="module")
    record(p, cwd="another", exit=0, ok=True, output="3 passed in 0.01s")
    assert ev.red_baseline_prompt(p, {}, "en")
    record(p, cwd="./module", exit=0, ok=True, output="3 passed in 0.01s")
    assert not ev.red_baseline_prompt(p, {}, "en")


def test_real_loop_does_not_issue_a_command(monkeypatch):
    state = {"head": "original"}
    commands = []
    proposals = [
        ("project_run", {"command": CMD}),
        (
            "project_write",
            {"path": "maths.py", "content": "def add(a,b): return a+b\n"},
        ),
        ("project_run", {"command": CMD}),
    ]
    requests = []

    def rpc(self, kind, args):
        if kind == "head":
            return state.copy()
        if kind == "project_write":
            state["head"] = "new"
            return {**state, "output": "Saved."}
        assert kind == "project_run"
        commands.append(args["command"])
        red = state["head"] == "original"
        return {
            **state,
            "exit": 1 if red else 0,
            "timed_out": False,
            "output": RED.removeprefix("exit 1\n") if red else "3 passed in 0.1s\n",
        }

    def send(payload, timeout):
        requests.append(
            [m.get("content") or "" for m in payload["messages"] if m["role"] == "user"]
        )
        assert len(requests) <= 4
        if not proposals:
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        name, args = proposals.pop(0)
        tool = {
            "id": "trial",
            "type": "function",
            "function": {"name": name, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [tool]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(
        "Fix the sum.",
        transport=send,
        prefix=[],
        model="fixture",
        effort="high",
        external_limits=True,
    )
    assert commands == [CMD, CMD] and result["stop"] == "answer"
    assert all("pre-edit assertion failed" not in note for note in requests[1])
    assert sum("pre-edit assertion failed" in note for note in requests[2]) == 1
    assert sum("pre-edit assertion failed" in note for note in requests[3]) == 1
    assert not result["outstanding"]

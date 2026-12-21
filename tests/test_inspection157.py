"""Passive classification cannot run commands or promote a plan into execution evidence."""

from copy import deepcopy

import pytest

from birds import standalone
from birds.canvas import recovery_graph as graph, work
from birds.harness.agent import Step


PLAN = {"todos": [{"text": "private_plan", "status": "in_progress"}]}
READ = Step(2, "project_read", {"path": "private_file"})
OPTIONS = dict(test_gap=lambda: "", git_observation=work._git_observation)


def inspect(command, *, receipt=None, plan=None, background=False):
    args = {"command": command, "background": background}
    last = dict(head="r0", command=command.strip(), complete=True, ok=True, exit=0)
    last.update(receipt or {})
    project = {"head": "r0", "last_run": last}
    steps = [Step(1, "project_run", args), READ]
    if plan is not None:
        project["todos"] = PLAN["todos"]
        steps.append(Step(3, "todo_write", plan))
    before = deepcopy((project, steps))
    pair = graph.diagnose(project, {}, steps, **OPTIONS)
    assert pair[0] == graph.advice(project, {}, steps, **OPTIONS)
    assert before == (project, steps)
    assert "private_" not in str(pair)
    return pair


@pytest.mark.parametrize("command", [
    "git status --short && git branch --show-current",
    "git branch --show-current && git status --short", "git status -sb && ls",
    "git status --short --branch", "pwd && ls -al && git status --short && git diff --stat",
    "git rev-parse --abbrev-ref HEAD&&git status --porcelain", "ls -la", "git status --short\n",
    "\t git status -sb \t&&\t ls -la \n",
])
def test_inspections_never_repeat_commands(command):
    assert inspect(command, plan=PLAN) == (graph._REPRODUCE, "reproduce")


@pytest.mark.parametrize("command", [
    "git status &&", " && ls", "git status && && ls", "git status & ls", "git status || ls",
    "git status | head", "git status; ls", "git status\nls", "git status\r", "ls > private_file",
    "git status && git add .", "git diff --output=private_file", "git switch main", "pwd && pytest",
    "git branch private_file", "git diff $(pwd)", "ls -la /", "ls -la && ls && ls && pwd && ls",
    "pwd && git status && false", "echo git status", "ls # && git status", "git status \u00a0",
])
def test_unknown_compositions_abstain(command):
    assert inspect(command) == ("", "command")


def test_receipt_cannot_be_reconstructed_from_a_suite_or_a_command_fragment():
    assert inspect("git status && ls", receipt={"command": "ls"}) == ("", "receipt")
    assert inspect("git status", receipt={"omitted": 5}) == ("", "receipt")
    assert inspect("git status", background=True) == ("", "command")
    assert inspect("git status", receipt={"head": "prior"}) == ("", "receipt")


def test_plan_is_neither_observation_nor_delivery():
    plan = Step(1, "todo_write", PLAN)
    state = {"head": "r0", **PLAN}
    assert graph.diagnose(state, {}, [plan], **OPTIONS) == ("", "context")
    assert graph.diagnose({"head": "r0"}, {}, [READ, plan], **OPTIONS) == ("", "action")
    assert inspect("ls", plan={**PLAN, "other": True}) == ("", "action")
    assert inspect("ls", plan={"todos": []}) == ("", "action")
    plan.flags = ["private_flag"]
    assert graph.diagnose(state, {}, [READ, plan], **OPTIONS) == ("", "action")


def test_grouped_reads_after_composed_inspection_and_plan(monkeypatch):
    actions, packets = [], []
    batches = [
        [("project_run", {"command": "git status --short && git branch --show-current\n"})],
        [("project_read", {"path": "lib.py"}), ("project_read", {"path": "test_lib.py"})],
        [("todo_write", PLAN)],
    ]

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r0"}
        if kind == "git_receipt":
            return dict(head="r0", status="clean", oid="a" * 40, branch="main", changed=False)
        actions.append(kind)
        if kind == "project_read":
            return dict(head="r0", output="Total lines: 1\n1: private_name = True\n")
        assert kind == "project_run"
        return dict(head="r0", exit=0, timed_out=False, output="main\n")

    def send(payload, timeout):
        i = len(packets)
        packets.append(payload["messages"][-1].get("content", ""))
        if i >= len(batches):
            return {"choices": [{"finish_reason": "length", "message": {"content": None}}]}
        calls = [{"id": f"call_{i}_{j}", "type": "function", "function": {"name": name, "arguments": args}}
                 for j, (name, args) in enumerate(batches[i])]
        return {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": calls}}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(
        "Fix the boundary. Change only lib.py. Leave the existing tests untouched. "
        "Use Python 3 and its standard library. Run python3 -m unittest -q and check the requested edge cases. "
        "Commit your changes on the current branch. Leave a clean working tree. Do not push.",
        model="fixture", effort="default", transport=send, prefix=["fake"], external_limits=True,
    )
    assert result["stop"] == "empty_output" and len(packets) == len(batches) + 2
    assert graph._REPRODUCE in packets[-1] and "private_" not in packets[-1]
    assert actions == ["project_run", "project_read", "project_read"]

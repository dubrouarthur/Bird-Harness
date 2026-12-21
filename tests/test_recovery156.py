"""Only refine the already budgeted empty length retry in an external Git task."""

from copy import deepcopy

import pytest

from birds import standalone
from birds.canvas import recovery_graph as graph, work
from birds.harness.agent import Step

TASK = ("Fix the boundary. Change only lib.py. Leave the existing tests untouched. "
        "Use Python 3 and its standard library. Run python3 -m unittest -q and check the requested edge cases. "
        "Commit your changes on the current branch. Leave a clean working tree. Do not push.")
READ = ("project_read", {"path": "lib.py"})
SAVE = ("project_write", {"path": "lib.py", "content": "private_write = True"})
STATUS = ("project_run", {"command": "git status --short"})
CHECK = ("project_run", {"command": "python3 -m unittest -q"})


def trial(monkeypatch, actions, *, task=TASK, external=True, reason="length", failure=False):
    prompts, observed = [], []
    head = "r0"

    def rpc(self, name, args):
        nonlocal head
        if name == "head":
            return {"head": head}
        if name == "git_receipt":
            return dict(head=head, status="clean" if head == "r0" else "dirty",
                        oid="a" * 40, branch="main", changed=False)
        observed.append(name)
        if name == "project_read":
            return dict(head=head, output="Total lines: 1\n1: private_read = 1\n")
        if name == "project_write":
            head = "r1"
            return dict(head=head, output="Saved.")
        assert name == "project_run"
        report = "Ran 1 test in 0.01s\n\nOK\n" if args == CHECK[1] else ""
        return dict(head=head, output=report, exit=int(failure), timed_out=False)

    def send(payload, timeout):
        index = len(prompts)
        prompts.append(payload["messages"][-1].get("content", ""))
        if index >= len(actions):
            return {"choices": [{"finish_reason": reason, "message": {"content": ""}}]}
        name, args = actions[index]
        fn = {"id": f"x{index}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [fn]}}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session(task, model="fixture", effort="default", prefix=["fake"],
                                external_limits=external, transport=send)
    assert observed == [name for name, _ in actions]
    assert len(prompts) == len(actions) + 2
    assert result["stop"] == "empty_output"
    assert "private_" not in prompts[-1]
    return prompts[-1]


@pytest.mark.parametrize("actions, expected", [
    ([READ], graph._REPRODUCE), ([STATUS, READ], graph._REPRODUCE),
    ([READ, SAVE], graph._CHECK), ([STATUS, SAVE, CHECK], graph._REVIEW),
])
def test_one_retry_and_no_dispatch(monkeypatch, actions, expected):
    assert expected in trial(monkeypatch, actions)


@pytest.mark.parametrize("actions, options", [
    ([], {}), ([READ], {"external": False}), ([READ], {"reason": "think_budget"}),
    ([READ], {"task": "Fix this and commit. Do not run tests."}),
    ([READ], {"task": "Fix this and commit."}),
    ([SAVE, CHECK], {"failure": True}), ([CHECK], {}),
    ([("project_run", {"command": "git add lib.py"})], {}),
])
def test_abstains(monkeypatch, actions, options):
    prompt = trial(monkeypatch, actions, **options)
    assert not any(text in prompt for text in (graph._CHECK, graph._REVIEW, graph._REPRODUCE))


@pytest.mark.parametrize("project, mem, step", [
    ({"save_error": True}, {}, {}), ({"save_uncertain": True}, {}, {}),
    ({"external_revision_seen": True}, {}, {}), ({"made": ["r1"]}, {}, {}),
    ({"last_run": {"command": "private_cmd"}}, {}, {}), ({}, {"steer_seen": True}, {}),
    ({}, {"runs_refused": 1}, {}), ({}, {}, {"flags": ["risk"]}),
    ({}, {}, {"decision": "deny"}), ({}, {}, {"error": "private_error"}),
])
def test_no_effect_on_conflicting_or_risky_states(project, mem, step):
    state = {"head": "r0", **project}
    before = deepcopy(state), deepcopy(mem)
    steps = [Step(1, *READ, **step)]
    assert graph.advice(state, mem, steps, test_gap=lambda: "", git_observation=work._git_observation) == ""
    assert before == (state, mem)

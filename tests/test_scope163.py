"""Default session checks with a scripted provider and worker."""

import json

import pytest

from birds import standalone
from birds.canvas import work_evidence as rules
from birds.canvas.check_binding import BindingReview, selection_gap

GOOD = "Ran 1 test in 0.001s\n\nOK\n"
BAD = "Ran 1 test in 0.001s\n\nFAILED (failures=1)\n"
CHAIN = "python -m compileall . && python -m unittest"


def run_session(monkeypatch, reports):
    sent = []
    calls = iter(reports)

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "a"}
        assert kind == "project_run"
        sent.append(args["command"])
        output, code = reports[args["command"]]
        return {"head": "a", "output": output, "exit": code, "timed_out": False}

    def send(payload, timeout):
        command = next(calls, None)
        if not command:
            return {"choices": [{"message": {"content": "All passed."}, "finish_reason": "stop"}]}
        call = {"id": f"run{len(sent)}", "type": "function",
                "function": {"name": "project_run", "arguments": {"command": command}}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    result = standalone.session("Run all tests.", model="fixture", effort="default",
                                prefix=["fake"], transport=send)
    assert sent == list(reports)
    return result


def test_chained_failure_survives_inspection_after_earlier_green(monkeypatch):
    result = run_session(monkeypatch, {"python3 -m unittest": (GOOD, 0), CHAIN: (BAD, 1),
                                       "pwd": ("/workspace", 0)})
    assert "failed" in result["outstanding"] == result["answer"]


def test_discovery_satisfies_full_request(monkeypatch):
    result = run_session(monkeypatch, {"python3 -m unittest discover": (GOOD, 0)})
    assert not result["outstanding"] and result["answer"] == "All passed."


def observe(p, cmd, output, code=0, directory=""):
    args = {"command": cmd, "directory": directory}
    receipt = dict(args, head="a", complete=True, ok=not code, exit=code)
    rules.observe(p, args, receipt, output)
    return receipt


@pytest.mark.parametrize("cmd,red,green", [
    (CHAIN, BAD, GOOD),
    ("make build && pytest -q", "1 failed in 0.01s", "1 passed in 0.01s"),
])
def test_failure_is_private_and_never_grants_replay_or_a_pass(cmd, red, green):
    p = {"head": "a"}
    observe(p, cmd, red, 1)
    row, = rules.pending(p, "a")
    assert row["status"] == "failed" and "command" not in row
    assert cmd not in json.dumps(p) and not rules.retry(p, "b", subdirectories=True)
    observe(p, cmd, green, directory="other")
    observe(p, cmd, "")
    assert rules.pending(p, "a")
    observe(p, cmd, green)
    assert not rules.pending(p, "a")
    assert not any(row.get("confirmed_summary") for row in p["check_evidence"].values())


@pytest.mark.parametrize("cmd", ["echo 'build && pytest -q'", "cd /private && pytest", "make && pytest | tail"])
def test_ambiguous_chain_does_not_imply_a_test(cmd):
    p = {"head": "a"}
    observe(p, cmd, "1 failed in 0.01s", 1)
    assert not p.get("check_evidence")


@pytest.mark.parametrize("command,directory,full", [
    ("python3 -m unittest discover", "", True),
    ("python -B -m unittest discover -v", ".", True),
    ("python3 -m unittest discover", "pkg", False),
    ("python3 -m unittest discover -s pkg", "", False),
    ("python3 -m unittest discover -p test_one.py", "", False),
    ("python3 -m unittest -q discover", "", False),
    ("pytest discover", "", False),
])
def test_full_scope_independent_of_replay_and_applies_binding_review(command, directory, full):
    p = {"head": "a"}
    receipt = observe(p, command, GOOD if "unittest" in command else "1 passed", directory=directory)
    row, = p["check_evidence"].values()
    assert row["confirmed_summary"] and bool(selection_gap([row])) is not full
    assert "command" not in row and not rules.replayable(receipt)
    assert not rules.retry(p, "b", subdirectories=True)
    review = BindingReview()
    review.observe("x", "y", saved=("1", "app.py", "def calc(): return 1"))
    review.observe("y", "a", saved=("2", "test_app.py", "def calc(): return 2\ndef test_calc(): assert calc() == 2"))
    assert bool(review.issue("a", row)) is full


def test_short_circuited_python_build_keeps_script_diagnostic_only():
    p = {"head": "a"}
    observe(p, CHAIN, "Traceback (most recent call last):\nValueError: bad input\n", 1)
    assert rules.diagnostic(p, "en")
    assert not p.get("check_evidence")


def test_clean_chain_alone_never_confirms_suite():
    p = {"head": "a"}
    observe(p, CHAIN, GOOD)
    assert not p.get("check_evidence")

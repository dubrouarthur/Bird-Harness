import hashlib
import json
from time import monotonic

import pytest

from birds.harness.terminal_agent import solve
from birds.harness.terminal_review import Evidence, Outcome, Review


def reply(command):
    return {"finish_reason": "tool_calls", "message": {"role": "assistant", "tool_calls": [
        {"id": "id", "type": "function", "function": {
            "name": "bash", "arguments": json.dumps({"command": command})}}]}}


def test_final_edit_breaks_earlier_check_only_revalidate_affected_scope(tmp_path):
    """The provider is scripted. The two file checks and their digests are real."""
    import subprocess
    import sys

    for name in ("encode", "decode"):
        (tmp_path / f"{name}.py").write_text("def identity(x): return x\n")

    def snapshot(name):
        return hashlib.sha256((tmp_path / f"{name}.py").read_bytes()).hexdigest()

    checked = []

    def verify(name, timeout):
        checked.append(name)
        digest = snapshot(name)
        code = f"from {name} import identity\nassert identity(4) == 4"
        proc = subprocess.run([sys.executable, "-B", "-c", code], cwd=tmp_path, timeout=timeout,
                              capture_output=True, check=False, env={})
        return Evidence(digest, Outcome.FAIL if proc.returncode else Outcome.PASS)

    review = Review(["encode", "decode"], fingerprint=snapshot, verify=verify)
    for name in review.checks:
        review.record(name, verify(name, 5))
    checked.clear()
    commands = iter(["later edit", "echo BIRD_TASK_COMPLETE", "repair", "echo BIRD_TASK_COMPLETE"])
    observations = []

    def query(messages, tools):
        observations.append(messages)
        return reply(next(commands))

    def execute(command, timeout):
        if command in ("later edit", "repair"):
            suffix = " + 1" if command == "later edit" else ""
            (tmp_path / "encode.py").write_text(f"def identity(x): return x{suffix}\n")
        return {"returncode": 0, "output": command.removeprefix("echo ")}

    out = solve("exercise", execute=execute, query=query, review_checks=review)
    assert checked == ["encode", "encode"]
    assert out["stop"] == "answer" and out["review"] == out["check_gap"] == 1
    assert out["local_checks"] == 2 and "reward" not in out
    assert "encode failed" in observations[2][-1]["content"]
    assert "decode" not in observations[2][-1]["content"]
    with pytest.raises(ValueError):
        solve("new", execute=execute, query=query, review_checks=review)


@pytest.mark.parametrize("outcome", (Outcome.FAIL, Outcome.INCOMPLETE))
def test_persistent_failure_does_not_spend_another_run_or_claim_success(outcome):
    review = Review(["public"], fingerprint=lambda name: "0" * 64,
                    verify=lambda name, t: Evidence("0" * 64, outcome))
    out = solve("review", query=lambda *_: reply("echo BIRD_TASK_COMPLETE"), review_checks=review,
                execute=lambda *_: {"returncode": 0, "output": "BIRD_TASK_COMPLETE"})
    assert out["calls"] == 2 and out["local_checks"] == 1
    assert out["review"] == 1 and out["stop"] == "unverified"


def test_workspace_change_during_test_disallows_success_and_expired_budget_runs_nothing():
    hashes = iter(["0"*64, "1"*64])
    review = Review(["check"], fingerprint=lambda _: next(hashes),
                    verify=lambda name, t: Evidence("0"*64, Outcome.PASS))
    assert "changed" in review.inspect(monotonic()+10)
    r = Review(["check"], fingerprint=lambda _: "0"*64, verify=None)
    assert "incomplete" in r.inspect(monotonic()-1) and not r.runs


def test_reject_unknown_labels_and_untrusted_state():
    for invalid in [[], ["a", "a"], ["check; rm"], ["check\nsecret"], ["x"*50]]:
        with pytest.raises(ValueError):
            Review(invalid, fingerprint=None, verify=None)
    with pytest.raises(ValueError):
        Evidence("not a digest", Outcome.PASS)
    review = Review(["public"], fingerprint=lambda _: "0"*64, verify=lambda *_: True)
    with pytest.raises(ValueError):
        review.inspect(monotonic()+5)
    with pytest.raises(ValueError):
        review.record("unregistered", Evidence("a"*64, Outcome.PASS))


def test_delivery_callback_cannot_approve_a_different_revision():
    key = ["a" * 64]
    review = Review(["public"], fingerprint=lambda _: key[0],
                    verify=lambda name, t: Evidence(key[0], Outcome.PASS))

    def delivery():
        key[0] = "b" * 64
        return False

    assert "changed" in review.inspect(monotonic()+10, delivery)


def test_one_review_explains_every_gap():
    review = Review(["left", "right"], fingerprint=lambda _: "a"*64,
                    verify=lambda name, t: Evidence("a"*64, Outcome.FAIL))
    text = review.inspect(monotonic()+10, lambda: True)
    assert all(gap in text for gap in ["left failed", "right failed", "delivery incomplete"])


@pytest.mark.parametrize("receipt", [{"timed_out": True}, {"capture_incomplete": True},
                                    {"exception_info": "interrupted"}])
def test_interrupted_batch_does_not_dispatch_followup_writes(receipt):
    group = reply("prepare")
    second = reply("write")["message"]["tool_calls"][0]
    second["id"] = "next"
    group["message"]["tool_calls"].append(second)
    commands = []
    history = []

    def query(messages, tools):
        history.append(messages)
        return group if len(history) == 1 else reply("echo BIRD_TASK_COMPLETE")

    def execute(command, timeout):
        commands.append(command)
        if command == "prepare":
            return {"output": "", "returncode": 0, **receipt}
        return {"output": "BIRD_TASK_COMPLETE", "returncode": 0}

    report = solve("exercise", execute=execute, query=query)
    assert commands == ["prepare", "echo BIRD_TASK_COMPLETE"]
    assert report["skipped"] == 1 and report["runs"] == 2
    assert history[1][-1]["tool_call_id"] == "next"
    assert not json.loads(history[1][-1]["content"])["executed"]


def test_small_window_reserves_recovery_before_first_request():
    from birds.harness.native_terminal import run
    from birds.harness.shell_format import ShellFormat

    fmt = ShellFormat("s", {"type": "function", "function": {"name": "bash"}}, "echo END")
    assert run("x"*3980, query=None, execute=None, shell=fmt,
               window_chars=4096)["stop"] == "context_limit"


def test_task_profile_matches_the_actual_runner_and_preserves_task():
    def model(history, schema):
        assert history[1]["content"].startswith("Fix the library\n")
        assert "import location" in history[1]["content"] and "python -m pytest" in history[1]["content"]
        assert "/bin/sh" in history[1]["content"] and "POSIX" in schema[0]["function"]["description"]
        assert "Recheck" in history[1]["content"]
        return reply("echo BIRD_TASK_COMPLETE")

    result = solve("Fix the library", execute=lambda *_: {"returncode": 0, "output": "BIRD_TASK_COMPLETE"},
                   query=model, interpreter="sh", python_project=True)
    assert result["stop"] == "answer"
    with pytest.raises(ValueError):
        solve("Fix", execute=None, query=None, interpreter="other")

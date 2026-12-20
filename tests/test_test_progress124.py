"""One opportunity to change the next action. No change to tool rights or grades."""
import copy
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def feed(p, cmd="python -m unittest -q", n=4, **kwargs):
    receipt = {"head": p["head"], "command": cmd, "complete": True, "ok": True, "exit": 0, **kwargs}
    p["last_run"] = receipt
    rules.observe(p, {"command": cmd}, receipt, f"Ran {n} tests in 0.001s\n\nOK\n", long_repository=True)


def growing():
    p = {"head": "base"}
    feed(p)
    p.update(head="after", made=["after"])
    feed(p, n=5)
    return p


def views(n=4):
    p = {"head": "after", "made": ["after"]}
    for index in range(n):
        feed(p, f"pytest -q private_{index}.py | tail -1")
    return p


def test_larger_green_suite_is_not_proof_of_new_coverage():
    p, mem = growing(), {}
    old = copy.deepcopy(p)
    note = rules.review_test_progress(p, mem, lambda _: pytest.fail("unnecessary Git probe"))
    assert "5 passing tests, up from 4" in note and "neighboring" in note
    assert not rules.review_test_progress(p, mem, lambda _: True)
    assert p == old and mem == {"growth_review": 1}


@pytest.mark.parametrize("key", ["pre_edit_hint", "behavior_probe", "contrast_same", "contrast_drop", "filter_review"])
def test_no_repeat_when_coverage_already_raised(key):
    assert not rules.review_test_progress(growing(), {key: 1}, lambda _: True)


@pytest.mark.parametrize("build", [growing, views])
@pytest.mark.parametrize("key", ["error", "timed_out", "changed_during_run", "background", "unverified",
                                  "capture_incomplete", "empty_suite", "truncated", "suite_issue"])
def test_no_weak_observation(build, key):
    p = build()
    p["last_run"][key] = True
    assert not rules.review_test_progress(p, {}, lambda _: pytest.fail("stale"))


@pytest.mark.parametrize("build", [growing, views])
@pytest.mark.parametrize("key", ["partial", "steer_pending", "steer_seen", "asset_recovery", "read_retry_only",
                                  "resuming_empty", "finish_review", "delivered_at_limit"])
def test_recovery_precedes_advice(build, key):
    assert not rules.review_test_progress(build(), {key: 1}, lambda _: pytest.fail("recovery"))


@pytest.mark.parametrize("status", [True, False, None, "after_commit"])
def test_single_live_probe_no_replay_no_output_leak(status):
    p, mem, probes = views(), {}, []
    old = copy.deepcopy(p)
    for i in range(2):
        result = rules.review_test_progress(p, mem, lambda head: probes.append(head) or status)
        assert bool(result) == (status is True and not i)
        assert "private" not in result
    assert probes == ["after"] and p == old


def test_only_distinct_same_revision_and_no_current_failures():
    p = views(3)
    for _ in range(4):
        feed(p, "pytest -q private_2.py | tail -1")
    assert not rules.review_test_progress(p, {}, lambda _: pytest.fail("repeats"))
    p["head"] = "new"
    p["made"].append("new")
    feed(p, "pytest -q next.py | tail -1")
    assert not rules.review_test_progress(p, {}, lambda _: pytest.fail("stale"))
    p = views(5)
    next(iter(p["check_evidence"].values()))["status"] = "failed"
    assert not rules.review_test_progress(p, {}, lambda _: pytest.fail("priority"))


@pytest.mark.parametrize("mode", ["filters", "growth", "forbidden"])
def test_real_git_and_unittest_observations(tmp_path, monkeypatch, mode):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    code = "import unittest\nclass Test(unittest.TestCase):\n"
    four = code + "".join(f"    def test_{n}(self): self.assertTrue(True)\n" for n in range(4))
    (tmp_path / "test_demo.py").write_text(four)
    git("add", "test_demo.py")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    suite = "python3 -m unittest -q"
    def run(command):
        return ("project_run", {"command": command})
    actions = [run("git switch -c demo")]
    if mode == "growth":
        actions.append(run(suite))
    actions.append(("project_write", {"path": "test_demo.py", "content": four +
                                      "    def test_redundant(self): self.assertTrue(True)\n"}))
    if mode == "growth":
        actions.append(run(suite))
    else:
        actions.extend(run(f"{suite} test_demo.Test.test_{n} 2>&1 | tail -1") for n in range(4))
    turns = []
    def send(payload, timeout):
        turns.append(payload["messages"])
        assert len(turns) <= 14
        if not actions:
            return {"choices": [{"message": {"content": "Incomplete."}, "finish_reason": "stop"}]}
        name, args = actions.pop(0)
        call = {"id": f"p{len(turns)}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    task = "Fix demo on a new branch from main and commit your changes."
    if mode == "forbidden":
        task += " Do not rerun tests."
    report = cli.session(task, model="fixture", effort="high", prefix=["env"], transport=send, external_limits=True)
    stats = report["work_counters"]
    assert not actions and report["outstanding"] and git("rev-parse", "HEAD") == base
    assert git("status", "--short").endswith("test_demo.py") and not git("diff", "--cached")
    assert stats.get("filter_review", 0) == int(mode == "filters")
    assert stats.get("growth_review", 0) == int(mode == "growth")
    if mode != "growth":
        assert stats["open_checks"] == 4
    if mode != "forbidden":
        marker = "Several checks on these files" if mode == "filters" else "5 passing tests, up from 4"
        assert any(marker in m.get("content", "") for turn in turns for m in turn if m["role"] == "user")

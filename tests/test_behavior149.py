"""One advisory on a direct pass, without validating or replaying old probes."""
import copy
import os
import subprocess
import sys

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules

OLD = "python3 -m pytest -q tests/test_old.py | tail -1"
NEW = "pytest tests/test_new.py -v"


def feed(p, scopes, cmd, **facts):
    receipt = {"command": cmd, "head": p["head"], "complete": True, "ok": True, "exit": 0, "directory": ""}
    receipt.update(facts)
    p["last_run"] = receipt
    rules.observe(p, {"command": cmd}, receipt, "4 passed in 0.1s\n", long_repository=True)
    rules.remember_probe_scope(p, scopes)


def sample(*, old=OLD, new=NEW, changed=False, current=False):
    scopes = {}
    p = {"head": "before", "made": ["before"]}
    if changed:
        feed(p, scopes, old.split(" |")[0], changed_during_run=True)
    else:
        feed(p, scopes, old, checked_tail=True)
    if not current:
        p["head"] = "after"
        p["made"].append("after")
    feed(p, scopes, new)
    return p, scopes


@pytest.mark.parametrize("changed", [False, True])
@pytest.mark.parametrize("lang", ["fr", "en"])
def test_one_question_keeps_stale_result_outstanding(changed, lang):
    p, scopes = sample(changed=changed)
    mem = {}
    before = copy.deepcopy(p)
    note = rules.behavior_probe(p, mem, scopes=scopes, lang=lang)
    assert ("cas voisin" if lang == "fr" else "nearby input") in note
    assert "test_old" not in note and "test_new" not in note
    assert mem == {"behavior_probe": True, "behavior_stale_sent": 1}
    assert not rules.behavior_probe(p, mem, scopes=scopes)
    assert p == before and not rules.current_test(p, "after")
    assert len(rules.pending(p, "after")) == 1
    assert not rules.retry(p, "after", subdirectories=True)


@pytest.mark.parametrize("old", [
    "pytest tests/test_new.py | tail", "python -m pytest -q tests/test_new.py | tail -5",
    "pytest tests/test_new.py -v | tail", "pytest | tail",
    "pytest tests/test_old.py | head", "pytest tests/test_old.py | tail && true",
    "pytest -q tests/test_old.py -v | tail",
])
def test_same_or_ambiguous_selection(old):
    p, scopes = sample(old=old)
    mem = {}
    assert not rules.behavior_probe(p, mem, scopes=scopes)
    assert mem == {"behavior_block_stale": 1}


@pytest.mark.parametrize("state,reason", [
    ({"status": "failed"}, "failure"), ({"regression": True}, "failure"),
    ({"baseline": "prior"}, "baseline"), ({"status": "conflict"}, "stale"),
    ({"status": "coverage"}, "stale"), ({"required_passes": 1}, "stale"),
    ({"pytest_coverage": (1, 0)}, "stale"), ({"assertion_failed": True}, "stale"),
    ({"partial_output": True}, "stale"), ({"needs_summary": True}, "stale"),
    ({"head": None}, "stale"), ({"head": "after"}, "current"),
])
def test_no_promotion_or_advice_on_conflict(state, reason):
    p, scopes = sample()
    next(iter(p["check_evidence"].values())).update(state)
    before = copy.deepcopy(p)
    mem = {}
    assert not rules.behavior_probe(p, mem, scopes=scopes)
    assert mem == {"behavior_block_" + reason: 1}
    assert p == before


def test_replaced_or_imported_evidence_never_qualifies():
    p, scopes = sample()
    assert not rules.behavior_probe(p, {})
    assert not rules.behavior_probe(copy.deepcopy(p), {}, scopes=scopes)
    for k, row in list(p["check_evidence"].items()):
        p["check_evidence"][k] = dict(row)
        assert not rules.behavior_probe(p, {}, scopes=scopes)
        p["check_evidence"][k] = row


@pytest.mark.parametrize("flag", [
    "pre_edit_hint", "growth_review", "delivery_review", "finish_review",
    "filter_review", "gates", "partial", "resuming_empty", "steer_pending",
    "steer_seen", "asset_recovery", "read_retry_only", "delivered_at_limit",
])
def test_no_extra_question_after_other_review_or_recovery(flag):
    p, scopes = sample()
    assert not rules.behavior_probe(p, {flag: 1}, scopes=scopes)


@pytest.mark.parametrize("flag", [
    "unverified", "background", "error", "truncated", "capture_incomplete", "checked_tail",
    "changed_during_run", "empty_suite", "omitted", "timed_out", "clipped", "suite_issue",
])
def test_receipt_must_be_stable_and_complete(flag):
    p, scopes = sample()
    p["last_run"][flag] = True
    assert not rules.behavior_probe(p, {}, scopes=scopes)


def test_current_and_stale_status_have_distinct_counters():
    p, scopes = sample(current=True)
    mem = {}
    assert not rules.behavior_probe(p, mem, scopes=scopes)
    assert mem == {"behavior_block_current": 1}
    p, scopes = sample()
    del p["check_evidence"][next(iter(p["check_evidence"]))]
    mem = {}
    assert rules.behavior_probe(p, mem, scopes=scopes)
    assert mem == {"behavior_probe": True, "behavior_sent": 1}


@pytest.mark.parametrize("same", [False, True])
def test_cli_advice_without_replaying_commands(tmp_path, monkeypatch, same):
    """Actual local Git and pytest, scripted tool actions. No network."""
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.chdir(root)
    env = {"HOME": str(tmp_path), "LANG": "C.UTF-8", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "PYTEST_ADDOPTS": "-p no:cacheprovider", "PATH": f"{os.path.dirname(sys.executable)}:{os.defpath}"}

    def git(*args):
        return subprocess.check_output(["git", *args], env=env, text=True, timeout=10).strip()

    git("init", "-q", "-b", "main")
    (root / "calc.py").write_text("value = 1\n")
    for case in ["old", "new"]:
        (root / f"test_{case}.py").write_text("import calc\ndef test_positive(): assert calc.value > 0\n")
    git("add", "--", ".")
    git("-c", "user.name=Local", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    module = "old" if same else "new"
    plan = [
        ("project_run", {"command": "git switch -c demo"}),
        ("project_run", {"command": "python3 -m pytest -q test_old.py | tail -1"}),
        ("project_edit", {"path": "calc.py", "edits": [{"old": "value = 1", "new": "value = 2"}]}),
        ("project_run", {"command": f"python3 -m pytest test_{module}.py -q"}),
    ]
    turns = []

    def send(data, timeout):
        turns.append(data["messages"])
        assert len(turns) <= 10
        if not plan:
            return {"choices": [{"message": {"content": "Pending checks."}, "finish_reason": "stop"}]}
        name, args = plan.pop(0)
        call = {"id": f"p{len(turns)}", "type": "function", "function": {"name": name, "arguments": args}}
        return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}

    report = cli.session(
        "Fix calc on a new branch from main and commit your changes.",
        model="fixture", effort="high", prefix=["env", "-i", *(f"{k}={v}" for k, v in env.items())],
        transport=send, external_limits=True,
    )
    stats = report["work_counters"]
    assert not plan and report["outstanding"] and git("rev-parse", "HEAD") == base
    assert stats["runs"] == 3 and stats["open_checks"] == stats["stale_checks"] == 1
    assert stats.get("behavior_stale_sent", 0) == int(not same)
    assert stats.get("behavior_block_stale", 0) == int(same)
    assert any("Earlier checks remain unverified." in m.get("content", "")
               for turn in turns for m in turn if m["role"] == "user") == (not same)

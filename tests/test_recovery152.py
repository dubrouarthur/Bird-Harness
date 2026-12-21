"""A second look at a changed file is not evidence of a passing test."""

import copy

import pytest

from birds.canvas import work


def state():
    old = {"head": "old", "check_number": 1, "assertion_failed": True, "status": "failed"}
    new = dict(old, head="now")
    p = {"head": "now", "made": ["old", "now"], "check_evidence": {"id": new}}
    return p, {"files": {"private.py": "write"}}, old, new


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize("reply", [True, False, None, 1, "changed"])
def test_fresh_inspection_only(lang, reply):
    p, m, old, new = state()
    records = copy.deepcopy((p, m, old, new))
    calls = []

    def inspect(head, files):
        calls.append((head, files))
        if reply == "changed":
            p["head"] = "concurrent"
            return True
        return reply

    msg = work._revised_failure_note(p, m, old, new, inspect, lang)
    assert bool(msg) is (reply is True)
    assert "private.py" not in msg and "commit" not in msg
    assert calls == [("now", ("private.py",))]
    if reply != "changed":
        assert (p, m, old, new) == records


@pytest.mark.parametrize("reason", [
    "revised_check_recovery", "steer_seen", "steer_pending", "partial", "resuming_empty", "cuts",
    "delivery_review", "finish_review", "delivered_at_limit", "asset_recovery", "read_retry_only",
    "reserved_suite", "gates", "save_error", "save_uncertain", "external_revision_seen",
    "script_diagnostic", "check_overflow", "gone", "replaced", "old", "same", "number", "bad_number",
    "unknown", "pass", "no_replay", "partial_output", "other", "no_files", "earlier_revision",
])
def test_invalid_or_incomplete_evidence_cannot_postpone_stop(reason):
    p, m, old, new = state()
    checks = p["check_evidence"]
    if reason == "gone":
        checks.clear()
    elif reason == "replaced":
        checks["id"] = dict(new)
    elif reason == "old":
        new["head"] = "earlier"
    elif reason == "same":
        old["head"] = "now"
    elif reason == "number":
        new["check_number"] = 2
    elif reason == "bad_number":
        new["check_number"] = True
    elif reason == "unknown":
        old.pop("assertion_failed")
    elif reason == "pass":
        new["status"] = "ok"
    elif reason == "other":
        checks["other"] = dict(new, check_number=2)
    elif reason == "no_files":
        m["files"].clear()
    elif reason == "earlier_revision":
        p["made"].pop()
    else:
        p[reason] = m[reason] = new[reason] = True
    assert not work._revised_failure_note(p, m, old, new, lambda *_: pytest.fail("unexpected inspection"), "en")

"""An inspection reminder is not permission to run a command or deliver a diff."""
from copy import deepcopy

import pytest

from birds.canvas import work_evidence as rules


def sample(status="unknown", old=False):
    row = {"head": "before" if old else "current", "status": status, "raw": "private.txt"}
    p = {"head": "current", "made": ["current"], "check_evidence": {"secret": row}}
    mem = {"wrote_at": 33, "inspections": 24, "inspection_head": "current"}
    return p, mem


def review(project, mem, notice=rules.NO_LOCAL_COMMIT, generation=60):
    return rules.inspection_review(project, mem, notice, generation)


@pytest.mark.parametrize("status,old,phrase", [
    ("failed", False, "first failing"),
    ("unknown", False, "exact selection directly"),
    ("empty", False, "inconclusive check"),
    ("ok", True, "Older results"),
    ("failed", True, "Older results"),
    ("ok", False, "assertion"),
])
def test_one_evidence_specific_review_per_changed_revision(status, old, phrase):
    p, mem = sample(status, old)
    before = deepcopy(p)
    msg = review(p, mem)
    assert phrase in msg and "both diffs" in msg and "private.txt" not in msg and "secret" not in msg
    assert not review(p, mem) and mem["inspection_reviews"] == 1
    assert p == before and not rules.current_test(p, "current")
    p["head"] = mem["inspection_head"] = "next"
    p["made"].append("next")
    assert "Older results" in review(p, mem) and mem["inspection_reviews"] == 2


def test_mix_of_real_stale_and_uncertain_results():
    p, mem = sample()
    p["check_evidence"].update(a={"head": "old", "status": "ok"}, b={"head": "current", "status": "failed"})
    msg = review(p, mem)
    assert "1 failing, 1 inconclusive, 1 from earlier" in msg and "first failing" in msg


@pytest.mark.parametrize("notice", [None, "", False, "Cannot verify", "No new committed change"])
def test_requires_exact_host_status(notice):
    p, mem = sample()
    assert not review(p, mem, notice) and "inspection_reviews" not in mem


@pytest.mark.parametrize("key", ["steer_pending", "steer_seen", "partial", "resuming_empty",
                                 "delivered_at_limit", "asset_recovery", "read_retry_only", "finish_review"])
def test_preserve_other_recoveries(key):
    p, mem = sample()
    assert not review(p, {**mem, key: True})


@pytest.mark.parametrize("key", ["timed_out", "unverified", "background", "changed_during_run", "capture_incomplete"])
def test_no_review_after_uncertain_command(key):
    p, mem = sample()
    assert not review({**p, "last_run": {key: True}}, mem)


@pytest.mark.parametrize("change", [{"save_error": True}, {"made": []}, {"made": ["other"]}, {"save_uncertain": True},
                                    {"script_diagnostic": True}, {"check_overflow": True}, {"head": "other"}])
def test_must_match_known_complete_revision(change):
    p, mem = sample()
    assert not review({**p, **change}, mem)


def test_normal_reading_and_recent_edit_are_left_alone():
    p, mem = sample("ok")
    p["check_evidence"]["secret"]["confirmed_summary"] = True
    assert not review(p, mem, generation=40)
    mem["inspections"] = 12
    assert not review(p, mem)
    mem["overlap_streak"] = 2
    assert "boundary case" in review(p, mem)

"""Synthetic host records only. No raw action, solution, workspace or account data."""

import json

import pytest
from random20.collect139 import EMPTY, JOBS, REVISION, collect, parse, profile


def session(i=15, *, reward=1, **change):
    slot = i
    header = profile(slot)
    ds = header["network"] == "loopback"
    logs = ["profile139 " + json.dumps(header)]
    if ds:
        logs.append(f"pinned {slot} True")
    logs.append(f"meter {slot} 139 1 61 None 5 {{}}")
    finished = {
        "slot": slot,
        "v": 139,
        "elapsed": 4.5,
        "calls": 5,
        "input": 10,
        "output": 8,
        "nano": 99,
        "stop": "answer",
        "tools": {"project_run": 3, "excluded_private_key": 123},
        "counters": {"runs": 3},
        "untrusted_field": "excluded_private_value",
    }
    logs.append("finished " + json.dumps(finished))
    row = dict(finished, reward=reward)
    if ds:
        row.update(
            local_loopback=True,
            host_pin_expanded=(slot == 12),
            digest="a" * 64,
            patch=19,
            dirty=False,
            f2p_passed=reward,
            f2p_total=1,
            p2p_total=2,
            p2p_passed=2,
        )
        logs.append(f"patch {slot} 139 19 False " + "a" * 64)
        post = {
            "classes": {} if reward else {"assertion": 1},
            "total": 3,
            "nonpassing": 1 - reward,
            "ids": ["excluded_id"],
        }
        logs.append(f"postgrade {slot} " + json.dumps(post))
    else:
        row.update(
            ctrf={
                "tests": 1,
                "passed": reward,
                "failed": 1 - reward,
                "skipped": 0,
                "other": 0,
            }
        )
    row.update(change)
    logs.append("verdict " + json.dumps(row))
    return logs


def test_partial_is_separate_and_reimport_is_empty():
    inputs = {
        "33d": session(15) + session(7)[:3],
        "343": session(13, reward=0) + session(2)[:-1],
    }
    receipts, audit = collect(inputs, [])
    assert [r["slot"] for r in receipts] == [13, 15]
    assert [r["reward"] for r in receipts] == [0, 1]
    assert receipts[1]["postgrade_classes"] == {}
    assert (
        receipts[1]["profile_job"] == JOBS["33d"][0]
        and receipts[1]["revision"] == REVISION
    )
    assert "excluded" not in json.dumps([receipts, audit])
    assert [p["source"] for p in audit["ungraded"]] == ["finished", "meter"]
    assert all("reward" not in p for p in audit["ungraded"])
    assert audit["graded_nano"] == 198 and audit["ungraded_observed_nano"] == 160
    assert len(audit["no_profile"]) == 16
    assert collect(inputs, receipts)[0] == []


def test_all_twenty_frozen_slots_including_expanded_host_pin():
    logs = {
        k: [line for slot in slots for line in session(slot)]
        for k, (_, slots) in JOBS.items()
    }
    rows, audit = collect(logs, [])
    assert (
        audit["graded_slots"] == list(range(1, 21))
        and not audit["ungraded"]
        and not audit["no_profile"]
    )
    assert [row["slot"] for row in rows if row.get("host_pin_expanded")] == [12]


def test_an_ungraded_pin_failure_does_not_replace_an_independent_grade():
    logs = session(15)[:1] + ["pinned 15 False", "error private"] + session(7, reward=0)
    rows, audit = collect({"33d": logs}, [])
    assert [r["slot"] for r in rows] == [7] and rows[0]["postgrade_classes"] == {
        "assertion": 1
    }
    assert (
        audit["ungraded"][0]["source"] == "pin_failed"
        and "nano" not in audit["ungraded"][0]
    )


def test_postgrade_can_be_missing_but_never_manufactured():
    logs = [x for x in session(15, reward=0) if not x.startswith("postgrade")]
    rows, _ = collect({"33d": logs}, [])
    assert "postgrade_classes" not in rows[0] and rows[0]["reward"] == 0


@pytest.mark.parametrize(
    "key,value",
    [
        ("v", 138),
        ("revision", "0" * 40),
        ("network", "online"),
        ("host", 139),
        ("model", "different"),
        ("cap_nano", 101),
        ("effort", "low"),
        ("slot", 14),
    ],
)
def test_bad_profiles(key, value):
    logs = session()
    logs[0] = "profile139 " + json.dumps({**profile(15), key: value})
    with pytest.raises(ValueError):
        collect({"33d": logs}, [])


@pytest.mark.parametrize(
    "mutate",
    [
        lambda a: a[1:],
        lambda a: [a[0], *a[2:]],
        lambda a: a + a,
        lambda a: a + [a[-1]],
        lambda a: [*a[:3], *a[4:]],
        lambda a: [*a[:1], "pinned 15 False", *a[2:]],
        lambda a: [*a[:1], "pinned 14 True", *a[2:]],
        lambda a: [*a[:3], "meter 15 139 2 111 None", *a[3:]],
        lambda a: [*a[:3], "meter 15 139 2 10 None", *a[3:]],
        lambda a: [*a[:4], a[4].replace("19 False", "29 False"), *a[5:]],
        lambda a: [*a[:5], a[5].replace("postgrade 15", "postgrade 7"), a[-1]],
        lambda a: [*a[:5], a[5].replace('"total": 3', '"total": 4'), a[-1]],
        lambda a: [
            *a[:5],
            a[5].replace('"classes": {}', '"classes": {"unknown": 0}'),
            a[-1],
        ],
    ],
)
def test_conflicting_or_misordered_evidence(mutate):
    with pytest.raises(ValueError):
        collect({"33d": mutate(session())}, [])


@pytest.mark.parametrize(
    "overrides",
    [
        {"v": 138},
        {"slot": 7},
        {"reward": True},
        {"reward": 2},
        {"calls": 0},
        {"calls": True},
        {"nano": -2},
        {"elapsed": -1},
        {"digest": EMPTY},
        {"patch": 0},
        {"apply_failed": True},
        {"p2p_passed": 1},
        {"p2p_passed": 3},
        {"f2p_total": True},
        {"local_loopback": 1},
        {"host_pin_expanded": True},
        {"input": 11},
    ],
)
def test_invalid_or_unbound_deep_grade(overrides):
    with pytest.raises(ValueError):
        collect({"33d": session(**overrides)}, [])


def test_no_extraneous_ctrf_key_or_failed_test_on_pass():
    for ctrf in [
        {"tests": 1, "passed": 0, "failed": 1, "skipped": 0, "other": 0},
        {"tests": 2, "passed": 1, "failed": 0, "skipped": 0, "other": 0},
        {"tests": 1, "passed": 1, "failed": 0, "skipped": 0, "other": 0, "unsafe": 3},
    ]:
        with pytest.raises(ValueError):
            collect({"343": session(13, ctrf=ctrf)}, [])


def test_existing_receipts_cannot_be_replaced():
    old, _ = collect({"33d": session(reward=0)}, [])
    with pytest.raises(ValueError):
        collect({"33d": session()}, old)
    with pytest.raises(ValueError):
        collect({"33d": session()}, old + old)


@pytest.mark.parametrize(
    "s", ['{"x":true,"x":1}', '{"price": NaN}', '{"price":Infinity}']
)
def test_non_canonical_json(s):
    with pytest.raises(ValueError):
        parse(s)

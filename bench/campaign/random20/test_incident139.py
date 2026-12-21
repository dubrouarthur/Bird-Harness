"""Sanitized accounting fixtures. Never read a job log, grading ledger or solution."""

import json

import pytest
from random20.collect139 import JOBS, REVISION, collect, profile
from random20.test_collect139 import session


def incident(slot=15, **changes):
    job = next(identifier for identifier, slots in JOBS.values() if slot in slots)
    row = {
        "slot": slot,
        "v": 139,
        "revision": REVISION,
        "profile_job": job,
        "calls": 5,
        "nano": 99,
        "input": 100,
        "output": 11,
        "reason": "provider_401",
    }
    row.update(changes)
    return row


def line(record):
    return "incident139 " + json.dumps(record)


def prefix(slot):
    return session(slot)[: 3 if profile(slot)["network"] == "loopback" else 2]


@pytest.mark.parametrize(
    "alias,slot,neighbor", [("33d", 15, 7), ("33f", 14, 19), ("343", 13, 2)]
)
def test_interrupted_cost_is_counted_once_and_never_graded(alias, slot, neighbor):
    record = incident(slot)
    logs = {alias: [*prefix(slot), line(record), *session(neighbor, reward=0)]}
    fresh, audit = collect(logs, [])
    assert [(r["slot"], r["reward"]) for r in fresh] == [(neighbor, 0)]
    assert audit["graded_slots"] == audit["new_slots"] == [neighbor]
    assert audit["graded_nano"] == 99
    assert audit["ungraded_observed_nano"] == record["nano"]
    [partial] = audit["ungraded"]
    assert partial["source"] == "incident"
    for key in ("slot", "v", "revision", "profile_job", "calls", "nano", "reason"):
        assert partial[key] == record[key]
    assert not (
        {"reward", "postgrade_classes", "ctrf", "digest", "patch", "f2p_passed"}
        & partial.keys()
    )
    assert len(audit["no_profile"]) == 18 and slot not in audit["no_profile"]
    assert "excluded" not in json.dumps([audit, fresh])
    new, second = collect(logs, fresh)
    assert not new and not second["new_slots"] and second["ungraded"] == [partial]


@pytest.mark.parametrize(
    "override",
    [
        {"slot": 7},
        {"slot": 14},
        {"slot": 15.0},
        {"v": 138},
        {"v": 139.0},
        {"revision": "f" * 40},
        {"profile_job": "33d"},
        {"profile_job": JOBS["33f"][0]},
        {"profile_job": None},
        {"calls": 0},
        {"calls": True},
        {"calls": -1},
        {"calls": 5.0},
        {"calls": "5"},
        {"calls": 2**63},
        {"input": True},
        {"output": False},
        {"input": 100.0},
        {"output": "11"},
        {"input": -1},
        {"output": -1},
        {"nano": True},
        {"nano": -1},
        {"nano": 1.1},
        {"nano": 0},
        {"reason": "provider_400"},
        {"reason": "Provider_401"},
        {"reason": ["provider_401"]},
        {"reason": None},
        {"reward": 0},
        {"extra": "synthetic-only"},
        {"elapsed": 1},
    ],
)
def test_incident_demands_exact_shape_identity_and_types(override):
    record = {**incident(), **override}
    with pytest.raises(ValueError):
        collect({"33d": [*prefix(15), line(record)]}, [])


@pytest.mark.parametrize(
    "key",
    [
        "slot",
        "v",
        "revision",
        "profile_job",
        "calls",
        "input",
        "output",
        "nano",
        "reason",
    ],
)
def test_missing_incident_key(key):
    record = incident()
    del record[key]
    with pytest.raises(ValueError):
        collect({"33d": [*prefix(15), line(record)]}, [])


@pytest.mark.parametrize(
    "payload", ["[]", "null", "12", "", "{", '{"nano":NaN}', '{"nano":Infinity}']
)
def test_non_object_and_invalid_incident_json(payload):
    with pytest.raises(ValueError):
        collect({"33d": [*prefix(15), "incident139 " + payload]}, [])


def test_duplicate_key_cannot_hide_a_bad_version():
    body = json.dumps(incident())
    for bad in ['{"v":138,' + body[1:], body[:-1] + ',"slot":15}', body + " trailing"]:
        with pytest.raises(ValueError):
            collect({"33d": [*prefix(15), "incident139 " + bad]}, [])


@pytest.mark.parametrize(
    "case",
    [
        "no_profile",
        "no_pin",
        "failed_pin",
        "twice",
        "changed",
        "before_finish",
        "after_finish",
        "after_verdict",
        "later_meter",
        "earlier_calls",
        "earlier_cost",
        "foreign_slot",
        "after_grading",
    ],
)
def test_no_incident_collision_or_reordered_evidence(case):
    trial = session(15)
    event = line(incident())
    partial = [*prefix(15), event]
    logs = {
        "no_profile": [event],
        "no_pin": [trial[0], event],
        "failed_pin": [trial[0], "pinned 15 False", event],
        "twice": [*partial, event],
        "changed": [*partial, line(incident(calls=6))],
        "before_finish": [*partial, *trial[3:]],
        "after_finish": [*trial[:4], event],
        "after_verdict": [*trial, event],
        "later_meter": [*partial, "meter 15 139 6 90000 None"],
        "earlier_calls": [*trial[:2], "meter 15 139 6 60 None", event],
        "earlier_cost": [
            *trial[:2],
            f"meter 15 139 3 {incident()['nano'] + 1} None",
            event,
        ],
        "foreign_slot": [*prefix(7), event],
        "after_grading": [*trial[:-1], event],
    }[case]
    with pytest.raises(ValueError):
        collect({"33d": logs}, [])


def test_stored_verdict_cannot_also_be_an_ungraded_incident():
    old, _ = collect({"33d": session(15, reward=0)}, [])
    with pytest.raises(ValueError):
        collect({"33d": [*prefix(15), line(incident())]}, old)


def test_cap_is_per_job_and_includes_multiple_incidents():
    cap = profile(15)["cap_nano"]

    def batch(slot, count):
        return [*prefix(slot), line(incident(slot, nano=count))]

    over = cap + 1
    half = over // 2 + 1
    with pytest.raises(ValueError):
        collect({"33d": batch(15, over)}, [])
    with pytest.raises(ValueError):
        collect({"33d": [*batch(15, half), *batch(7, half)]}, [])
    fresh, audit = collect({"33d": batch(15, half), "33f": batch(14, half)}, [])
    assert not fresh and audit["ungraded_observed_nano"] == 2 * half


def test_boolean_is_not_terminal_slot_one():
    with pytest.raises(ValueError):
        collect({"343": [*prefix(1), line({**incident(1), "slot": True})]}, [])


@pytest.mark.parametrize("alias,slot", [("33d", 15), ("343", 13)])
@pytest.mark.parametrize("nano", [61, 62, 237])
def test_provider_measurement_can_equal_the_meter_or_arrive_without_one(
    alias, slot, nano
):
    record = incident(slot, calls=1, nano=nano)
    for lines in (prefix(slot), prefix(slot)[:-1]):
        rows, audit = collect({alias: [*lines, line(record)]}, [])
        [partial] = audit["ungraded"]
        assert not rows and partial["source"] == "incident"
        assert partial["calls"] == 1 and audit["ungraded_observed_nano"] == nano


def test_cap_includes_graded_and_ungraded_usage():
    cap = profile(13)["cap_nano"]

    def collect_with(delta):
        return collect(
            {
                "343": [
                    *session(2),
                    *prefix(13),
                    line(incident(13, nano=cap - 99 + delta)),
                ]
            },
            [],
        )

    _, audit = collect_with(0)
    assert audit["graded_nano"] + audit["ungraded_observed_nano"] == cap
    with pytest.raises(ValueError):
        collect_with(1)


def test_dashboard_accounts_for_every_slot_once():
    from random20 import ledger144 as book
    from random20 import paired88

    arms = paired88.experiments()
    assert book.audit(arms) == {
        "graded": 19,
        "solved": 6,
        "graded_calls": 3061,
        "graded_nano": 1_355_267_904,
        "extra_calls": 330,
        "extra_nano": 127_303_376,
        "observed_nano": 1_482_571_280,
    }
    assert 3 not in arms[139]
    graded = list(arms[139].values())
    for invalid in (
        graded[:-1],
        graded + graded[:1],
        [*graded[1:], {**graded[0], "profile_job": "wrong"}],
    ):
        with pytest.raises(ValueError):
            book.reconcile(invalid)


def test_job_cap_includes_stored_grades_absent_from_log_tail():
    old, _ = collect({"33d": session(15)}, [])
    event = line(incident(7, nano=profile(7)["cap_nano"]))
    with pytest.raises(ValueError):
        collect({"33d": [*prefix(7), event]}, old)

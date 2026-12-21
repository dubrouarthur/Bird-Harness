"""Cross-version negative controls. All records here are synthetic."""

import json

import pytest
from random20 import collect147 as pilot
from random20.test_collect139 import session

MOCK = {
    "revision": "1" * 40,
    "jobs": {k: str(i) * 24 for i, k in enumerate(pilot.base.JOBS, start=1)},
}


@pytest.fixture(autouse=True)
def mock_campaign(monkeypatch):
    # Isolate synthetic identities from published receipts, including negative controls.
    monkeypatch.setitem(pilot.base.ledger.PILOTS, 147, MOCK["revision"])


def test_registered_campaign_rejects_another_pin(monkeypatch):
    monkeypatch.setitem(pilot.base.ledger.PILOTS, 147, "f" * 40)
    with pytest.raises(ValueError, match="pilot conflict"):
        pilot.collect({"33d": events(15)}, [], MOCK)


def events(slot):
    rows = session(slot)
    rows[0] = "profile147 " + json.dumps(
        pilot.base.profile(slot, campaign=pilot.campaign(MOCK))
    )
    for i, line in enumerate(rows):
        if line.startswith(("meter ", "patch ")):
            rows[i] = line.replace(" 139 ", " 147 ", 1)
        if line.startswith(("finished ", "verdict ")):
            kind, body = line.split(" ", 1)
            row = json.loads(body)
            row["v"] = 147
            row["counters"].update(
                runs_refused=1, refused_idle=1, retained_ranges=3, edit_previews=1
            )
            rows[i] = kind + " " + json.dumps(row)
    return rows


def test_disjoint_coverage_and_no_double_count():
    batches = {
        k: [line for slot in slots for line in events(slot)]
        for k, (_, slots) in pilot.base.JOBS.items()
    }
    old, _ = pilot.base.collect({"33d": session(15)}, [])
    data, a = pilot.collect(batches, old, MOCK)
    assert a["graded_slots"] == list(range(1, 21))
    assert a["graded_nano"] == 20 * 99 and len(data) == 20
    assert all(r["counters"]["retained_ranges"] == 3 and r["v"] == 147 for r in data)
    assert pilot.collect(batches, old + data, MOCK)[0] == []


def test_missing_grade_has_cost_and_no_score():
    data, a = pilot.collect({"33d": events(15) + events(7)[:-1]}, [], MOCK)
    assert len(data) == 1 and data[0]["slot"] == 15
    assert a["ungraded_observed_nano"] == 99 and len(a["no_profile"]) == 18
    assert "reward" not in a["ungraded"][0]


@pytest.mark.parametrize(
    "kind",
    [
        "wrong_job",
        "foreign_profile",
        "wrong_meter",
        "duplicate",
        "counts",
        "wrong_revision",
        "wrong_job_id",
    ],
)
def test_negative_controls(kind):
    rows = events(15)
    definition = {**MOCK, "jobs": dict(MOCK["jobs"])}
    if kind == "foreign_profile":
        rows[0] = session(15)[0]
    elif kind == "wrong_meter":
        rows[2] = session(15)[2]
    elif kind == "duplicate":
        rows += events(15)
    elif kind == "counts":
        rows = [r.replace('"refused_idle": 1', '"refused_idle": 3') for r in rows]
    elif kind == "wrong_revision":
        definition["revision"] = "2" * 40
    elif kind == "wrong_job_id":
        definition["jobs"]["33d"] = definition["jobs"]["33f"]
    with pytest.raises(ValueError):
        pilot.collect({"33f" if kind == "wrong_job" else "33d": rows}, [], definition)


def stopped(slot, alias, **changes):
    counters = {
        "slot": slot,
        "v": 147,
        "revision": MOCK["revision"],
        "profile_job": MOCK["jobs"][alias],
        "calls": 18,
        "nano": 113,
        "input": 221,
        "output": 42,
        "reason": "unexpected_stop",
    }
    return "incident147 " + json.dumps({**counters, **changes})


@pytest.mark.parametrize("slot,alias,neighbor", [(2, "343", 13), (3, "33f", 14)])
def test_stop_counts_replace_the_meter_without_a_score(slot, alias, neighbor):
    prefix = events(slot)[: 3 if slot == 3 else 2]
    data = {alias: prefix + [stopped(slot, alias)] + events(neighbor)}
    delta, audit = pilot.collect(data, [], MOCK)
    assert [r["slot"] for r in delta] == [neighbor]
    assert audit["graded_nano"] == 99 and audit["ungraded_observed_nano"] == 113
    assert "reward" not in audit["ungraded"][0]
    assert pilot.collect(data, delta, MOCK)[0] == []
    with pytest.raises(ValueError, match="already graded"):
        pilot.collect(data, pilot.collect({alias: events(slot)}, [], MOCK)[0], MOCK)


@pytest.mark.parametrize(
    "change",
    [
        {"reason": "unknown"},
        {"v": 139},
        {"nano": 0},
        {"calls": False},
        {"reward": 0},
        {"profile_job": "unbound"},
    ],
)
def test_reject_unbound_stops(change):
    with pytest.raises(ValueError):
        pilot.collect({"33f": events(3)[:3] + [stopped(3, "33f", **change)]}, [], MOCK)

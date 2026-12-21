"""No trial, network or real launcher. Reuse the synthetic H139 host log format."""

import hashlib
import json

import pytest
from random20 import collect_transport150 as pilot
from random20.test_collect139 import session
from random20.test_transport150 import stub


def encode(obj):
    return json.dumps(obj).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fixture(arms=tuple(pilot.ARMS)):
    sources = {
        alias: stub("online" if alias == "343" else "loopback")
        + "for slot in "
        + " ".join(map(str, slots))
        + "; do\n"
        for alias, (_, slots) in pilot.base.JOBS.items()
    }
    manifest = encode(
        {
            "transport": 150,
            "version": 999,
            "revision": "a" * 40,
            "arms": arms,
            "sources": {k: sha(v.encode()) for k, v in sources.items()},
        }
    )
    hashes = pilot.preflight(manifest, sources, expected_sha256=sha(manifest))
    jobs = {
        a: {alias: f"{i * 10 + j:024x}" for j, alias in enumerate(sources, 1)}
        for i, a in enumerate(arms, 1)
    }
    registry = encode({"manifest_sha256": sha(manifest), "jobs": jobs})
    config = {
        "manifest": manifest,
        "manifest_sha256": sha(manifest),
        "sources": sources,
        "registry": registry,
        "registry_sha256": sha(registry),
    }
    records = {
        j: {"command_sha256": hashes[a][alias], "lines": []}
        for a, per_arm in jobs.items()
        for alias, j in per_arm.items()
    }
    return records, jobs, config


def events(arm, slot=15, reward=1):
    counters, deadline = pilot.ARMS[arm]
    rows = session(slot, reward=reward)
    header = dict(
        pilot.base.profile(slot),
        v=999,
        revision="a" * 40,
        transport=150,
        counters=counters,
        deadline=deadline,
    )
    rows[0] = pilot.LABEL + " " + json.dumps(header)
    for i, line in enumerate(rows):
        if line.startswith(("meter ", "patch ")):
            rows[i] = line.replace(" 139 ", " 999 ", 1)
        elif line.startswith(("finished ", "verdict ")):
            kind, body = line.split(" ", 1)
            row = json.loads(body)
            row["v"] = 999
            row["counters"].update(runs_refused=1, refused_idle=1)
            rows[i] = kind + " " + json.dumps(row)
    return rows


def test_all_arms_disjoint_reproducible_never_historic_receipts():
    records, jobs, cfg = fixture()
    for arm, assignment in jobs.items():
        for alias, job in assignment.items():
            records[job]["lines"] = [
                line
                for i in pilot.base.JOBS[alias][1]
                for line in events(arm, i, int(arm != "deadline"))
            ]
    report = pilot.collect(records, **cfg)
    assert report == pilot.collect(records, **cfg)
    assert report["rankable"] is False and report["paired_slots"] == list(range(1, 21))
    assert "excluded" not in json.dumps(report)
    for arm, data in report["arms"].items():
        assert data["graded_nano"] == 20 * 99 and not data["pending"]
        assert len(data["graded"]) == 20
        assert data["graded"]["15"]["solved"] is (arm != "deadline")
        for r in data["graded"].values():
            assert not ({"reward", "v", "task", "attempt", "profile_job"} & set(r))
    with pytest.raises(ValueError, match="foreign profile"):
        pilot.base.collect({"33d": events("control")}, [])


def test_partial_cost_no_verdict_no_pair():
    records, jobs, cfg = fixture(("control", "both"))
    records[jobs["control"]["33d"]]["lines"] = events("control") + events("control", 7)
    records[jobs["both"]["33d"]]["lines"] = events("both") + events("both", 7)[:-1]
    result = pilot.collect(records, **cfg)
    assert result["paired_slots"] == [15]
    both = result["arms"]["both"]
    assert both["graded_nano"] == both["ungraded_observed_nano"] == 99
    assert "7" not in both["graded"] and both["pending"][0]["slot"] == 7
    assert "solved" not in both["pending"][0] and len(both["no_profile"]) == 18


def test_unsupported_postgrade_stays_unknown():
    records, jobs, cfg = fixture(("control",))
    records[jobs["control"]["33d"]]["lines"] = [
        line for line in events("control", reward=0) if not line.startswith("postgrade")
    ]
    report = pilot.collect(records, **cfg)
    grade = report["arms"]["control"]["graded"]["15"]
    assert not grade["solved"] and "postgrade_classes" not in grade
    assert not report["paired_slots"]


@pytest.mark.parametrize(
    "kind",
    [
        "arm",
        "source",
        "manifest",
        "registry",
        "cross_registry",
        "unknown_job",
        "historic_job",
        "duplicate_job",
        "command",
        "version",
        "revision",
        "schedule",
    ],
)
def test_preflight_dispatch_and_provenance(kind):
    records, jobs, cfg = fixture(("control", "counters"))
    control = jobs["control"]["33d"]
    if kind == "arm":
        records[control]["lines"] = events("counters")
    elif kind == "source":
        cfg["sources"]["343"] += "# drift"
    elif kind in ("manifest", "registry"):
        cfg[kind] += b" "
    elif kind == "unknown_job":
        records["e" * 24] = records.pop(control)
    elif kind in ("cross_registry", "historic_job", "duplicate_job", "schedule"):
        doc = json.loads(cfg["registry"])
        if kind == "cross_registry":
            doc["manifest_sha256"] = "0" * 64
        elif kind == "schedule":
            del doc["jobs"]["control"]["343"]
        else:
            doc["jobs"]["counters"]["33f"] = (
                pilot.base.JOBS["33f"][0] if kind == "historic_job" else control
            )
        cfg.update(registry=encode(doc), registry_sha256=sha(encode(doc)))
    elif kind == "command":
        records[control]["command_sha256"] = records[jobs["counters"]["33d"]][
            "command_sha256"
        ]
    else:
        doc = json.loads(cfg["manifest"])
        doc[kind] = 900 if kind == "version" else "b" * 40
        cfg.update(manifest=encode(doc), manifest_sha256=sha(encode(doc)))
    with pytest.raises(ValueError):
        pilot.collect(records, **cfg)


@pytest.mark.parametrize(
    "kind",
    [
        "profile",
        "boolean",
        "network",
        "revision",
        "foreign",
        "pin",
        "meter",
        "profile_missing",
        "postgrade",
        "patch",
        "cost",
        "refusal",
        "duplicate",
    ],
)
def test_host_validation(kind):
    records, jobs, cfg = fixture(("both",))
    rows = events("both")
    if kind == "foreign":
        rows[0] = session()[0]
    elif kind == "duplicate":
        rows += rows
    elif kind == "profile_missing":
        rows.pop(0)
    elif kind == "pin":
        rows.pop(1)
    elif kind == "meter":
        rows[2] = session()[2]
    elif kind == "postgrade":
        rows[5] = rows[5].replace('"total": 3', '"total": 4')
    elif kind == "patch":
        rows[4] = rows[4].replace("19 False", "29 False")
    elif kind in ("cost", "refusal"):
        for i in (3, 6):
            rows[i] = (
                rows[i].replace('"nano": 99', '"nano": 2000000000')
                if kind == "cost"
                else rows[i].replace('"refused_idle": 1', '"refused_idle": 0')
            )
    else:
        data = json.loads(rows[0].split(" ", 1)[1])
        data.update(
            {
                "profile": {"host": 127},
                "boolean": {"deadline": 1},
                "network": {"network": "online"},
                "revision": {"revision": "b" * 40},
            }[kind]
        )
        rows[0] = pilot.LABEL + " " + json.dumps(data)
    records[jobs["both"]["33d"]]["lines"] = rows
    with pytest.raises(ValueError):
        pilot.collect(records, **cfg)


def test_swapped_loopback_launchers_rejected_before_registration():
    _, _, cfg = fixture(("control",))
    sources = cfg["sources"]
    sources["33d"], sources["33f"] = sources["33f"], sources["33d"]
    plan = json.loads(cfg["manifest"])
    plan["sources"] = {k: sha(v.encode()) for k, v in sources.items()}
    manifest = encode(plan)
    with pytest.raises(ValueError, match="launcher differs"):
        pilot.preflight(manifest, sources, expected_sha256=sha(manifest))

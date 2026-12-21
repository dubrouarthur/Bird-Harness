"""Synthetic panels exercise grouping only. Never write these to the ledger."""

import json

import pytest
from random20 import paired88 as p

if __package__:
    from . import panel147 as m
else:
    import panel147 as m


def fixture(*slots):
    data = p.experiments()
    run = m.collect147.campaign(json.loads((p.HERE / "run147.json").read_text()))
    jobs = {s: job for job, ids in run.jobs.values() for s in ids}
    data[147] = {
        s: dict(data[120][s], v=147, revision=run.revision, profile_job=jobs[s])
        for s in slots
    }
    return data


def test_silent_without_first_grades():
    data = fixture()
    assert m.panel(data) == []
    data[147][34] = dict(data[117][34], v=147)
    assert m.panel(data) == []


def test_separate_intersections_and_costs():
    data = fixture(1, 2, 3, 4)
    for v, calls, nano in ((117, 4, 3000000), (139, 2, 1000000), (147, 3, 2000000)):
        data[v][4].update(calls=calls, nano=nano)
    tb, ds = m.compare(data)
    assert tb[:4] == ("Terminal-Bench 2.1", 87, 2, [1, 2])
    assert tb[4]["reward"] == [1, 0, 1, 2]
    assert ds[:4] == ("DeepSWE 1.1", 108, 2, [4])
    assert ds[4]["reward"] == [0, 0, 0, 1]
    en, fr = ["\n".join(m.panel(data, lang)) for lang in (True, False)]
    assert "3 (-1 / +1)" in en and "0.0020 (-0.0010 / +0.0010)" in en
    assert "2/108 (1,85%)" in fr and "0,0020 (-0,0010 / +0,0010)" in fr
    data[147][3]["nano"] += 5000000
    assert en == "\n".join(m.panel(data))


def test_unpaired_grade_only_counts_for_coverage():
    data = fixture(3)
    assert list(m.compare(data)) == [("DeepSWE 1.1", 108, 1, [], None)]
    row = m.panel(data)[-2]
    assert "1/108" in row and row.count("—") == 6


@pytest.mark.parametrize(
    "field,bad",
    [
        ("slot", 5),
        ("revision", "bad"),
        ("local_loopback", False),
        ("profile_job", "bad"),
        ("reward", True),
        ("attempt", "2"),
        ("calls", 0),
        ("p2p_total", 10**6),
    ],
)
def test_bad_row(field, bad):
    data = fixture(4)
    data[147][4][field] = bad
    with pytest.raises(ValueError):
        m.panel(data)


@pytest.mark.parametrize("version", [117, 139, 147])
def test_job_must_match_the_arm_and_slot(version):
    data = fixture(1, 4)
    data[version][1]["profile_job"] = data[version][4]["profile_job"]
    with pytest.raises(ValueError, match=f"H{version} job"):
        m.panel(data)


@pytest.mark.parametrize("version", [117, 139, 147])
@pytest.mark.parametrize("invalid", ["other", "mixed", "skipped", "negative", "bool"])
def test_invalid_ctrf_cannot_claim_a_win(version, invalid):
    data = fixture(1, 4)
    row = data[version][1]
    tests = row["ctrf"]["tests"]
    ctrf = {"tests": tests, "passed": 0, "failed": 0, "skipped": 0, "other": 0}
    if invalid == "negative":
        ctrf.update(passed=tests + 1, skipped=-1)
    elif invalid == "bool":
        ctrf.update(passed=True, skipped=tests - 1)
    elif invalid == "mixed":
        ctrf.update(passed=tests - 1, other=1)
    else:
        ctrf[invalid] = tests
    row.update(reward=1, ctrf=ctrf)
    with pytest.raises(ValueError, match="CTRF|invalid count"):
        m.panel(data)


def test_failed_patch_application_cannot_claim_a_win():
    data = fixture(1, 4)
    row = data[117][4]
    row.update(
        reward=1,
        patch=1,
        apply_failed=True,
        f2p_passed=row["f2p_total"],
        p2p_passed=row["p2p_total"],
    )
    with pytest.raises(ValueError, match="application failed"):
        m.panel(data)


def test_no_global_rank_with_an_empty_benchmark():
    for ids in ((1,), (1, 3), (4, 7)):
        assert "Local rank" not in "\n".join(m.panel(fixture(*ids)))


def test_paired_ranks_use_both_suites_and_one_bird_at_a_time(monkeypatch):
    data = fixture(1, 2, 3, 4)
    refs = {name: {s: int(s == 4) for s in p.PLAN} for name in p.REFERENCE}
    monkeypatch.setattr(p, "REFERENCE", refs)
    for version in (117, 139, 147):
        for slot, result in zip(
            [1, 2, 4], {117: [1, 1, 1], 139: [1, 1, 0], 147: [1, 0, 0]}[version]
        ):
            row = data[version][slot]
            row["reward"] = result
            if row["benchmark"] == "deep-swe":
                if result:
                    row.update(
                        patch=1,
                        f2p_passed=row["f2p_total"],
                        p2p_passed=row["p2p_total"],
                    )
            else:
                tests = row["ctrf"]["tests"]
                row["ctrf"] = dict(
                    row["ctrf"],
                    passed=tests - (1 - result),
                    failed=1 - result,
                    skipped=0,
                    other=0,
                )
    text = "\n".join(m.panel(data))
    assert "3/195" in text
    assert "| H117 | 3/3 | 100.0% | 1/26 |" in text
    assert "| H139 | 2/3 | 50.0% | =1/26 |" in text
    assert "| H147 | 1/3 | 25.0% | 26/26 |" in text
    assert "| OpenHands SDK | 1/3 | 50.0% | =1/26 |" in text
    assert text.count("| OpenHands SDK | 1/3 |") == 1
    assert "<details><summary>Other public leaders (24)</summary>" in text
    assert "| Oppi | 1/3 | 50.0% | =1/26 |" in text
    assert "Classement provisoire" in "\n".join(m.panel(data, en=False))
    assert "25,0 %" in "\n".join(m.panel(data, en=False))
    refs["oppi"].pop(4)
    with pytest.raises(ValueError):
        m.panel(data)


def test_single_leader_and_openhands_rank_include_only_h147(monkeypatch):
    data = fixture(1, 2, 4)
    refs = {name: {s: int(name == "oppi") for s in p.PLAN} for name in p.REFERENCE}
    monkeypatch.setattr(p, "REFERENCE", refs)
    text = "\n".join(m.panel(data))
    assert "| Oppi | 3/3 | 100.0% | 1/26 |" in text
    assert "| OpenHands SDK | 0/3 | 0.0% | =3/26 |" in text
    assert "<details>" not in text


@pytest.mark.parametrize("invalid", [True, -1, 2, None])
def test_bad_public_grade_is_never_counted(monkeypatch, invalid):
    monkeypatch.setitem(p.REFERENCE[m.OPENHANDS], 1, invalid)
    with pytest.raises(ValueError, match="public verdicts"):
        m.panel(fixture(1, 4))


def test_rank_meters_use_same_first_attempts_and_include_empty_deliveries():
    data = fixture(1, 3, 4)
    data[147][1].update(calls=5, nano=3200000)
    data[147][4].update(calls=17, nano=4500000, reward=0, patch=0)
    data[147][3].update(calls=300, nano=9000000)
    text = "\n".join(m.panel(data))
    assert "| 22 | 0.0077 |" in next(
        x for x in text.splitlines() if x.startswith("| H147 |")
    )
    assert "| 195 |" in next(
        x for x in text.splitlines() if x.startswith("| OpenHands SDK |")
    )
    assert "empty patches on 1/1 DeepSWE tasks (17 calls included above)" in text
    assert "0,0077" in "\n".join(m.panel(data, en=False))
    data[147][4].update(patch=10)
    assert "empty patches" not in "\n".join(m.panel(data))


def test_missing_public_meter_cannot_reduce_the_total(monkeypatch):
    monkeypatch.delitem(p.PUBLIC_METERS[m.OPENHANDS], 4)
    with pytest.raises(ValueError, match="missing paired meter"):
        m.panel(fixture(1, 4))

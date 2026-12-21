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

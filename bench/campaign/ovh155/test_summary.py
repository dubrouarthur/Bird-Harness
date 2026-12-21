import csv
from xml.etree import ElementTree

import pytest

from . import summary as s


def rows():
    return list(csv.DictReader((s.BASE / "trials.csv").read_text().splitlines()))


def test_frozen_panel_is_a_census():
    data = s.frozen()
    assert len(data) == 118
    with pytest.raises(ValueError):
        s.compare(data, "probe")
    with pytest.raises(ValueError):
        s.totals([])
    with pytest.raises(ValueError):
        s.totals([r for r in data.values() if r["panel"] == "probe"])
    assert s.metrics([r for r in data.values() if r["panel"] == "probe"])[0] == 16


def test_incompatible_rows_cannot_replace_a_receipt():
    original = rows()
    target = next(
        r for r in original if r["panel"] == "git4" and r["verdict"] == "pass"
    )
    rest = [r for r in original if r is not target]
    for changed in [rest, [*original, target]] + [
        [*rest, {**target, **overrides}]
        for overrides in (
            {"verdict": "ungraded"},
            {"expected_diff": "0"},
            {"workspace_ok": "0"},
            {"clean": "0"},
            {"delivery_ok": "0"},
            {"committed_ok": "0"},
            {"panel": "git8"},
            {"stop": "interrupted"},
            {"calls_metered": "0"},
            {"fixture_sha": "changed"},
            {"arm": "other"},
        )
    ]:
        with pytest.raises(ValueError):
            s.verify(changed)


def test_transport_ceiling_never_becomes_a_failure():
    panel = s.frozen()
    for profile in ("git4", "git8", "local"):
        view = s.compare(panel, profile)
        ids = [[(r["task"], r["attempt"]) for r in rs] for rs in view.values()]
        assert all(x == ids[0] for x in ids)
        assert all(r["verdict"] != "ungraded" for rs in view.values() for r in rs)
    rows4 = [
        r for k, r in panel.items() if k[0] == "git4" and r["verdict"] == "ungraded"
    ]
    assert len(rows4) == 9 and s.metrics(rows4)[0] == 198
    assert [s.totals(rs)[:2] for rs in s.compare(panel, "git4").values()] == [
        (0, 4),
        (1, 4),
        (0, 4),
        (1, 4),
    ]


def test_chart_matches_inference_and_number_of_verdicts():
    panel = s.frozen()
    svg = s.chart(panel)
    ElementTree.fromstring(svg)
    assert svg == (s.BASE / "comparison.svg").read_text()
    assert "Outside Harness Hub" in s.brief(True)
    assert "Hors Harness Hub" in s.brief(False)
    for profile in ("git4", "git8", "local"):
        for rows in s.compare(panel, profile).values():
            if rows:
                w, n, c, d = s.totals(rows)
                assert f">{w}/{n}<" in svg and f"{c} calls · USD {d:.4f}" in svg


def test_ledger_matches_raw_rows():
    from .ledger import render

    assert render(s.frozen()) == (s.BASE / "results.md").read_text()

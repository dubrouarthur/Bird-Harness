import csv
from xml.etree import ElementTree as ET

import pytest

from . import summary as s


def rows():
    return list(csv.DictReader((s.ROOT / "trials.csv").read_text().splitlines()))


def test_mismatch_or_missing_aborts():
    valid = rows()
    for changed in (
        valid[:-1],
        [*valid, valid[0]],
        [{**valid[0], "fixture_sha": "wrong"}, *valid[1:]],
        [{**valid[0], "calls": "0"}, *valid[1:]],
        [{**valid[0], "arm": "other"}, *valid[1:]],
    ):
        with pytest.raises(ValueError):
            s.verify(changed)


def test_ungraded_is_not_a_loss():
    r = rows()
    r[0]["verdict"] = "ungraded"
    panel = s.verify(r)
    keys = s.common(panel)
    assert len(keys) == len(s.common(s.frozen())) - 1
    assert (r[0]["task"], 1) not in keys
    with pytest.raises(ValueError):
        s.totals(panel, [(r[0]["task"], 1)], r[0]["arm"])


def test_chart_and_comparison():
    data = s.frozen()
    assert len(data) == 90
    text = s.graph(data)
    ET.fromstring(text)
    assert (s.ROOT / "calls.svg").read_text() == text
    assert "DeepSeek" in s.brief(True) and "Hors classement" in s.brief(False)
    keys = s.common(data)
    for arm in s.ARMS:
        w, n, c = s.totals(data, keys, arm)
        assert 0 <= w <= len(keys) and n > 0 and c > 0
        assert f"{w}/{len(keys)}" in text
        assert f"{n} calls" in text


def test_published_panel_checks():
    from decimal import Decimal

    p = s.frozen()
    keys = s.common(p)
    assert len(keys) == 30
    for h, w, calls, cost in (
        ("117", 29, 250, "0.33992207"),
        ("154", 30, 224, "0.29666728"),
        ("mini", 29, 168, "0.20055254"),
    ):
        assert s.totals(p, keys, h) == (w, calls, Decimal(cost))
    candidate = [p[n, i, "154"] for n, i in keys]
    assert all(
        0 < int(r["first_write"]) == int(r["calls"]) - int(r["after_first"])
        for r in candidate
    )
    assert sum(int(r["after_first"]) for r in candidate) == 134
    assert sum(int(r["length_finishes"]) for r in candidate) == 5
    assert all(int(r["length_finishes"]) == 0 for r in candidate if r["task"] != "records")
    assert all(p[n, i, "mini"]["module_only"] == "1" for n, i in keys)
    assert p["graph", 2, "mini"]["file_set"] == "0"
    rest = [k for k in keys if k[0] not in ("rewrite", "discovery")]
    assert s.totals(p, rest, "154")[1] == s.totals(p, rest, "117")[1]

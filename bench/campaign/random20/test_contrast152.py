"""Synthetic pairing checks and independent recomputation of the published figures."""

import pytest

from random20 import contrast152 as c
from random20 import paired88 as p
from random20 import study121 as traces


def test_equal_weight_per_cell_and_one_sided_cells_excluded():
    items = [
        {"slot": slot, "harness": "reference", "passed": passed, "n": n}
        for slot, passed, n in [
            (1, 1, 1),
            (1, 1, 0),
            (1, 0, 1),
            (2, 0, 0),
            (2, 1, 1),
            (2, 0, 0),
            (3, 1, 0),
        ]
    ]
    assert c.paired(items, lambda x: x["n"]) == (2, 0.75, 0.5, (-0.5, 1.0))
    assert c.paired(items[:3], lambda x: x["n"]) == (1, 0.5, 1, None)
    assert c.paired(items[:2], lambda x: x["n"]) is None


def test_excludes_repeats_and_ungraded_slots():
    data = p.experiments()
    groups = c.grouped(data)
    assert groups["submitted"] == [7, 9, 10, 14, 15, 17]
    assert groups["empty"] == [4, 18, 19]
    assert groups["solved"] == [12]
    assert groups["terminal"] == [1, 5, 6, 8, 11, 13, 16, 20]
    del data[147][7]
    with pytest.raises(ValueError):
        c.grouped(data)


def test_public_grades_and_markers_stay_separate():
    rows = traces.load()
    traces.enrich(rows)
    groups = c.grouped(p.experiments())
    selected = [r for r in rows if r["slot"] in groups["submitted"]]
    assert len(selected) == 216
    assert c.paired(selected, lambda r: r["authored_early"])[:3] == (50, 0.22, 0.14)
    for name, outcome in [
        ("openhands-sdk", (6, 5 / 6, 5 / 12)),
        ("deepseek-harness", (5, 0.6, 0.4)),
        ("qwen-code", (4, 0.25, 0.625)),
    ]:
        subset = [r for r in selected if r["harness"] == name]
        assert len(subset) == 18
        assert c.paired(subset, lambda r: r["recovered_scope"])[:3] == outcome


def test_report_is_derived_from_current_meters(capsys):
    c.report()
    result = capsys.readouterr().out
    for line in (
        "p2p 6597 6597 one short 0",
        "f2p 361 422 one short 2",
        "lost [8, 11, 15, 18, 19]",
        "gained [1]",
        "openhands-sdk [(5, 718), (4, 889), (2, 806)]",
    ):
        assert line in result

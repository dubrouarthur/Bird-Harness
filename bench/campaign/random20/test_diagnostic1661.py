"""Audit the small, explicitly unranked intersection independently of the dashboards."""
import json
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]


def test_diagnostic_only_counts_graded_pairs():
    diag = json.loads((HERE / "diagnostic1661.json").read_text())
    reference = json.loads((HERE / "snapshot166-ds11.json").read_text())
    assert diag["provisional"] and diag["slots"] == [15, 7, 9]
    assert [row["slot"] for row in diag["ungraded"]] == [9]
    assert not any("reward" in row or "calls" in row for row in diag["ungraded"])
    slots = {15: (137, 3134), 7: (69, 282)}
    for arm, column, expected, revision, profile in (
        (reference, 2, 1, "142e21e25a78531afe7a9837e33f32e70a381088", "openhands-sdk-bird-1.62.0"),
        (diag, 3, 0, "b1cd5777266a4b5336af71a24e7e9e0f289d0f5b", "bird-cycle-166.1"),
    ):
        rows = [r for r in arm["verdicts"] if r["slot"] in slots]
        assert len(rows) == len(slots) and {r["slot"] for r in rows} == set(slots)
        if arm is diag:
            assert rows == diag["verdicts"] and diag["source"] == revision
        for row in rows:
            assert (row["revision"], row["profile"]) == (revision, profile)
            assert (row["model"], row["effort"], row["network"], row["attempt"]) == (
                "Qwen/Qwen4-35B-A3B:pearl-research", "high", "loopback", 1)
            assert not row.get("apply_failed")
            assert (row["f2p_total"], row["p2p_total"]) == slots[row["slot"]]
            assert row["reward"] == int(all(row[k + "_passed"] == row[k + "_total"] for k in ("f2p", "p2p")))
        solved = sum(row["reward"] for row in rows)
        assert solved == expected
        requests = sum(row["calls"] for row in rows)
        cost = sum(row["nano"] for row in rows) / 1e9
        for file in ("README.md", "docs/fr.md"):
            panel = (ROOT / file).read_text().split("### DeepSWE 1.1 · ", 1)[1].split("### ", 1)[0]
            cells = [line.split("|")[column].strip() for line in panel.splitlines() if line.startswith("|")]
            assert cells[-2].strip("*") == f"{solved}/{len(rows)}"
            assert cells[-1].replace(",", ".").replace("$", "").replace(" ", "") == f"{requests} · {cost:.4f}"

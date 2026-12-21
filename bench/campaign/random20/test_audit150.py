"""Public counters only. A receipt change must regenerate the paired report."""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def report(*flags):
    return subprocess.check_output(
        [sys.executable, "-IB", str(HERE / "audit150.py"), *flags],
        text=True,
        encoding="utf-8",
    )


def test_reproduce_checked_in_report():
    assert report() == (HERE / "method150.md").read_text(encoding="utf-8")


def test_paired_audit_first_attempts_and_missing_arms():
    data = json.loads(report("--json"))
    ledger = json.loads((HERE / "receipts89.json").read_text(encoding="utf-8"))
    masks = {
        v: {r["slot"] for r in ledger if r["v"] == v and r["attempt"] == "1"}
        for v in data["inventory_recent"]["versions"]
    }
    assert set(data["common_slots"]) == masks[117] & masks[139] & masks[147]
    for pair in data["pairs_all"]:
        x, y = pair["base"], pair["candidate"]
        n = len(masks[pair["a"]] & masks[pair["b"]])
        assert n == x["n"] == y["n"] == pair["n"] <= 20
        assert n == sum(pair[k] for k in ("wins", "losses", "same"))
        assert y["wins"] - x["wins"] == pair["wins"] - pair["losses"]
        assert y["calls"] - x["calls"] == pair["calls_delta"]
        for arm in (x, y):
            assert arm["DS"][1] + arm["TB"][1] == n
            assert (arm["macro"] is None) == (min(arm["DS"][1], arm["TB"][1]) == 0)
    assert data["public_repeated"]["all"]["n"] == 25 * 20
    assert data["public_repeated"]["all"]["mixed"] == 261
    focus = data["filtered_actions"]
    assert focus["bird"]["calls"] == 763
    assert focus["qwen-code"]["filtered"] == focus["qwen-code"]["suites"] == 71
    assert focus["openhands-sdk"]["first_calls"] == 259


def test_terminal_incidents_are_disjoint_and_metered_once():
    import csv

    from random20 import collect147

    def read(filename):
        return json.loads((HERE / filename).read_text(encoding="utf-8"))

    campaign = collect147.campaign(read("run147.json"))
    scores = [row for row in read("receipts89.json") if row["v"] == 147]
    incidents = read("incidents147.json")
    graded = {r["slot"] for r in scores}
    assert len(graded) == len(scores) == 18
    assert {r["slot"] for r in incidents} == {2, 3} == set(range(1, 21)) - graded
    for row in incidents:
        collect147.base.incident_cost(
            row["profile_job"], row["slot"], row, campaign=campaign
        )
    assert sum(r["nano"] for r in scores) == 1122162108
    assert sum(r["nano"] for r in incidents) == 14477956
    assert sum(r["nano"] for r in scores + incidents) == 1136640064
    with (HERE / "schedule.csv").open(encoding="utf-8") as file:
        plan = {int(r["slot"]): r for r in csv.DictReader(file)}
    assert (
        plan[2]["benchmark"] == "terminal-bench-2.1"
        and plan[3]["benchmark"] == "deep-swe"
    )

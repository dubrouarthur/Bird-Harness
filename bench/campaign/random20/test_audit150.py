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

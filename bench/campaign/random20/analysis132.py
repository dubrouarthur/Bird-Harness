"""Recompute the activity audit from per-trial aggregate features only."""

import json
from statistics import median

from random20 import paired88, sequence132
from random20.analysis124 import compare, observations

DIGEST = "f4f06de68961ecc4454db56c0627132a7714fa941b5d5deab65487c7d69a3eac"


def samples():
    source = paired88.pinned("sequence132.csv", DIGEST)
    data = {x["sha256"]: x for x in source}
    rows = observations()
    check = paired88.require
    check(len(source) == len(data) == len(rows) == 396, "incomplete panel")
    for r in rows:
        agg = {k: int(data[r["sha256"]][k]) for k in sequence132.FIELDS}
        check(min(agg.values()) >= 0, "negative count")
        check(agg["edited"] == int(r["edits"] > 0), "edit mismatch")
        check(
            agg["committed"] == int(r["last_commit"] > r["last_edit"] > 0),
            "commit mismatch",
        )
        check(
            agg["distinct"] <= agg["commands"] <= agg["longest"] <= r["shells"],
            "shell mismatch",
        )
        check(
            agg["distinct"] <= agg["longest_distinct"] <= agg["longest"],
            "count mismatch",
        )
        check(
            agg["modules"]
            <= agg["module_peak"]
            <= agg["suite_peak"]
            <= agg["longest_distinct"],
            "selection",
        )
        check(agg["eight_unique"] == int(agg["distinct"] >= 8), "last window")
        r.update({"seq_" + k: v for k, v in agg.items()})
        r["long"] = int(agg["longest_distinct"] >= 8)
        r["varied"] = int(agg["suite_peak"] >= 4)
    return rows


def summary(rows):
    selected = [r for r in rows if r["seq_committed"]]
    return (
        len(rows),
        len(selected),
        sum(r["long"] for r in selected),
        sum(r["seq_eight_unique"] for r in selected),
        sum(r["seq_review_after_suite"] for r in selected),
        median(r["seq_commands"] for r in selected),
        sum(r["varied"] for r in rows),
        sum(r["seq_module_peak"] >= 2 for r in rows),
    )


def bird():
    rows = json.loads((paired88.HERE / "receipts89.json").read_text())
    panel = [
        r
        for r in rows
        if r["v"] == 119 and r["benchmark"] == "deep-swe" and str(r["attempt"]) == "1"
    ]
    paired88.require(
        len(panel) == len({r["slot"] for r in panel}) == 11, "H119 sample changed"
    )
    controls = paired88.pinned(
        "public110.csv",
        "143d3500a19e0169d37862709cda698d21b3af14de4066f1d554d3a767055599",
    )
    groups = {"H119": panel}
    for name in (
        "openhands-sdk",
        "deepseek-harness",
        "claude-code",
        "codex",
        "mini-swe-agent",
    ):
        group = [r for r in controls if r["harness"] == name]
        paired88.require(
            len(group) == 11
            and {int(r["slot"]) for r in group} == {r["slot"] for r in panel},
            "controls",
        )
        paired88.require(
            all(
                int(r["solved"]) == paired88.REFERENCE[name][int(r["slot"])]
                for r in group
            ),
            "grades",
        )
        groups[name] = group
    totals = {}
    for name, group in groups.items():
        calls, ctx, out = (
            sum(int(r[k]) for r in group) for k in ("calls", "input", "output")
        )
        totals[name] = (
            sum(int(r.get("reward", r.get("solved"))) for r in group),
            calls,
            ctx,
            out,
            round(out / calls),
        )
    summaries = {}
    for value in (1, 0):
        group = [r for r in panel if r["reward"] == value]
        counts = [r["counters"]["runs_refused"] for r in group]
        summaries[value] = (
            len(group),
            sum(i > 0 for i in counts),
            sum(counts),
            sum(r["counters"]["runs"] for r in group),
            sum(r.get("last_direct_green", 0) > r["last_write_ok"] for r in group),
            sum(r["tools"].get("invalid_mixed_actions", 0) for r in group),
            sum(r["tools"].get("err_project_edit", 0) for r in group),
        )
    return totals, summaries


def report():
    rows = samples()
    for name in (
        "all",
        "openhands-sdk",
        "deepseek-harness",
        "claude-code",
        "qwen-code",
        "codex",
    ):
        for value in (1, 0):
            print(
                name,
                value,
                summary(
                    [
                        r
                        for r in rows
                        if r["passed"] == value and name in (r["harness"], "all")
                    ]
                ),
            )
    for field in ("long", "seq_eight_unique", "seq_review_after_suite", "varied"):
        for ratio in (None, 1.25):
            print(
                field,
                ratio,
                compare([r for r in rows if r["seq_committed"]], field, ratio),
            )
    print(bird())


if __name__ == "__main__":
    report()

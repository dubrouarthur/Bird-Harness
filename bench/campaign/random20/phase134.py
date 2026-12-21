"""Descriptive phase lengths on scored Qwen high pairs. Does not mix tool turns with API calls."""

import csv
import json
import sys
from statistics import median

from random20 import paired88, study121

HEAD = "afb246f8f5c07801cd3d7697d2a7079b1fe1395e"
PEERS = ("openhands-sdk", "deepseek-harness", "claude-code", "codex", "mini-swe-agent")
SLOTS = {k for k, r in paired88.PLAN.items() if k <= 20 and r["benchmark"] == "deep-swe"}


def phase(first, last, total):
    paired88.require(1 <= first <= last <= total, "invalid markers")
    return (first - 1, last - first + 1, total - last)


def records():
    trials = json.loads((paired88.HERE / "receipts89.json").read_text())
    panel = [r for r in trials if r["v"] == 119 and r["slot"] in SLOTS]
    check = paired88.require
    check(len(panel) == len(SLOTS) == len({r["slot"] for r in panel}) == 11, "H119 coverage")
    for r in sorted(panel, key=lambda x: x["slot"]):
        slot = r["slot"]
        check(r["revision"] == HEAD and r["task"] == paired88.PLAN[slot]["task"]
              and str(r["attempt"]) == "1" and r["benchmark"] == "deep-swe", "H119 identity")
        check(r["calls"] == r["usage_with_reasoning_count"] and r["reward"] in (0, 1), "meter")
        yield (slot, "bird-h119", r["reward"], r["calls"], "provider", *phase(
            r["first_write_request"], r["last_write_ok"], r["calls"]), "", "")
    public = study121.load()
    for name in PEERS:
        selected = [r for r in public if r["harness"] == name and r["attempt"] == 1 and r["slot"] in SLOTS]
        check(len(selected) == 11 and {r["slot"] for r in selected} == SLOTS, "public panel")
        for r in sorted(selected, key=lambda x: x["slot"]):
            check(0 < r["turns"] <= r["calls"], "different turn convention")
            yield (r["slot"], name, r["passed"], r["calls"], "tool_turn",
                   *phase(r["first_edit"], r["last_edit"], r["turns"]),
                   r["calls"] - r["turns"], r["actions"] - r["turns"])


def report(rows):
    bird = {r[0]: r for r in rows if r[1] == "bird-h119"}
    for subset, slots in (
        ("all", SLOTS), ("Bird loss", {slot for slot in bird if not bird[slot][2]}),
        ("without 3 and 18", SLOTS - {3, 18}),
    ):
        for name in ("bird-h119", *PEERS):
            group = [r for r in rows if r[1] == name and r[0] in slots]
            total = [sum(r[i] for r in group) for i in (2, 3, 5, 6, 7)]
            slack = sum(r[8] for r in group) if name in PEERS else 0
            extra = sum(r[9] for r in group) if name in PEERS else None
            ratios = [bird[r[0]][3] / r[3] for r in group]
            print(subset, name, *total, "unassigned", slack, "grouped", extra,
                  "median ratio", round(median(ratios), 3), "higher", sum(n > 1 for n in ratios))


if __name__ == "__main__":
    data = list(records())
    if sys.argv[1:] == ["--csv"]:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow("slot,harness,solved,calls,unit,before,between,after,unassigned,additional_actions".split(","))
        writer.writerows(data)
    else:
        report(data)

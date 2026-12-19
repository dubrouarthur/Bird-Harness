"""Recompute paired development results without ranking incompatible trials."""
from __future__ import annotations

import csv
import math
from pathlib import Path

from expansion import audit, inventory

ROOT = Path(__file__).resolve().parent


def read(name: str):
    with (ROOT / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def summarize(rows, ordered):
    if not ordered or len(set(ordered)) != len(ordered):
        raise ValueError("use distinct task ids")
    selected = [r for r in rows if r["task"] in ordered and r["attempt"] == "1"]
    cells = {r["task"]: r for r in selected}
    if set(cells) != set(ordered) or len(cells) != len(selected):
        raise ValueError("a paired result is missing or duplicated")
    if any(r["verdict"] not in ("pass", "fail") for r in selected):
        raise ValueError("a diagnostic or infrastructure error cannot count as a score")
    totals = {}
    for key in ("usd_with_reserves", "seconds", "calls", "prompt_tokens", "output_tokens"):
        values = [float(r[key]) for r in selected]
        if not all(math.isfinite(x) and x >= 0 for x in values):
            raise ValueError("invalid trial measurement")
        totals[key] = sum(values)
    wins = [t for t in ordered if cells[t]["verdict"] == "pass"]
    empty = [t for t in ordered if cells[t]["stop"] == "empty_output"]
    return dict(n=len(selected), passed=len(wins), wins=wins, empty=empty, **totals)


def paired(old, new, *, allow_infra=False):
    # The unit of comparison is the same first trial on each fixed task.
    for rows in (old, new):
        audit(rows, "full")
    for field in ("model", "effort", "protocol"):
        if {r[field] for r in old} != {r[field] for r in new}:
            raise ValueError(f"{field} changed")
    panel = [r["task"] for r in inventory() if r["bird_development_group"]
             and r["benchmark"] == "terminal-bench-2.1"]
    if len(panel) != 18:
        raise ValueError("unexpected fixed panel")
    excluded = set()
    if allow_infra:
        excluded = {r["task"] for r in old + new if r["task"] in panel and r["attempt"] == "1"
                    and r["verdict"] == "infra"}
        for rows in (old, new):
            if not excluded <= {r["task"] for r in rows if r["attempt"] == "1"}:
                raise ValueError("unaccounted task")
        panel = [name for name in panel if name not in excluded]
    before, after = (summarize(rows, panel) for rows in (old, new))
    gains = sorted(set(after["wins"]) - set(before["wins"]))
    losses = sorted(set(before["wins"]) - set(after["wins"]))
    n = len(gains) + len(losses)
    # Exact two-sided McNemar test, descriptive on this exposed panel.
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(len(gains), len(losses)) + 1)) / 2**n)
    return dict(before=before, after=after, gains=gains, losses=losses, excluded=sorted(excluded),
                points=100 * (len(gains) - len(losses)) / len(panel), p=p)


def matrix(report, labels=("67378cc", "34121b6")):
    template = "| {} | {}/{} | {:.1f} % | {} | {:.5f} | {:.5f} | {:.1f} | {:.1f} | {:,.0f} |"
    lines = ["| Version | Réussites | Taux | Sorties vides | USD / essai | USD / réussite | s / essai | Appels / essai | Jetons / essai |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for key, name in zip(("before", "after"), labels):
        s = report[key]
        cost, count = s["usd_with_reserves"], s["n"]
        line = template.format(name, s["passed"], count, 100 * s["passed"] / count, len(s["empty"]),
                               cost / count, cost / s["passed"] if s["passed"] else math.inf,
                               s["seconds"] / count, s["calls"] / count,
                               (s["prompt_tokens"] + s["output_tokens"]) / count)
        lines.append(line.replace(",", " ").replace(".", ",").replace("inf", "—"))
    return "\n".join(lines)


if __name__ == "__main__":
    result = paired(read("trials.csv"), read("round20.csv"))
    print(matrix(result))
    print("Gains", result["gains"], "Reculs", result["losses"])
    print("Delta (points)", round(result["points"], 2), "p", round(result["p"], 4))

"""Plan nested panels and audit independent local trials. Does not launch jobs or set a rank."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TB, SWE = "terminal-bench-2.1", "deep-swe"
# Six already exposed terminal tasks are outside the 98-task pilot.
STAGES = {"development": (18, 2), "broader": (29, 21), "pilot-plus": (56, 48),
          "extended": (70, 80), "full": (87, 108)}


def inventory():
    with (ROOT / "coverage.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if (len({r["task"] for r in rows}) != 195
            or Counter(r["benchmark"] for r in rows) != {TB: 87, SWE: 108}
            or Counter(r["benchmark"] for r in rows if r["pilot"] == "1") != {TB: 50, SWE: 48}):
        raise ValueError("the reference manifest has changed")
    return rows


def panels():
    rows = inventory()
    ordered = []
    for bench in [TB, SWE]:
        pool = [r for r in rows if r["benchmark"] == bench]
        population = Counter(r["stratum"] for r in pool)
        taken = Counter()
        sequence = []
        while pool:
            position = len(sequence) + 1

            def priority(row, i=position, population=population, taken=taken):
                # Balance representation by remaining deficit, then a reproducible tie-break.
                group = row["stratum"]
                deficit = i * population[group] - taken[group] * sum(population.values())
                tie = hashlib.sha256(("Bird-20261219/" + row["task"]).encode()).hexdigest()
                return (not row["bird_development_group"], row["pilot"] != "1", -deficit, tie)
            item = min(pool, key=priority)
            sequence.append(item)
            taken[item["stratum"]] += 1
            pool.remove(item)
        ordered.append(sequence)
    return {stage: [r["task"] for r in ordered[0][:a] + ordered[1][:b]] for stage, (a, b) in STAGES.items()}


def audit(rows, stage):
    """Trials from a single candidate and protocol. A check suite alone is never a solution."""
    plan = panels()[stage]
    valid = set(plan)
    seen, attempts, scored = set(), set(), set()
    outcomes, settings = Counter(), set()
    for row in rows:
        key = (row["task"], row["attempt"])
        cell = (row["candidate"], row["model"], row["effort"], row["protocol"])
        if any(not x.strip() for x in cell):
            raise ValueError("missing protocol identity")
        settings.add(cell)
        if key in seen or key[0] not in valid or key[1] not in {"1", "2", "3"}:
            raise ValueError(f"duplicate, unknown or invalid trial {key}")
        seen.add(key)
        status = row["verdict"]
        if status not in {"pass", "fail", "infra", "diagnostic"}:
            raise ValueError("unknown verdict")
        outcomes[status] += 1
        if status != "infra":
            attempts.add(key[0])
        if status in {"pass", "fail"}:
            scored.add(key)
    if len(settings) > 1:
        raise ValueError("mixed versions, models or protocols")
    counts = Counter(t for t, _ in scored)
    benches = {r["task"]: r["benchmark"] for r in inventory()}
    return {"stage": stage, "target": len(plan), "attempted_tasks": len(attempts),
            "attempted_by_benchmark": dict(Counter(benches[t] for t in attempts)),
            "scored_tasks": len(counts), "tasks_with_three_scores": sum(n == 3 for n in counts.values()),
            "scored_attempts": len(scored), "verdicts": dict(outcomes),
            "missing_scores": sorted(valid - counts.keys()), "remaining_to_585": 585 - len(scored)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=list(STAGES))
    parser.add_argument("--trials", type=Path, help="CSV results from one frozen candidate")
    args = parser.parse_args()
    if args.trials is None:
        print("\n".join(panels()[args.stage]))
        return 0
    with args.trials.open(encoding="utf-8") as file:
        report = audit(csv.DictReader(file), args.stage)
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(bool(report["missing_scores"]) or (args.stage == "full" and report["remaining_to_585"] > 0))


if __name__ == "__main__":
    raise SystemExit(main())

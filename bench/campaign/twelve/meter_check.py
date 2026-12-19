"""Reconcile local billing and show price sensitivity. No calls, no ranking.

Only use the candidate and baseline task summaries and the catalog tariff.
A cache count inferred from the bill is conditional on the three prices
and absence of other charges. It is not a measurement by the Harbor proxy.
"""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal
from itertools import product

from . import summary as s
from .references import resources

# Nano-USD per token, from the reported route for both series.
INPUT, CACHE, OUTPUT = 40, 3, 300


def split(prompt, output, usd):
    if min(prompt, output) < 0:
        raise ValueError("Invalid token count")
    nanodollars = Decimal(usd) * 10**9
    if not nanodollars.is_finite() or nanodollars != int(nanodollars):
        raise ValueError("Invalid charge precision")
    inferred, remainder = divmod(INPUT * prompt + OUTPUT * output - int(nanodollars), INPUT - CACHE)
    if remainder or not 0 <= inferred <= prompt:
        raise ValueError("No exact reconciliation at this tariff")
    return inferred


def controls(directory):
    fields = ("folder", "timeout_requested", "first_failed", "allow_explicit_recheck")
    want = set(product((".", "package"), ("default", "3", "60", "150"), "01", "01"))
    for v in (31, 33):
        with (directory / f"deadlines{v}.csv").open(newline="", encoding="utf-8") as f:
            records = list(csv.DictReader(f))
        if len(records) != 32 or {tuple(row[k] for k in fields) for row in records} != want:
            raise ValueError("Incomplete timeout controls")
        for r in records:
            original = 60 if r["timeout_requested"] == "default" else int(r["timeout_requested"])
            custom = original != 60
            explicit = bool(int(r["allow_explicit_recheck"]))
            expected = [original] * (1 if custom and not explicit else 2)
            observed = list(map(int, r["seconds_requested_per_command"].split()))
            valid = (expected == observed and int(r["notices"]) == int(custom)
                     and int(r["outstanding"]) == int(custom and not explicit))
            if int(valid) != int(r["correct"]):
                raise ValueError("Incorrect timeout verdict")
        yield {"series": v, "cases": len(records), "correct": sum(int(r["correct"]) for r in records),
                   "shell_calls": sum(len(r["seconds_requested_per_command"].split()) for r in records),
                   "scripted_turns": sum(int(r["model_turns"]) for r in records),
                   "open_checks": sum(int(r["outstanding"]) for r in records)}


def reconcile(old, new):
    s.check(old, s.COMMON, s.BASE)
    s.check(new, s.TASKS, s.CANDIDATE)
    with (s.HERE / "proposals.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lookup = {(r["task"], r["attempt"]): r for r in rows}
    if len(lookup) != len(rows) or set(lookup) != {(r["task"], r["attempt"]) for r in new}:
        raise ValueError("Incorrect proposal coverage")
    details = []
    for version, data in ((32, old), (33, new)):
        for r in data:
            task, attempt = r["task"], r["attempt"]
            reserved = Decimal(0)
            if version == 33:
                q = lookup[task, attempt]
                frozen = q["frozen_verdict"]
                if frozen not in ("pass", "fail") or (frozen != r["verdict"]
                        and r["stop"] not in ("budget", "local_deadline")):
                    raise ValueError("Unexplained difference between stopped and frozen verdict")
                reserved = Decimal(q["reserved_usd"])
                if reserved and (r["stop"] != "local_deadline" or reserved != Decimal("0.17")):
                    raise ValueError("Unexpected reservation")
                if not 0 <= int(q["repeated_proposals"]) <= int(q["commands_proposed"]):
                    raise ValueError("Invalid repeat counter")
                if not 0 <= int(q["generations_observed"]) <= int(r["calls"]):
                    raise ValueError("Invalid generation count")
            prompt, output = int(r["prompt_tokens"]), int(r["output_tokens"])
            paid = Decimal(r["usd_with_reserves"]) - reserved
            cache = split(prompt, output, paid)
            details.append({"series": version, "task": task, "attempt": attempt, "prompt": prompt, "output": output,
                                "inferred_cached": cache, "reported_usd": f"{paid:.9f}", "reserved_usd": f"{reserved:.9f}"})
    aggs = []
    for version, panel, tasks in ((32, "common", s.COMMON), (33, "common", s.COMMON),
                                  (33, "added", s.ADDED), (33, "all", s.TASKS)):
        selected = [d for d in details if d["series"] == version and d["task"] in tasks]
        n = len(selected)
        prompt, cache, out = (sum(r[key] for r in selected) for key in ("prompt", "inferred_cached", "output"))
        paid = sum(Decimal(r["reported_usd"]) for r in selected)
        held = sum(Decimal(r["reserved_usd"]) for r in selected)
        # Entirely cached and entirely uncached are two extremes on the recorded tokens.
        prices = [Decimal(resources.price(prompt, k, out)) / resources.UNIT / n for k in (prompt, cache, 0)]
        aggs.append({"series": version, "panel": panel, "trials": n, "inferred_cache_pct": f"{100*cache/prompt:.2f}",
                         "paid_per_trial_usd": f"{paid/n:.9f}", "reserved_total_usd": f"{held:.9f}",
                         "output_usd": f"{Decimal(out*OUTPUT)/10**9:.9f}", "input_usd": f"{paid-Decimal(out*OUTPUT)/10**9:.9f}",
                         "hub_all_cached_per_trial": f"{prices[0]:.9f}", "hub_inferred_per_trial": f"{prices[1]:.9f}",
                         "hub_uncached_per_trial": f"{prices[2]:.9f}"})
    return {"tariff.csv": s.table(details), "sensitivity.csv": s.table(aggs),
            "rechecks.csv": s.table(list(controls(s.HERE)))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    outputs = reconcile(s.read(s.baseline_path()), s.read(s.HERE / "trials.csv"))
    for name, body in outputs.items():
        dest = s.HERE / name
        if args.write:
            dest.write_text(body, encoding="utf-8", newline="\n")
        elif dest.read_bytes() != body.encode():
            raise ValueError(f"{name} needs regeneration")
    print(outputs["sensitivity.csv"], outputs["rechecks.csv"], sep="")


if __name__ == "__main__":
    main()

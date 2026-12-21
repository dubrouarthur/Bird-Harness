"""Refusals and grader outcomes, Qwen high, only the fixed first attempts.

Run PYTHONPATH=bench/campaign python -m random20.refusals143
Rows overlap and must never be added. pooled uses each available verdict once.
paired compares both arms on the same graded slots. measured requires both run
counters in both arms. flipped is the subset of measured with opposite verdicts.
Grade buckets refer to new assertions (DeepSWE) or CTRF tests (Terminal). An
answer is a controller stop, not proof of completion. open_issue is a separate
flag. Counts are per trial, not independent samples of new tasks.

runs_refused mixes duplicate commands, idle stops, current failures and other
guards. No command, guard, sequence, or causal effect can be reconstructed
from the counter. 'runs' is a controller count, not the number of shell calls.
No spend is attributed to refusals. Money is whole-trial inference only.
"""

import csv
import sys
from collections import Counter

if __package__:
    from . import paired88
else:
    import paired88

BASE = 117
VERSIONS = (117, 118, 119, 120, 124, 126, 139)
DS = "deep-swe"


def scope(arms, suite):
    """Call after paired88.experiments() validates receipt identity, meters and grades."""
    expected = {
        i for i, p in paired88.PLAN.items() if i <= 20 and p["benchmark"] == suite
    }
    selected = {}
    for version in VERSIONS:
        rows = selected[version] = {}
        for i in sorted(expected.intersection(arms.get(version, {}))):
            row = arms[version][i]
            paired88.require(
                (
                    row["v"],
                    row["slot"],
                    row["attempt"],
                    row["benchmark"],
                    row["revision"],
                    row["task"],
                )
                == (
                    version,
                    i,
                    "1",
                    suite,
                    paired88.PILOTS[version],
                    paired88.PLAN[i]["task"],
                ),
                "wrong trial",
            )
            if suite == DS:
                paired88.require(
                    row.get("local_loopback") is True
                    and row.get("submit_offered") == 1,
                    "wrong DS profile",
                )
            paired88.require(
                type(row["reward"]) is int and row["reward"] in (0, 1),
                "missing verdict",
            )
            c = row.get("counters", {})
            paired88.require(
                isinstance(c, dict)
                and all(
                    type(c[k]) is int and c[k] >= 0
                    for k in ("runs", "runs_refused")
                    if k in c
                ),
                "invalid counter",
            )
            if "open_issue" in row:
                paired88.require(type(row["open_issue"]) is bool, "invalid open_issue")
            rows[i] = row
    return expected, selected


def complete(row):
    return {"runs", "runs_refused"} <= row.get("counters", {}).keys()


def cohorts(selected):
    yield "pooled", "all", "all", [r for arm in selected.values() for r in arm.values()]
    base = selected[BASE]
    for v, arm in selected.items():
        if not arm:
            continue
        yield "observed", v, v, list(arm.values())
        if v == BASE:
            continue
        common = sorted(base.keys() & arm.keys())
        measured = [i for i in common if complete(base[i]) and complete(arm[i])]
        flipped = [i for i in measured if base[i]["reward"] != arm[i]["reward"]]
        for kind, slots in (
            ("paired", common),
            ("measured", measured),
            ("flipped", flipped),
        ):
            for side in (BASE, v):
                if slots:
                    yield kind, v, side, [selected[side][i] for i in slots]


def summary(rows, suite):
    observed = [r for r in rows if "runs_refused" in r.get("counters", {})]
    refused = [r for r in observed if r["counters"]["runs_refused"] > 0]
    by_slot = Counter()
    for r in refused:
        by_slot[r["slot"]] += r["counters"]["runs_refused"]
    top = sorted(by_slot.items(), key=lambda x: (-x[1], x[0]))[:3]
    counts = [
        (r["f2p_passed"], r["f2p_total"])
        if suite == DS
        else (r["ctrf"]["passed"], r["ctrf"]["tests"])
        for r in rows
    ]
    both = [r for r in rows if complete(r)]
    partial = sum(
        bool({"runs", "runs_refused"} & r.get("counters", {}).keys())
        and not complete(r)
        for r in rows
    )
    answered = [r for r in rows if r.get("stop") == "answer"]
    return {
        "trials": len(rows),
        "slots": " ".join(map(str, sorted({r["slot"] for r in rows}))),
        "telemetry_both": len(both),
        "telemetry_one": partial,
        "telemetry_neither": len(rows) - len(both) - partial,
        "refusal_known": len(observed),
        "with_refusal": len(refused),
        "pct_with_refusal": round(100 * len(refused) / len(observed), 2)
        if observed
        else "",
        "refused_events": sum(by_slot.values()) if observed else "",
        "top_slots_counts": " ".join(f"{i}={n}" for i, n in top),
        "top3_events": sum(n for _, n in top) if observed else "",
        "runs_with_both": sum(r["counters"]["runs"] for r in both) if both else "",
        "answer": len(answered),
        "answer_no_issue": sum(r.get("open_issue") is False for r in answered),
        "issue": sum(r.get("open_issue") is True for r in rows),
        "issue_unknown": sum("open_issue" not in r for r in rows),
        "stop_unknown": sum(not r.get("stop") for r in rows),
        "grade_none": sum(p == 0 for p, _ in counts),
        "grade_some": sum(0 < p < t for p, t in counts),
        "grade_all": sum(p == t for p, t in counts),
        "preserved_old": sum(r["p2p_passed"] == r["p2p_total"] for r in rows)
        if suite == DS
        else "",
        "no_patch": sum(r["patch"] == 0 for r in rows) if suite == DS else "",
        "calls": sum(r["calls"] for r in rows),
        "inference_nano_usd": sum(r["nano"] for r in rows),
    }


def report(arms):
    for suite in paired88.SUITES:
        expected, selected = scope(arms, suite)
        for group, candidate, side, rows in cohorts(selected):
            for reward in (0, 1):
                subset = [r for r in rows if r["reward"] == reward]
                if subset:
                    yield dict(
                        benchmark=suite,
                        cohort=group,
                        candidate=candidate,
                        arm=side,
                        graded_slots=len({r["slot"] for r in rows}),
                        draw_slots=len(expected),
                        outcome="pass" if reward else "fail",
                        **summary(subset, suite),
                    )


if __name__ == "__main__":
    result = list(report(paired88.experiments()))
    if not result:
        raise SystemExit("No graded trials")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(result[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)

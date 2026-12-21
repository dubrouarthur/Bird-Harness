"""Frozen DeepSWE recovery costs. Reuses existing grades without changing any rank."""

import hashlib
import json
from pathlib import Path

from random20 import paired88 as p

# The six jobs verified against both verdict and postgrade. Slot 14 is
# intentionally absent: its first attempts are already in the main panel.
JOBS = {
    "6b28629d62bd251637e094c4": (117, (34, 54)),
    "6b28629e1ba84414f28810f7": (119, (34, 54)),
    "6b28629f1ba84414f28810f9": (120, (34, 54)),
    "6b2863c81ba84414f2881179": (118, (7, 4)),
    "6b2863c71ba84414f2881177": (119, (15,)),
    "6b2863c61ba84414f2881173": (120, (15, 17)),
}
PARTIAL = (118, 4)
PARTIAL_SHA = "ba40dd30ce9b9d58e0b18cc3845244c533c8678144ceed1a9daf7fbfebf094eb"
# Pin only these ten receipts, independent of order and of any future jobs.
GRADED_SHA = "8199055b4a71cbfa41e0befd92a1c1548fe26c884a3cba04bf7df11070b36185"


def inputs():
    graded = [r for arm in p.experiments().values() for r in arm.values() if r.get("profile_job") in JOBS]
    partial = p.pinned(Path(__file__).with_name("interruption138.csv").resolve(), PARTIAL_SHA)
    return graded, partial


def ledger(graded, partial):
    """Reject missing, duplicate or reclassified observations. Costs in nanoUSD."""
    expected = {(v, i): job for job, (v, slots) in JOBS.items() for i in slots}
    p.require(len(expected) == 11 and len(graded) == 10 and len(partial) == 1, "coverage")
    # Validate task, attempt, patch, test totals, grade and inference receipt.
    p.group(graded, versions=p.PILOTS, matched=False)
    groups = {kind: {"slots": 0, "solved": 0, "calls": 0, "nano": 0} for kind in ("restored", "repeated")}
    for r in graded:
        key = r["v"], r["slot"]
        p.require(key != PARTIAL and key in expected and r["profile_job"] == expected[key], "job or slot")
        del expected[key]
        p.require(r["benchmark"] == "deep-swe", "suite")
        failed = sum(r[k + "_total"] - r[k + "_passed"] for k in ("f2p", "p2p"))
        p.require(sum(r["postgrade_classes"].values()) == failed, "postgrade")
        kind = "restored" if r["attempt"] == "1" else "repeated"
        p.require((kind == "repeated") == (r["slot"] in (34, 54)), "repetition")
        g = groups[kind]
        g["slots"] += 1
        g["solved"] += r["reward"]
        g["calls"] += r["calls"]
        g["nano"] += r["nano"]

    data = json.dumps(
        sorted(graded, key=lambda r: (r["v"], r["slot"])), sort_keys=True, separators=(",", ":")
    )
    p.require(hashlib.sha256(data.encode()).hexdigest() == GRADED_SHA, "verified receipts changed")

    row = partial[0]
    v, i = PARTIAL
    p.require(set(expected) == {PARTIAL} and row["profile_job"] == expected[PARTIAL], "partial job")
    p.require((row["v"], row["slot"], row["revision"]) == (str(v), str(i), p.PILOTS[v]), "partial identity")
    p.require(row["benchmark"] == p.PLAN[i]["benchmark"] and p.PLAN[i]["attempt"] == "1", "partial suite")
    p.require(row["source"] == "meter" and "reward" not in row, "partial cannot be graded")
    p.require((int(row["calls"]), int(row["nano_usd"])) == (480, 229256332), "last cumulative meter")
    groups["partial"] = {"slots": 1, "calls": int(row["calls"]), "nano": int(row["nano_usd"])}
    return groups


def audit():
    return ledger(*inputs())


if __name__ == "__main__":
    totals = audit()
    for name, values in totals.items():
        print(name, values)
    print("Observed inference floor in nanoUSD", sum(g["nano"] for g in totals.values()))

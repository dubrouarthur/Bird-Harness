"""Audit the first complete recent Bird panel, using only scored receipts and public action counts."""
from statistics import median

from random20 import paired88 as p
from random20.analysis125 import sample

WITNESSES = ("openhands-sdk", "deepseek-harness", "claude-code")
SLOTS = tuple(i for i, x in sorted(p.PLAN.items()) if x["benchmark"] == "deep-swe" and x["attempt"] == "1")


def diagnostic(arm, public):
    p.require(len(SLOTS) == 11 and set(arm).issuperset(SLOTS), "incomplete first attempts")
    rows = [arm[i] for i in SLOTS]
    for i, x in zip(SLOTS, rows):
        p.require(x["revision"] == p.PILOTS[119] and x["slot"] == i and x["task"] == p.PLAN[i]["task"]
                  and str(x["attempt"]) == "1", "mismatched trial")
    fails = [x for x in rows if not x["reward"]]
    scored = {h: sum(r[i] for i in SLOTS) for h, r in p.REFERENCE.items()}
    wins = len(rows) - len(fails)
    stats = dict(solved=wins, rank=1 + sum(n > wins for n in scored.values()),
                 tied=1 + sum(n == wins for n in scored.values()), calls=sum(x["calls"] for x in rows),
                 empty=sum(x["patch"] == 0 for x in rows),
                 missed_new=sum(x["f2p_passed"] < x["f2p_total"] for x in fails),
                 broken_old=sum(x["p2p_passed"] < x["p2p_total"] for x in fails),
                 late_command=sum(x.get("last_test_command", 0) > x.get("last_write_ok", 0) > 0 for x in rows),
                 early_command=sum(0 < x.get("first_test_command", 0) < x.get("first_write_request", 0)
                                   for x in rows))
    for h in WITNESSES:
        ref = [r for r in public if r["harness"] == h]
        p.require(len(ref) == 33 and {(r["slot"], r["attempt"]) for r in ref}
                  == {(i, j) for i in SLOTS for j in (1, 2, 3)}, "incomplete reference")
        p.require(all(r["passed"] == p.REFERENCE[h][r["slot"] + 20 * (r["attempt"] - 1)] for r in ref),
                  "public verdict mismatch")
        one = [r for r in ref if r["attempt"] == 1]
        stats[h] = (scored[h], sum(r["calls"] for r in one), sum(r["passed"] for r in ref),
                    sum(r["suite_pre"] > 0 for r in ref))
    focus = [r for r in public if r["harness"] in WITNESSES and r["slot"] == 18]
    stats["ofetch"] = (sum(r["passed"] for r in focus), median(r["calls"] for r in focus),
                       min(r["suites"] for r in focus), max(r["suites"] for r in focus),
                       sum(r["suite_pre"] > 0 for r in focus))
    return stats


if __name__ == "__main__":
    arms = p.experiments()
    public = sample()
    print(diagnostic(arms[119], public))
    for i in SLOTS:
        x = arms[119][i]
        print(i, x["task"], x["calls"], x["patch"], x["f2p_total"] - x["f2p_passed"],
              x["p2p_total"] - x["p2p_passed"], x["reward"])
    for v in (117, 118, 119, 120, 124):
        x = arms[v][18]
        print("ofetch", v, x["calls"], x["tools"]["looks_test"], x["f2p_passed"], x["p2p_passed"])

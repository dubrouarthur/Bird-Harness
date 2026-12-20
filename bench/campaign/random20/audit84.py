"""Audit one panel. Keep task weights, retry costs and diagnostics separate."""
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction
from math import comb
from pathlib import Path

from random20 import results, draw

HERE = Path(__file__).parent
BASE = "9bffc00624cffa657ad320ab63f4f01d377a4911"


def rows(filename):
    with (HERE / filename).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def scored(batch, revision):
    results.summarize(batch, revision)
    return {int(r["slot"]): r for r in batch if r["status"] in ("pass", "fail")}


def paired(batch, revision, before=None):
    """Treat matching attempt numbers as blocks, never assume identical random seeds."""
    current = scored(batch, revision)
    prior = scored(results.read(HERE / "trials52.csv") if before is None else before, BASE)
    both = sorted(current.keys() & prior.keys())
    if not both:
        raise ValueError("No matching grades")
    left, right = [[table[i] for i in both] for table in (prior, current)]
    def describe(data):
        return dict(n=len(data), successes=sum(r["status"]=="pass" for r in data),
                    calls=sum(int(r["calls"]) for r in data),
                    usd=sum(Decimal(r["usd"]) for r in data),
                    rates=results.task_means(data))
    discordant = Counter((a["status"], b["status"]) for a,b in zip(left,right,strict=True))
    return dict(first=describe(left), second=describe(right),
                wins=discordant["fail","pass"], losses=discordant["pass","fail"],
                unpaired=sorted(current.keys()-prior.keys()), slots=both)


def sign_test(gains, losses):
    n = gains + losses
    return min(Fraction(1), Fraction(2*sum(comb(n,k) for k in range(min(gains,losses)+1)), 2**n))


def bounds(batch, revision):
    """Identification bounds, no imputation. Equal weight to both suites at the end."""
    s = results.summarize(batch, revision)
    out = {}
    for key, (_, tasks) in draw.SIZES.items():
        total = 3*tasks
        out[key] = (Fraction(s[key]["wins"],total),
                    Fraction(s[key]["wins"]+total-s[key]["graded"],total))
    out["overall"] = tuple(sum(col)/len(out) for col in zip(*out.values(),strict=True))
    return out


def incidents(batch, revision, events):
    active = scored(batch,revision)
    plan = {int(row["slot"]):row for row in rows("schedule.csv")}
    seen=set()
    for r in events:
        k=int(r["slot"])
        if k not in plan or k in active or k in seen or any(r[f]!=v for f,v in plan[k].items()):
            raise ValueError("Unexpected incident key or duplicate grade")
        if not (r["stop"] and int(r["calls"])>0 and Decimal(r["usd"]).is_finite()
                and Decimal(r["usd"])>=0):
            raise ValueError("Missing or invalid incident receipt")
        seen.add(k)
    return len(events),sum(int(r["calls"]) for r in events),sum(Decimal(r["usd"]) for r in events)


def macro(panel, slots):
    """Reconstruct suite membership from the frozen schedule, never from row order."""
    plan = {int(r["slot"]):r for r in rows("schedule.csv")}
    if not slots or len(set(slots))!=len(slots) or set(slots)-plan.keys():
        raise ValueError("Bad slots")
    result={}
    for name, verdicts in panel.items():
        suites=[]
        for suite in draw.SIZES:
            by_task={}
            for i in slots:
                if plan[i]["benchmark"]!=suite:
                    continue
                value=verdicts[i][0]
                if value not in ("pass","fail"):
                    raise ValueError("Unscored reference")
                by_task.setdefault(plan[i]["task"],[]).append(int(value=="pass"))
            if not by_task:
                raise ValueError("Missing suite")
            suites.append(sum(Fraction(sum(v),len(v)) for v in by_task.values())/len(by_task))
        result[name]=sum(suites)/len(suites)
    return result

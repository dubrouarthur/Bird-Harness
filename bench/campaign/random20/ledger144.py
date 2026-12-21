"""Reconcile the frozen H139 panel, with costs separate from task scores."""

import hashlib

from random20 import collect139 as c
from random20 import paired88 as p

INCIDENT_SHA = "3dbe62a7e048872beac0c94a734564abda1b7c281ca8d5811f27c226d4a84e83"


def reconcile(graded):
    raw = (p.HERE / "incident139.json").read_bytes()
    c.need(hashlib.sha256(raw).hexdigest() == INCIDENT_SHA, "changed incident")
    job, _ = c.JOBS["33f"]
    incident = c.incident_cost(job, 3, c.parse(raw.decode()), (320, 122234060))
    p.group(graded, versions={139: c.REVISION}, matched=False)
    schedule = {s: j for j, slots in c.JOBS.values() for s in slots}
    rows = graded + [incident]
    c.need(
        len(rows) == 20 and {r["slot"] for r in rows} == set(schedule),
        "missing or duplicated slot",
    )
    for record in rows:
        s = record["slot"]
        c.need(
            record.get("profile_job") == schedule[s] and p.PLAN[s]["attempt"] == "1",
            "job binding",
        )
    for j, slots in c.JOBS.values():
        used = sum(r["nano"] for r in rows if r["profile_job"] == j)
        c.need(used <= c.profile(slots[0])["cap_nano"], "cumulative job cap")
    return {
        "graded": len(graded),
        "solved": sum(r["reward"] for r in graded),
        "graded_calls": sum(r["calls"] for r in graded),
        "graded_nano": sum(r["nano"] for r in graded),
        "extra_calls": incident["calls"],
        "extra_nano": incident["nano"],
        "observed_nano": sum(r["nano"] for r in rows),
    }


def audit(arms):
    return reconcile([r for i, r in arms[139].items() if p.PLAN[i]["attempt"] == "1"])


if __name__ == "__main__":
    print(audit(p.experiments()))

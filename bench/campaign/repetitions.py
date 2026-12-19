"""Recompute the paired three-attempt pilot. No sampling of the published leaderboard."""
import itertools
import math
import statistics
from pathlib import Path
from classic import CLOCK
from evolution import read
from expansion import audit

HERE = Path(__file__).parent
EXPECTED = {(name, str(n)) for name in CLOCK for n in range(1,4)}


def summarize(rows, original):
    audit(rows, "full")
    if len(rows) != len(EXPECTED) or {(r["task"],r["attempt"]) for r in rows} != EXPECTED:
        raise ValueError("expected three distinct attempts per task")
    if sorted((r for r in rows if r["attempt"] == "1"),key=lambda x:x["task"]) != sorted(original,key=lambda x:x["task"]):
        raise ValueError("original trial changed")
    for r in rows:
        if (r["model"],r["protocol"],r["effort"]) != ("Qwen4-35B-A3B","local-task-clock-fp-unknown","high"):
            raise ValueError("unexpected settings")
        if r["verdict"] not in ("pass","fail") or r["stop"] not in ("answer", "stuck") or not 0<float(r["seconds"])<=CLOCK[r["task"]]:
            raise ValueError("require a time-bounded scored snapshot")
        for field in ("prompt_tokens","output_tokens","calls"):
            if int(r[field]) <= 0:
                raise ValueError("invalid usage")
        if not math.isfinite(float(r["usd_with_reserves"])) or not 0 < float(r["usd_with_reserves"]) <= 0.212:
            raise ValueError("cost required")
    scores = {(r["task"],r["attempt"]):int(r["verdict"]=="pass") for r in rows}
    by_task = [sum(scores[t,str(i)] for i in range(1,4)) for t in CLOCK]
    return {
        "wins":sum(by_task),
        "task":by_task,
        "round":[sum(scores[t,str(i)] for t in CLOCK) for i in range(1,4)],
        "all":by_task.count(3), "any":len(by_task)-by_task.count(0),
        "cost":math.fsum(float(r["usd_with_reserves"]) for r in rows),
        "seconds":statistics.mean(float(r["seconds"]) for r in rows),
        "calls":sum(int(r["calls"]) for r in rows),
        "tokens":sum(int(r["prompt_tokens"])+int(r["output_tokens"]) for r in rows),
    }


def interval(old,new):
    """Enumerate 4**4 paired task draws. Each draw keeps all six observations for that task."""
    deltas=[b-a for a,b in zip(old["task"],new["task"],strict=True)]
    vals=sorted(100*sum(v)/12 for v in itertools.product(deltas,repeat=4))
    return (vals[math.ceil(.025*len(vals))-1], vals[math.ceil(.975*len(vals))-1])


def relative(a,b):
    """The leaderboard formula, with the reference set restricted to two local candidates."""
    best=max(a["wins"],b["wins"]) or 1
    cheap=min(a["cost"],b["cost"])
    return [70*r["wins"]/best+30*cheap/r["cost"] for r in (a,b)]


def visual(a,b):
    labels=["Annulation asynchrone","Planning","SPARQL","SQLite"]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="366" viewBox="0 0 800 366" role="img" aria-labelledby="heading detail">',
         '<title id="heading">Bird · Terminal-Bench 2.1 · Qwen4-35B-A3B</title>',
         f'<desc id="detail">Succès sur douze tentatives. Version 26, {a["wins"]}. Version 27, {b["wins"]}. Évaluation locale.</desc>',
         '<rect width="800" height="366" rx="14" fill="#f3f6fa"/>',
         '<g fill="#132c49" font-family="system-ui, sans-serif">',
         '<text x="26" y="38" font-size="21" font-weight="700">Terminal-Bench 2.1 · Qwen4-35B-A3B</text>',
         '<text x="26" y="65" font-size="15">Essais locaux · 4 tâches × 3 tentatives par version</text>']
    for i, label in enumerate(labels):
        svg += [f'<text x="26" y="{141+i*45}" font-size="16">{label}</text>']
    for j,d in enumerate([a,b]):
        x=258+253*j
        color=("#435c83","#006859")[j]
        svg += [f'<text x="{x}" y="104" fill="{color}" font-size="18" font-weight="700">#{26+j} · {d["wins"]}/12</text>']
        for k,w in enumerate(d["task"]):
            y=121+45*k
            for i in range(3):
                fill=color if i<w else "#dce3ee"
                svg += [f'<rect x="{x+i*54}" y="{y}" width="49" height="26" rx="4" fill="{fill}"/>']
            svg += [f'<text x="{x+173}" y="{y+20}" font-size="16">{w}/3</text>']
        svg += [f'<text x="{x}" y="316" font-size="16">{d["cost"]:.5f} USD au total</text>']
    svg += ['<text x="26" y="348" font-size="14">Les barres comptent les réussites. Aucune position officielle.</text>','</g></svg>']
    (HERE/"repetitions.svg").write_text("\n".join(svg)+"\n")


def report():
    a,b=(summarize(read(f"three{n}.csv"),read(f"paired{n}.csv")) for n in (26,27))
    if read("three26.csv")[0]["candidate"] == read("three27.csv")[0]["candidate"]:
        raise ValueError("duplicate candidate")
    print("26",a)
    print("27",b)
    print("paired interval", interval(a,b),"relative scores",relative(a,b))
    visual(a,b)


if __name__=="__main__":
    report()

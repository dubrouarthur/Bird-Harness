"""Report all attempts from two fixed, explicitly non-Hub diagnostic panels."""
from pathlib import Path
import csv
from collections import Counter

ROOT=Path(__file__).parent
PILOT={"base":"82","new":"83"}
REPLICA={"base":"82","middle":"83","new":"84"}
FIELDS="result accepted repair calls prompt output usd_nano ms refused pages checks".split()


def read(stage):
    if stage not in ("pilot","replica"):
        raise ValueError("unregistered panel")
    with (ROOT / (stage+".csv")).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def panel(rows, revisions):
    index={}
    for record in rows:
        key=record["build"],int(record["case"])
        if key in index:
            raise ValueError("duplicate observation")
        r={k:int(record[k]) for k in FIELDS}
        if (min(r.values())<0 or not 1<=r["calls"]<=(6 if key[1]<12 else 10)
                or not r["usd_nano"] or not r["prompt"]
                or not 0<=r["result"]<=r["accepted"]<=r["repair"]<=1
                or r["result"] != int(r["accepted"] and not r["refused"])
                or (r["accepted"] and (record["stop"]!="answer"
                    or key[1]>=12 and (not int(record["after"]) or not int(record["write"]))
                    or key[1]>=24 and not int(record["before"])))):
            raise ValueError("inconsistent observation")
        index[key]=r
    if set(index)!={(build,j) for build in revisions for j in range(36)}:
        raise ValueError("missing or unexpected attempt")
    return index


def totals(index, build, cases=range(36)):
    out=Counter()
    for j in cases:
        out.update(index[build,j])
    return out


def brief(en, link):
    evidence=panel(read("replica"),REPLICA)
    url=link+"/random20/feedback84/"
    rows=[f"### [Bird 82 → 84 · {'internal checks' if en else 'contrôles internes'}]({url})", "",
          ("| Bird | Verified / 36 | Lookup | JSON | Python | Calls | Inference USD |" if en else
           "| Bird | Vérifiés / 36 | Lecture | JSON | Python | Appels | Inférence USD |"),
          "|---|---:|---:|---:|---:|---:|---:|"]
    for key,label in REPLICA.items():
        total=totals(evidence,key)
        details=" | ".join(f"{totals(evidence,key,range(n,n+12))['accepted']}/12" for n in (0,12,24))
        rows.append(f"| {label} | {total['accepted']}/36 | {details} | {total['calls']} | {total['usd_nano']/1e9:.5f} |")
    rows.extend(["",("Qwen4‑35B‑A3B high. Three synthetic task families, one trial per case. No Hub score or production release." if en else
                     "Qwen4‑35B‑A3B élevé. Trois familles synthétiques, un essai par cas. Aucun score Hub ni déploiement en production."),""])
    return rows

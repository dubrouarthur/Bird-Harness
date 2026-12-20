"""Report all attempts from separate, explicitly non-Hub diagnostic panels."""
from pathlib import Path
import csv
from collections import Counter

ROOT=Path(__file__).parent
PILOT={"base":"82","new":"83"}
REPLICA={"base":"82","middle":"83","new":"84"}
FIELDS="result accepted repair calls prompt output usd_nano ms refused pages checks".split()


def read(stage):
    if stage not in ("pilot","replica","git85","lookup86","stress86"):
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


def git_panel(records):
    """Distinguish a correct commit from a turn completed before the diagnostic cutoff."""
    index={}
    flags="repair accepted delivered clean branch reviewed verified result".split()
    counts="calls prompt output usd_nano before after checks write stage commit refused".split()
    for row in records:
        key=row["build"],int(row["case"])
        r={k:int(row[k]) for k in flags+counts}
        if (key in index or min(r.values())<0 or max(r[f] for f in flags)>1
                or not 1<=r["calls"]<=18 or min(r["prompt"],r["usd_nano"])<=0
                or row["stop"] not in ("answer","horizon")
                or (row["stop"]=="horizon" and r["calls"]!=18)
                or r["checks"]<r["before"]+r["after"]
                or (r["delivered"] and not r["commit"])
                or (r["accepted"] and (row["stop"]!="answer" or not all(
                    r[k] for k in ("before","after","clean","branch","delivered"))))
                or r["result"]!=int(bool(r["accepted"] and r["stage"] and r["verified"]
                    and r["reviewed"] and not r["refused"]))):
            raise ValueError("invalid Git observation")
        index[key]=r
    if set(index)!={(build,j) for build in ("base","new") for j in range(12)}:
        raise ValueError("missing or unexpected Git trial")
    return index


def git_brief(en,link):
    data=git_panel(read("git85"))
    a,b=(totals(data,build,range(12)) for build in ("base","new"))
    label="isolated Git tasks" if en else "tâches Git isolées"
    title=f"[Bird 84 → 85 · {label}]({link}/random20/feedback84/git85.csv)"
    commits=f"{a['delivered']}/12 → {b['delivered']}/12"
    final=f"{a['result']}/12 → {b['result']}/12"
    calls=f"{a['calls']} → {b['calls']}"
    if en:
        return f"{title} · Correct commits {commits} · Completed within 18 calls {final} · Calls {calls}. Separate synthetic test."
    return f"{title} · Commits corrects {commits} · Terminés en 18 appels maximum {final} · Appels {calls}. Test synthétique distinct."


def lookup_brief(en,link):
    url=link+"/random20/feedback84/"
    rows = [f"### [Bird 85 → 86 · {'paired diagnostics' if en else 'diagnostics appariés'}]({url})", "",
            (f"![Verified cases per version on three separate sets]({url}trend-en.svg)" if en else
             f"![Cas vérifiés par version sur trois séries distinctes]({url}trend-fr.svg)"), "",
            ("| Trial set | Bird | Verified | No refusals and verified | Calls | Inference USD |" if en else
             "| Série | Bird | Vérifiés | Vérifiés sans refus | Appels | Inférence USD |"),
            "|---|---:|---:|---:|---:|---:|"]
    for stage,en_name,fr_name in (("lookup86","Fresh cases","Nouveaux cas"),("stress86","Extra matches + edits","Leurres et modifications")):
        records=read(stage)
        index=panel(records, PILOT)
        for record in records:
            j=int(record["case"])
            expected=record["build"]=="new" and (stage=="stress86" or j<12)
            if int(record["note"])!=int(expected) or int(record["first_seen"])!=int(j<12):
                raise ValueError("unexpected context or treatment")
        for build,tag in (("base","85"),("new","86")):
            t=totals(index,build)
            rows.append(f"| [{en_name if en else fr_name}]({url}{stage}.csv) | {tag} | {t['accepted']}/36 | {t['result']}/36 | {t['calls']} | {t['usd_nano']/1e9:.5f} |")
    rows.extend(["",("Synthetic tests with Qwen4‑35B‑A3B high. Three templates, one trial per case. Bird 86 has no official rank. No deployment." if en else
        "Tests synthétiques avec Qwen4‑35B‑A3B élevé. Trois gabarits, un essai par cas. Aucun rang officiel pour la 86. Aucun déploiement."),""])
    return rows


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
    rows.extend([git_brief(en,link),""])
    return lookup_brief(en,link)+rows

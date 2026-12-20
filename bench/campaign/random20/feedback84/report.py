"""Report all attempts from separate, explicitly non-Hub diagnostic panels."""
from pathlib import Path
import csv
from collections import Counter

ROOT=Path(__file__).parent
PILOT={"base":"82","new":"83"}
REPLICA={"base":"82","middle":"83","new":"84"}
LOOKUP_BUILDS = {"base": "85", "new": "86"}
LOOKUP_SETS = (
    ("lookup86", "Fresh cases", "Nouveaux cas"),
    ("stress86", "Extra matches + edits", "Leurres et modifications"),
)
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


def lookup_panels():
    """Check each set independently before combining counts for the same two builds."""
    for stage, en_name, fr_name in LOOKUP_SETS:
        records = read(stage)
        index = panel(records, LOOKUP_BUILDS)
        for record in records:
            j = int(record["case"])
            expected = record["build"] == "new" and (stage == "stress86" or j < 12)
            if int(record["note"]) != int(expected) or int(record["first_seen"]) != int(j < 12):
                raise ValueError("unexpected context or treatment")
        yield stage, en_name, fr_name, index


def lookup_totals():
    by_build = {build: Counter() for build in LOOKUP_BUILDS}
    for _, _, _, index in lookup_panels():
        for (build, _), record in index.items():
            by_build[build].update(record)
            by_build[build]["cases"] += 1
    return by_build["base"], by_build["new"]


def comparison(en, before, after):
    """Provide the complete numerical comparison even when an image is unavailable."""
    n = before["cases"]
    verified = f"{before['accepted']}/{n} → {after['accepted']}/{n}"
    strict = f"{before['result']}/{n} → {after['result']}/{n}"
    calls = f"{before['calls']} → {after['calls']}"
    if en:
        return (f"Bird 85 → Bird 86. Verified cases {verified}. "
                f"Verified without a blocked action {strict}. Model calls {calls}.")
    return (f"Bird 85 → Bird 86. Cas vérifiés {verified}. "
            f"Cas vérifiés sans opération refusée {strict}. Appels au modèle {calls}.")


def call_change(en, before, after):
    percent = 100 * (after["calls"] - before["calls"]) / before["calls"]
    return f"{percent:+.0f}{'' if en else ' '}%".replace("-", "−")


def lookup_chart(en):
    before, after = lookup_totals()
    n = before["cases"]
    lang = "en" if en else "fr"
    title = f"{n} internal cases" if en else f"{n} cas internes"
    effort = "high" if en else "effort élevé"
    metrics = (
        ("accepted", "Verified cases", "Cas vérifiés"),
        ("result", "Verified without a blocked action", "Cas vérifiés sans opération refusée"),
        ("calls", "Total model calls", "Total des appels au modèle"),
    )
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xml:lang="{lang}" width="720" height="442" '
        'viewBox="0 0 720 442" role="img" aria-labelledby="title description">',
        f'<title id="title">Bird 85 → Bird 86 · {title}</title>',
        f'<desc id="description">{comparison(en, before, after)}</desc>',
        '<rect width="720" height="442" rx="14" fill="#f3f7fc"/>',
        '<path d="M14 0h692q14 0 14 14v46H0V14Q0 0 14 0" fill="#102852"/>',
        '<g font-family="Liberation Sans, Arial, sans-serif" font-size="24" fill="#102852">',
        f'<text x="24" y="39" font-size="27" font-weight="700" fill="#fff">{title}</text>',
        f'<text x="696" y="38" text-anchor="end" font-size="22" fill="#dbeaff">Qwen4-35B-A3B · {effort}</text>',
    ]
    for i, (metric, english, french) in enumerate(metrics):
        y = 96 + 126 * i
        calls = metric == "calls"
        limit = max(before[metric], after[metric]) if calls else n
        delta = f"{after[metric] - before[metric]:+d}".replace("-", "−")
        if calls:
            delta += f" ({call_change(en, before, after)})"
        if i:
            lines.append(f'<path d="M24 {y-36}h672" stroke="#c3d1e2"/>')
        lines.extend([
            f'<text x="24" y="{y}" font-weight="700">{english if en else french}</text>',
            f'<text x="696" y="{y}" text-anchor="end" font-weight="700" fill="#006657">{delta}</text>',
        ])
        for j, (version, row, color) in enumerate((("85", before, "#576b85"), ("86", after, "#1c59c5"))):
            value = row[metric]
            label = str(value) if calls else f"{value}/{n}"
            baseline = y + 37 + 34 * j
            lines.extend([
                f'<g id="{metric}-{version}">',
                f'<text x="24" y="{baseline}">Bird {version}</text>',
                f'<rect x="126" y="{baseline-18}" width="458" height="18" rx="4" fill="#d9e3f0"/>',
                f'<rect x="126" y="{baseline-18}" width="{458*value/limit:.2f}" height="18" rx="4" fill="{color}"/>',
                f'<text x="696" y="{baseline}" text-anchor="end" font-weight="700">{label}</text>',
                '</g>',
            ])
    return "\n".join([*lines, "</g>", "</svg>", ""])


def overview(en, link):
    before, after = lookup_totals()
    url = f"{link}/random20/feedback84"
    lang = "en" if en else "fr"
    pct = call_change(en, before, after)
    n = after["cases"]
    blocked = after["accepted"] - after["result"]
    image = f"![{comparison(en, before, after)}]({url}/comparison86-{lang}.svg)"
    if en:
        return [
            "## Bird 85 → 86 · Internal tests", "",
            f"**Bird 86 passed {after['accepted']}/{n} cases, up from {before['accepted']}/{n}, "
            f"with fewer model calls ({pct}).** Each version ran once per synthetic case "
            "using Qwen4‑35B‑A3B at high effort.", "",
            image, "",
            f"The stricter count excludes {blocked} Bird 86 runs that passed after the test runner blocked an action. "
            "These tests cover lookups, JSON edits and Python fixes. Bird 86 is experimental and has no Harness Hub score.", "",
            f"[Method and costs]({url}/) · [First 36 cases]({url}/lookup86.csv) · [Next 36 cases]({url}/stress86.csv)", "",
        ]
    return [
        "## Bird 85 → 86 · Tests internes", "",
        f"**Bird 86 réussit {after['accepted']}/{n} cas contre {before['accepted']}/{n} pour la 85, "
        f"avec moins d’appels au modèle ({pct}).** Un essai par version et par cas synthétique "
        "avec Qwen4‑35B‑A3B en effort élevé.", "",
        image, "",
        f"Le décompte strict exclut les {blocked} cas réussis par Bird 86 après un refus du banc de test. "
        "Les tests portent sur la recherche de valeurs, la modification de JSON et la correction de code Python. "
        "Bird 86 reste expérimental et n’a pas de score sur Harness Hub.", "",
        f"[Méthode et coûts]({url}/) · [36 premiers cas]({url}/lookup86.csv) · [36 cas suivants]({url}/stress86.csv)", "",
    ]


def lookup_brief(en,link):
    url=link+"/random20/feedback84/"
    rows = [f"### [Bird 85 → 86 · {'paired diagnostics' if en else 'diagnostics appariés'}]({url})", "",
            (f"![Verified cases per version on three separate sets]({url}trend-en.svg)" if en else
             f"![Cas vérifiés par version sur trois séries distinctes]({url}trend-fr.svg)"), "",
            ("| Trial set | Bird | Verified | No refusals and verified | Calls | Inference USD |" if en else
             "| Série | Bird | Vérifiés | Vérifiés sans refus | Appels | Inférence USD |"),
            "|---|---:|---:|---:|---:|---:|"]
    for stage, en_name, fr_name, index in lookup_panels():
        for build, tag in LOOKUP_BUILDS.items():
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

"""One fixed candidate. Show same-attempt results only and keep other releases separate."""

import csv
import hashlib
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import mean

from random20 import results

HERE = Path(__file__).parent
VERSION = "fa3a400a324286d59678741eac8d86bc4fe69eb2"
BIRD = "Bird 79"
DIGEST = "ac7cef8742c8912504df189999867851ac375b7cc7cb2ce5c97cbd32c195ee2c"
SUITES = {
    "terminal-bench-2.1": ("Terminal-Bench 2.1", 87, 27),
    "deep-swe": ("DeepSWE 1.1", 108, 33),
}


def snapshot(filename="matched79.csv"):
    """Default to all matched verdicts. The frozen diagnostic has only the first three."""
    path = HERE / "controls79.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Reference panel changed")
    controls = defaultdict(dict)
    with path.open() as stream:
        for x in csv.DictReader(stream):
            controls[x["harness"]][int(x["slot"])] = (x["verdict"], int(x["calls"]))
    if len(controls) != 25 or any(
        set(t) != set(range(1, 61)) for t in controls.values()
    ):
        raise ValueError("Incomplete panel")
    rows = results.read(HERE / filename)
    results.summarize(rows, VERSION)
    if any(x["status"] not in ("pass", "fail") for x in rows):
        raise ValueError("Manual incident review required")
    controls[BIRD] = {int(x["slot"]): (x["status"], int(x["calls"])) for x in rows}
    return controls, rows


def metrics(trials, slots):
    by_task = defaultdict(list)
    for i in slots:
        by_task[(i - 1) % 20].append(int(trials[i][0] == "pass"))
    score = mean(Fraction(sum(v), len(v)) for v in by_task.values())
    return (
        score,
        sum(sum(v) for v in by_task.values()),
        sum(trials[i][1] for i in slots),
    )


def position(panel, slots):
    scores = {h: metrics(data, slots)[0] for h, data in panel.items()}
    return 1 + sum(s > scores[BIRD] for s in scores.values()), Counter(scores.values())[
        scores[BIRD]
    ]


def brief(en, link, *, compact=False):
    panel, rows = snapshot("matched79.csv")
    tr = lambda a, b: a if en else b
    lines = [
        tr("### Bird 79 · partial results", "### Bird 79 · résultats partiels"),
        "",
        tr(
            "| Benchmark | Graded | Bird 79 | Local rank | Tasks with 3 verdicts |",
            "| Banc | Verdicts | Bird 79 | Rang local | Tâches avec 3 verdicts |",
        ),
        "|---|---:|---:|---:|---:|",
    ]
    for suite, (label, total, target) in SUITES.items():
        slots = [int(x["slot"]) for x in rows if x["benchmark"] == suite]
        done = sum(n == 3 for n in Counter((i - 1) % 20 for i in slots).values())
        grade = rank = "—"
        if slots:
            _, wins, _ = metrics(panel[BIRD], slots)
            grade = f"{wins}/{len(slots)}"
            place, tied = position(panel, slots)
            rank = f"{place}/26" + (
                tr(f" · {tied} tied", f" · {tied} ex æquo") if tied > 1 else ""
            )
        lines.append(
            f"| {label} | {len(slots)}/{target} | {grade} | {rank} | {done}/{total} |"
        )
    from random20 import audit84
    from random20.feedback84.report import brief as internal_brief
    comparison = audit84.paired(rows, VERSION)
    first, second = comparison["first"], comparison["second"]
    n = second["n"]
    left, right = first["successes"], second["successes"]
    events = audit84.incidents(rows, VERSION, audit84.rows("ungraded79.csv"))[0]
    scores = audit84.macro(panel, [int(x["slot"]) for x in rows])
    position_all = 1 + sum(score > scores[BIRD] for score in scores.values())
    lines += [
        "",
        tr(
            f"[{len(rows)}/60 scored attempts]({link}/random20/sessions81.md) · Local macro rank {position_all}/{len(panel)}. "
            f"On {n} matched attempts, Bird 52 solved {left} and Bird 79 solved {right}. "
            f"Model calls {first['calls']:,} → {second['calls']:,}. {events} incidents excluded. No official rank.",
            f"[{len(rows)}/60 essais notés]({link}/random20/sessions81.md) · Rang local moyen des deux bancs {position_all}/{len(panel)}. "
            f"Sur {n} essais communs, Bird 52 en réussit {left} et Bird 79 en réussit {right}. "
            f"Appels modèle {first['calls']} → {second['calls']}. {events} incidents exclus. Aucun rang officiel.",
        ),
        "",
        tr("| Local rank | Harness · matched trials | Score | Calls |", "| Rang local | Harnais · essais communs | Score | Appels |"),
        "|---:|---|---:|---:|",
    ]
    slots=[int(x["slot"]) for x in rows]
    for score in sorted(set(scores.values()), reverse=True):
        names=sorted(name for name,v in scores.items() if v==score)
        rank=1+sum(v>score for v in scores.values())
        if rank>3 and BIRD not in names:
            continue
        calls=[metrics(panel[h],slots)[2] for h in names]
        count=str(min(calls)) if min(calls)==max(calls) else f"{min(calls)}–{max(calls)}"
        display=", ".join(f"**{h}**" if h==BIRD else h for h in names)
        lines.append(f"| {rank} | {display} | {float(score):.0%} | {count} |")
    lines += [
        "",
        tr("Same ten first attempts, 5 per suite. Calls span each tie group. Bird used a different provider. Coverage 10/195 tasks (5.13%), 10/585 trials (1.71%).",
           "Dix premières tentatives, cinq par banc. Fourchette des appels par groupe d’ex æquo. Fournisseur différent pour Bird. Couverture de 10/195 tâches (5,13 %) et 10/585 essais (1,71 %)."),
        "",
    ]
    if compact:
        title = tr("## Bird 79 · Local comparison with Harness Hub",
                   "## Bird 79 · Comparaison locale avec Harness Hub")
        rank = f"{position_all}/{len(panel)}"
        summary = tr(
            f"Bird 79 passed **{right}/{n}** trials and ranked **{rank}** on the same tasks "
            f"as 25 public harnesses. Only {n}/60 trials were graded. No official rank.",
            f"Bird 79 réussit **{right}/{n}** essais et se classe **{rank}** face à 25 harnais publics "
            f"sur les mêmes essais. Seuls {n} essais sur 60 ont été notés. Aucun rang officiel.",
        )
        more = tr("Results by benchmark and local standings", "Résultats par banc et classement local")
        return [title, "", summary, "", f"<details><summary>{more}</summary>", "",
                *lines[2:], "</details>", ""]
    return lines + internal_brief(en, link)


def report():
    # Only the historical diagnostic has a test-by-test evidence file.
    panel, rows = snapshot("graded79.csv")
    older = {int(r["slot"]): r for r in results.read(HERE / "trials52.csv")}
    details = {
        r["slot"]: r
        for r in csv.DictReader((HERE / "checks79.csv").read_text().splitlines())
    }
    if set(details) != {x["slot"] for x in rows}:
        raise ValueError("Mismatch in task evidence")
    out = [
        "# Bird 79 · Qwen4‑35B‑A3B · point intermédiaire",
        "",
        "[Protocole](experiments.md) · [Tirage](schedule.csv) · [Verdicts](graded79.csv) · [Tests et jetons](checks79.csv) · [Références](controls79.csv)",
        "",
        (
            f"**{len(rows)} verdicts sur 60** au dernier relevé du 20 décembre 2026. "
            "Le tirage couvre 20/195 tâches (10,26 %). Une tâche complète exige trois verdicts. "
            "L’ordre de fin des files parallèles peut favoriser les tâches courtes. Les essais sans verdict restent hors calcul."
        ),
        "",
        "| Tâche · tentative | Bird 52 | Bird 79 | Tests | Appels 52 → 79 | Temps 79 | Inférence 79 | Réussites Hub |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        k = int(r["slot"])
        old = older.get(k, {})
        x = details[str(k)]
        yes = sum(v[k][0] == "pass" for h, v in panel.items() if h != BIRD)
        tests = (
            f"{x['passed']}/{x['tests']}"
            if x["tests"]
            else f"{x['f2p_passed']}/{x['f2p_total']} · {x['p2p_passed']}/{x['p2p_total']}"
        )
        out.append(
            f"| {r['task']} · {r['attempt']} | {old.get('status', '—')} | **{r['status']}** | {tests} | "
            f"{old.get('calls', '—')} → {r['calls']} | {float(r['seconds']):.1f} s | {Decimal(r['usd']):.5f} USD | {yes}/25 |"
        )
    out += [
        "",
        (
            "Chaque essai exige la réussite de la tâche entière. Les colonnes de tests DeepSWE suivent l’ordre des corrections et des non-régressions. "
            "Les coûts Bird couvrent les appels d’inférence des essais notés, y compris les échecs. Hébergement exclu. "
            "Le coût et la durée du Hub dépendent d’un autre dispositif de mesure."
        ),
        "",
    ]
    for suite, (label, total, target) in SUITES.items():
        slots = [int(x["slot"]) for x in rows if x["benchmark"] == suite]
        out += [f"## {label}", ""]
        if not slots:
            out.extend(["En attente du premier verdict.", ""])
            continue
        scores = {h: metrics(data, slots) for h, data in panel.items()}
        out.extend(
            [
                "| Rang local | Harnais | Réussites | Moyenne par tâche | Appels moyens |",
                "|---:|---|---:|---:|---:|",
            ]
        )
        for h, (score, wins, calls) in sorted(
            scores.items(), key=lambda x: (-x[1][0], x[0])
        ):
            rank = 1 + sum(s[0] > score for s in scores.values())
            name = "**Bird 79**" if h == BIRD else h
            out.append(
                f"| {rank} | {name} | {wins}/{len(slots)} | {100 * float(score):.2f} % | {calls / len(slots):.1f} |"
            )
        out.append("")
    out += [
        "## Portée de la comparaison",
        "",
        (
            f"[Candidat évalué](https://github.com/dubrouarthur/Bird-Harness/tree/{VERSION}) · "
            "[Harness Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z). "
            "Chaque ligne reprend les numéros exacts de tentative notés pour Bird, sans identité de graine garantie. "
            "Le rang local compte les moyennes strictement supérieures. Les ex æquo sont arithmétiques. Le Hub utilise aussi des intervalles de confiance. "
            "Modèle Qwen4‑35B‑A3B, effort élevé. Bird passe par Pearl Research, le Hub par un serveur dédié. "
            "Le catalogue annonce FP8, sans preuve de révision identique. Ce relevé indépendant ne vaut ni classement officiel ni décision de déploiement."
        ),
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    (HERE / "progress79.md").write_text(report())

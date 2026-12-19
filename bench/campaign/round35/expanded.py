"""Recompute the 48-trial development comparison offline, including both paired waves."""
import argparse
import re
from decimal import Decimal as D
from itertools import product
from pathlib import Path
from xml.etree import ElementTree

from next24 import compare
from next24.compare import fmt
from round34 import report as prior
from round35 import report as pilot
from round35.report import read, signed, total

HERE = Path(__file__).parent
FIRST = tuple(pilot.LIMITS)
SECOND = ("regex-log", "log-summary-date-ranges", "raman-fitting", "merge-diff-arc-agi-task")
ALL = FIRST + SECOND


def check_stage2(row):
    """Additional controls for the four new tasks, all with a 900-second clock."""
    if (set(row) != pilot.FIELDS or any(not isinstance(v, str) for v in row.values())
            or row["arm"] not in pilot.REVISIONS or row["candidate"] != pilot.REVISIONS[row["arm"]]
            or row["task"] not in SECOND or row["panel"] != prior.TB):
        raise ValueError("Check wave 2 task, schema and frozen revision")
    if (row["verdict"] not in prior.SCORED or row["delivered"] not in ("True", "False")
            or row["stop"] in ("", "unknown", "budget", "infra", "interrupted", "not_run")
            or row["archived_verdict"] != ("fail" if row["stop"] == "local_deadline" else row["verdict"])
            or any(row[k] for k in ("public_total", "public_passed", "contract_total", "contract_passed"))
            or not re.fullmatch(r"[a-f0-9]{64}", row["snapshot_sha256"])):
        raise ValueError("Expected verified terminal verdicts")
    for key in ("slot", "attempt", "calls", "prompt_tokens", "output_tokens", "proposed_reads",
                "proposed_bounded_reads", "proposed_commands", "proposed_writes"):
        if not re.fullmatch(r"0|[1-9][0-9]{0,15}", row[key]):
            raise ValueError("Invalid trial counts")
    if (int(row["proposed_bounded_reads"]) > int(row["proposed_reads"]) or row["reduced_calls"] != "0"
            or row["seconds_limit"] != "900" or not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3})?", row["seconds"])
            or not 0 < D(row["seconds"]) <= 900
            or row["stop"] == "local_deadline" and D(row["seconds"]) != 900):
        raise ValueError("Check the clock, read count and output cap")
    if (not all(re.fullmatch(r"[0-9]+(?:\.[0-9]{1,9})?", row[k]) for k in ("usd_with_reserves", "reserve_usd"))
            or D(row["usd_with_reserves"]) <= 0
            or D(row["reserve_usd"]) > D(row["usd_with_reserves"])
            or D(row["reserve_usd"]) and row["stop"] != "local_deadline"):
        raise ValueError("Invalid charge or reservation outside a verified deadline")


def validate(first, second):
    arms = pilot.validate(first)
    if len(second) != 24:
        raise ValueError("Wave 2 needs exactly 24 closed trials")
    for row in second:
        check_stage2(row)
    schedule = [(i, t, n) for i, b, t, n in compare.allocation() if b == compare.prices.TB and t in ALL]
    if tuple(t for i, t, n in schedule if n == 1) != ALL or len(schedule) != 24:
        raise ValueError("Expected eight frozen Terminal tasks")
    for arm, rows in zip(pilot.REVISIONS, arms, strict=True):
        rows.extend(r for r in second if r["arm"] == arm)
        rows.sort(key=lambda r: int(r["slot"]))
        if [(int(r["slot"]), r["task"], int(r["attempt"])) for r in rows] != schedule:
            raise ValueError("Missing or repeated arm, task or trial")
        prior.validate(rows)
        # A timed-out call may have no invoice. Validate every other row, without
        # reconstructing a cache hit count for the unfinished receipt.
        compare.sensitivity([row for row in rows if not D(row["reserve_usd"])])
    return arms


def sensitivity(effects):
    """Swap labels by task, never by attempt. Return leave-one-out range and exact tail counts."""
    if len(effects) not in (4, 8) or any(type(d) is not int or abs(d) > 3 for d in effects):
        raise ValueError("Expected four or eight success-count differences")
    n = len(effects)
    if n == 4:
        return (*pilot.uncertainty(effects), 16)
    net = sum(effects)
    leave_out = [D(100 * (net-d)) / (3*(n-1)) for d in effects]
    tail = sum(abs(sum(s*d for s, d in zip(signs, effects, strict=True))) >= abs(net)
               for signs in product((-1, 1), repeat=n))
    return min(leave_out), max(leave_out), tail, 2**n


def subset(arms, tasks):
    return [[r for r in arm if r["task"] in tasks] for arm in arms]


def stats(arms, names):
    a, b = subset(arms, names)
    counts = [prior.wins(b) - prior.wins(a) for a, b in (subset(arms, [task]) for task in names)]
    lo, hi, tail, possible = sensitivity(counts)
    return (f"{prior.wins(a)}/{len(a)} → {prior.wins(b)}/{len(b)} | "
            f"{signed(D(100*sum(counts))/len(a))} | {signed(lo)} à {signed(hi)} | {tail}/{possible}")


def report(first, second):
    arms = validate(first, second)
    data, groups = compare.inputs()
    if tuple(groups[compare.prices.TB][:8]) != ALL:
        raise ValueError("Reference panel changed")
    a, b = arms
    pending = [row for row in a + b if D(row["reserve_usd"])]
    parts = [("Ensemble", ALL), ("Pilote", FIRST), ("Extension", SECOND)]
    wins = [prior.wins(y)-prior.wins(x) for x, y in (subset(arms, [name]) for name in ALL)]
    lines = ["# Bird 35 · huit tâches de terminal avec Qwen4‑35B‑A3B", "",
             f"**{prior.wins(a)}/24 pour la stable et {prior.wins(b)}/24 pour Bird 35** "
             f"({signed(D(100*sum(wins))/24)} points). "
             f"Sur huit tâches, Bird 35 progresse sur {sum(d>0 for d in wins)}, recule sur {sum(d<0 for d in wins)} "
             f"et conserve le même nombre de réussites sur {wins.count(0)}. "
             "Toutes les flèches vont de la stable vers Bird 35.", "",
             "![Réussites et appels par tâche, par vague et au total](expanded.svg)", "",
             "## Le résultat du pilote se retrouve-t-il dans la seconde vague ?", "",
             "| Tâches | Réussites | Écart en points | Retrait d’une tâche, en points | Permutations extrêmes |",
             "|---|---|---:|---|---:|"]
    for title, names in parts:
        lines.append(f"| {title} | {stats(arms, names)} |")
    lines += ["", "Chaque vague réunit quatre tâches distinctes, avec trois répétitions par version. "
              "Le total reprend les 24 essais du [pilote](report.md) et les 24 essais suivants, sans double comptage. "
              "Le retrait d’une tâche mesure la sensibilité de l’écart à la sélection. Cette plage ne constitue "
              "pas un intervalle de confiance.", "",
              "Pour chaque combinaison, on échange ou on conserve les versions sur une tâche entière. "
              "La dernière colonne compte les écarts absolus au moins aussi grands que celui observé parmi toutes "
              "les combinaisons. L’interprétation comme test bilatéral suppose des versions échangeables. "
              "L’ordre alterné de soumission ne garantit pas cette hypothèse. Il reste seulement huit tâches.", "",
              "## Montants provisoires et durée" if pending else "## Coût et durée observés", "",
              ("| Panel | Version | USD hors réserves | Réserves USD | Engagement maximal USD | Appels | s/essai | Entrées | Sorties |"
               if pending else "| Panel | Version | USD soldés | USD/essai | USD/réussite | Appels | s/essai | Entrées | Sorties |"),
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for title, names in parts:
        for label, rows in zip(("Stable", "Bird 35"), subset(arms, names), strict=True):
            observed, reserve, exposure = prior.costs(rows)
            if pending:
                amounts = f"{fmt(observed,9)} | {fmt(reserve,9)} | {fmt(exposure,9)}"
            else:
                unit = fmt(observed/prior.wins(rows), 6) if prior.wins(rows) else "—"
                amounts = f"{fmt(observed,9)} | {fmt(observed/len(rows),6)} | {unit}"
            seconds = sum(D(r["seconds"]) for r in rows) / len(rows)
            lines.append(f"| {title} | {label} | {amounts} | "
                         f"{total(rows,'calls')} | {fmt(seconds,1)} | {compare.fmt_count(total(rows,'prompt_tokens'))} | "
                         f"{compare.fmt_count(total(rows,'output_tokens'))} |")
    observed, reserve, exposure = prior.costs(a+b)
    if pending:
        lines += ["", f"Sur les 48 essais, **{fmt(observed,9)} USD hors réserves** et **{fmt(reserve,9)} USD "
                  f"de réserves** représentent un engagement maximal de **{fmt(exposure,9)} USD**. "
                  "Une réserve correspond à un appel interrompu sans facture confirmée. Elle reste décomptée "
                  "du budget. Les volumes de jetons et les montants observés peuvent être incomplets.", ""]
        for row in pending:
            label = "Stable" if row["arm"] == "reference" else "Bird 35"
            lines.append(f"- {label} · `{row['task']}` · essai {row['attempt']} · "
                         f"{fmt(D(row['reserve_usd']),9)} USD en réserve à l’échéance")
    else:
        lines += ["", f"Les reçus d’inférence des deux versions totalisent **{fmt(observed,9)} USD** "
                  "sur les 48 essais. Chaque montant comprend les essais échoués de la sélection."]
    lines += ["", "## Positions indicatives sur les mêmes tâches", "",
              "Chaque version est insérée séparément parmi les 25 harnais publics. Le signe = indique une égalité "
              "exacte. Chaque sélection recalcule ses propres repères.", ""]
    if pending:
        lines += ["Les comparaisons financières et l’indice combiné restent suspendus pour les trois sélections "
                  "tant que les appels à l’échéance ne sont pas rapprochés de leurs factures.", ""]
    else:
        lines += ["Le coût par réussite exclut les harnais sans réussite. Les indices de vagues différentes "
                  "ne s’additionnent pas. L’indice 70/30 utilise le meilleur taux de réussite et le coût minimal "
                  "par essai parmi les 25 références et les deux versions. Il additionne 70 fois le taux divisé "
                  "par ce maximum et 30 fois le minimum divisé par le coût du harnais. Les "
                  "[tarifs du classement](../next24/comparison.md) sont appliqués aux volumes de Bird après "
                  "reconstruction du cache sur les reçus Pearl soldés.", ""]
    for title, names in parts:
        positions = prior.positions(data, names, *subset(arms, names))
        if pending:
            # Do not publish even one-sided cost ranks, or leak a composite
            # ranking through an otherwise fully settled pilot.
            allowed = ("| Réussites sur ", "| Tâches à 3/3 |", "| Appels/essai |", "| Secondes/essai |")
            positions = positions[:2] + [line for line in positions[2:] if line.startswith(allowed)]
        positions[0] = "| Mesure | Stable | Position | Bird 35 | Position | Meilleur résultat public |"
        lines += [f"### {title} · {len(names)} tâches", "", *positions, ""]
    lines += ["## Les trois essais de chaque tâche", "",
              "✓ réussite · × échec. Les symboles suivent l’ordre des essais. Un arrêt à l’échéance "
              "conserve le verdict vérifié sur les fichiers figés.", "",
              ("| Vague | Tâche | Stable | Bird 35 | Appels | USD hors réserves |" if pending else
               "| Vague | Tâche | Stable | Bird 35 | Appels | USD locaux |"), "|---|---|---|---|---|---|"]
    left, right = map(prior.bucket, arms)
    for t in ALL:
        x, y = subset(arms, [t])
        lines.append(f"| {1 if t in FIRST else 2} | `{t}` | {prior.symbols(left,t)} | {prior.symbols(right,t)} | "
                     f"{total(x,'calls')} → {total(y,'calls')} | "
                     f"{fmt(prior.costs(x)[0],6)} → {fmt(prior.costs(y)[0],6)} |")
    lines += ["", "## Protocole et limites", "",
              "Le [calendrier](../next24/schedule.csv) fixe les huit premières tâches Terminal-Bench 2.1. "
              "Les deux vagues utilisent la même route Pearl, un effort élevé et les mêmes deux révisions. "
              "L’ordre des soumissions alterne entre les deux versions. Les essais sont parallèles, sans garantie "
              "de graine commune. Un incident, une interruption pour budget ou un trio incomplet bloque "
              "le calcul. Une réserve à l’échéance suspend uniquement les comparaisons financières.", "",
              "Le pilote était connu avant l’extension. Ces tâches de développement déjà exposées couvrent "
              "8 des 195 tâches du classement. Aucun rang officiel de Bird. L’environnement local, le cache et le "
              "chronométrage diffèrent de Harbor. On ne peut pas attribuer l’écart à un mécanisme précis ni déduire "
              "une supériorité générale de ce panel. Les documents et DeepSWE restent hors de ce calcul.", "",
              f"Stable `{pilot.REVISIONS['reference']}` · Bird 35 `{pilot.REVISIONS['candidate']}`.", "",
              "[Pilote](trials.csv) · [Extension](stage2.csv) · [Références publiques](../next24/pricing/task_metrics.csv) "
              "· [Recalcul](expanded.py)", ""]
    return "\n".join(lines)


def chart(first, second):
    arms = validate(first, second)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="628" viewBox="0 0 900 628" '
           'role="img" aria-labelledby="title description">',
           '<title id="title">Bird 35 · huit tâches de terminal</title>',
           '<desc id="description">Réussites sur trois essais par tâche, totaux par vague et appels au modèle. '
           'Les flèches vont de la stable vers Bird 35.</desc>',
           '<rect width="900" height="628" fill="#f3f6fb" rx="14"/>',
           '<g fill="#13243a" font-family="system-ui,sans-serif" font-size="16">',
           '<text x="24" y="35" font-size="22" font-weight="700">Bird 35 · huit tâches de Terminal-Bench 2.1</text>',
           '<text x="24" y="61">Qwen4-35B-A3B · effort élevé · trois essais par tâche et par version</text>',
           '<g font-weight="700"><text x="24" y="98">Réussites</text>',
           '<text x="306" y="98" fill="#2259a3">Stable</text>',
           '<text x="506" y="98" fill="#006557">Bird 35</text>',
           '<text x="872" y="98" text-anchor="end">Appels au modèle</text></g>']
    groups = [("Ensemble", ALL)]
    for label, tasks in (("Pilote", FIRST), ("Extension", SECOND)):
        groups.append((label, tasks))
        groups.extend((t, (t,)) for t in tasks)
    for i, (name, names) in enumerate(groups):
        y = 131 + 44*i
        left, right = subset(arms, names)
        if len(names) > 1:
            svg.append(f'<rect x="14" y="{y-20}" width="872" height="40" rx="6" fill="#e1eaf5"/>')
        weight = 700 if len(names) > 1 else 400
        svg.append(f'<text x="24" y="{y+6}" font-weight="{weight}">{name}</text>')
        for x, color, rows in ((306, "#2259a3", left), (506, "#006557", right)):
            wins, n = prior.wins(rows), len(rows)
            svg += [f'<rect x="{x}" y="{y-7}" width="102" height="14" rx="3" fill="#cbd8e6"/>',
                    f'<rect x="{x}" y="{y-7}" width="{102*wins/n:.2f}" height="14" rx="3" fill="{color}"/>',
                    f'<text x="{x+110}" y="{y+6}" fill="{color}" font-weight="700">{wins}/{n}</text>']
        svg.append(f'<text x="872" y="{y+6}" text-anchor="end">'
                   f'{total(left,"calls")} → {total(right,"calls")}</text>')
    svg += ['<text x="24" y="610" font-size="14">Stable → Bird 35 · Essais locaux · Hors classement officiel</text>',
            '</g></svg>', '']
    result = "\n".join(svg)
    ElementTree.fromstring(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify existing Markdown and SVG without writing")
    args = parser.parse_args()
    first, second = read(HERE / "trials.csv"), read(HERE / "stage2.csv")
    outputs = {"expanded.md": report(first, second), "expanded.svg": chart(first, second)}
    for name, body in outputs.items():
        path = HERE / name
        if args.check:
            if not path.exists() or path.read_bytes() != body.encode("utf-8"):
                raise SystemExit(f"Missing or stale file: {name}")
        else:
            path.write_bytes(body.encode("utf-8"))


if __name__ == "__main__":
    main()

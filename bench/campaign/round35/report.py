"""Reproduce the two-arm, four-task pilot offline with python -B -m round35.report."""
import argparse
import csv
import re
from decimal import Decimal as D
from itertools import product
from pathlib import Path

from next24 import compare
from next24.compare import fmt, fmt_count
from round34 import report as prior

HERE = Path(__file__).parent
REVISIONS = {"reference": "93098a191da36d73cfc5d9cc19bdec9343b095bc",
             "candidate": "2cec4ec8c5e7a18bc5f0b59ac3cb8ce8008d6762"}
LIMITS = {"cancel-async-tasks": 900, "constraints-scheduling": 1200,
          "sparql-university": 900, "sqlite-db-truncate": 900}
FIELDS = set(("slot task attempt panel verdict stop archived_verdict calls prompt_tokens output_tokens "
              "usd_with_reserves reserve_usd seconds seconds_limit reduced_calls delivered public_passed "
              "public_total contract_passed contract_total proposed_commands proposed_writes snapshot_sha256 "
              "arm proposed_reads proposed_bounded_reads candidate").split())


def plan():
    rows = compare.allocation()
    first = [t for slot, bench, t, n in rows if slot in (1, 3, 5, 7) and bench == compare.prices.TB and n == 1]
    if first != list(LIMITS):
        raise ValueError("Unexpected Terminal-Bench prefix")
    return [slot for slot, bench, task, _ in rows if task in first and bench == compare.prices.TB]


def check_row(r):
    if (set(r) != FIELDS or any(not isinstance(value, str) for value in r.values())
            or r["arm"] not in REVISIONS or r["candidate"] != REVISIONS[r["arm"]]):
        raise ValueError("Check CSV columns and frozen arm revisions")
    if (r["task"] not in LIMITS or r["panel"] != prior.TB or r["verdict"] not in prior.SCORED
            or r["archived_verdict"] != ("fail" if r["stop"] == "local_deadline" else r["verdict"])
            or r["stop"] in ("", "unknown", "budget", "infra", "interrupted", "not_run")
            or r["delivered"] not in ("True", "False")
            or any(r[k] for k in ("public_total", "public_passed", "contract_total", "contract_passed"))
            or not re.fullmatch(r"[a-f0-9]{64}", r["snapshot_sha256"])):
        raise ValueError("Need a verified terminal trial for every paired slot")
    for k in ("slot", "attempt", "calls", "prompt_tokens", "output_tokens", "proposed_reads",
              "proposed_bounded_reads", "proposed_commands", "proposed_writes"):
        if not re.fullmatch(r"0|[1-9][0-9]{0,15}", r[k]):
            raise ValueError("Invalid count")
    if (int(r["proposed_bounded_reads"]) > int(r["proposed_reads"]) or r["reduced_calls"] != "0"
            or r["seconds_limit"] != str(LIMITS[r["task"]])
            or not re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,3})?", r["seconds"])
            or not 0 < D(r["seconds"]) <= LIMITS[r["task"]]
            or r["stop"] == "local_deadline" and D(r["seconds"]) != LIMITS[r["task"]]):
        raise ValueError("Trial clock, read count or output cap mismatch")
    if (not all(re.fullmatch(r"[0-9]+(?:\.[0-9]{1,9})?", r[k]) for k in ("usd_with_reserves", "reserve_usd"))
            or D(r["reserve_usd"]) or D(r["usd_with_reserves"]) <= 0):
        raise ValueError("Unsettled charge")


def validate(rows):
    slots = plan()
    if len(rows) != 24 or len(slots) != 12:
        raise ValueError("Require both arms on all 12 slots")
    for row in rows:
        check_row(row)
    result = []
    for arm in REVISIONS:
        subset = sorted([r for r in rows if r["arm"] == arm], key=lambda r: int(r["slot"]))
        if [int(r["slot"]) for r in subset] != slots:
            raise ValueError("Unexpected, missing or duplicate paired slot")
        prior.validate(subset)
        compare.sensitivity(subset)  # Exact per-receipt accounting, including cached inputs.
        result.append(subset)
    return result


def uncertainty(effects):
    """Leave-one-task-out sensitivity and conditional two-sided paired sign flips."""
    if len(effects) != 4 or any(type(d) is not int or abs(d) > 3 for d in effects):
        raise ValueError("Expected four paired differences in success counts")
    net = sum(effects)
    omitted = [D(100 * (net-d)) / 9 for d in effects]
    extreme = sum(abs(sum(s*d for s, d in zip(signs, effects, strict=True))) >= abs(net)
                  for signs in product((-1, 1), repeat=4))
    return min(omitted), max(omitted), extreme


def signed(x):
    return ("+" if x > 0 else "") + fmt(x, 1)


def total(rows, key):
    return sum(int(r[key]) for r in rows)


def paired_details(arms):
    pairs = list(zip(*arms, strict=True))
    lines = ["## Les douze paires", "",
             "Dans chaque cellule, la version stable précède la candidate. ✓ réussite, × échec. "
             "Les USD sont les montants locaux soldés.", "",
             "| Tâche | Essai | Verdict | Appels | Secondes | USD | Lectures bornées/lectures proposées |",
             "|---|---:|---|---|---|---|---|"]
    for a, b in pairs:
        def cells(r):
            return (prior.SYMBOLS[r["verdict"]], r["calls"], fmt(D(r["seconds"]), 1),
                    fmt(D(r["usd_with_reserves"]), 6), r["proposed_bounded_reads"] + "/" + r["proposed_reads"])
        values = [f"{x} → {y}" for x, y in zip(cells(a), cells(b), strict=True)]
        lines.append(f"| `{a['task']}` | {a['attempt']} | " + " | ".join(values) + " |")
    return lines


def report(rows):
    arms = validate(rows)
    stable, candidate = arms
    controls, groups = compare.inputs()
    names = list(LIMITS)
    if names != groups[compare.prices.TB][:4]:
        raise ValueError("Unexpected reference tasks")
    by_task = [prior.bucket(arm) for arm in arms]
    effects, details = [], []
    for task in names:
        a, b = [prior.trio(pool, task) for pool in by_task]
        delta = prior.wins(b) - prior.wins(a)
        effects.append(delta)
        change = f"{delta:+d}" if delta else "0"
        details.append(f"| `{task}` | {prior.wins(a)}/3 | {prior.wins(b)}/3 | {change} | "
                       f"{total(a,'calls')} → {total(b,'calls')} | "
                       f"{fmt(prior.costs(a)[0],6)} → {fmt(prior.costs(b)[0],6)} |")
    lo, hi, extreme = uncertainty(effects)
    positions = prior.positions(controls, names, stable, candidate)
    positions[0] = "| Mesure | Stable | Position | Candidate | Position | Meilleur résultat public |"
    lines = ["# Bird 35 · pilote apparié sur Qwen4‑35B‑A3B", "",
             f"**{prior.wins(stable)}/12 pour la stable et {prior.wins(candidate)}/12 pour la candidate "
             f"({signed(D(100*sum(effects))/12)} points).** "
             "Quatre tâches de Terminal-Bench 2.1, trois essais par tâche et par version. "
             "Aucun classement officiel de Bird.", "",
             f"Tâches en progrès {sum(v > 0 for v in effects)} · en recul {sum(v < 0 for v in effects)} · "
             f"à égalité {effects.count(0)}. "
             "Les flèches indiquent le passage de la stable à la candidate.", "",
             "![Comparaison des deux versions](paired.svg)", "",
             "## Changements testés", "",
             "La série 35 repart de la stable. Bird vérifie les lots d’appels d’outils avant de les exécuter, "
             "retient les diagnostics lors du compactage et peut demander une plage de lignes précise. "
             "Ces mécanismes sont testés ensemble. La route mesurée reçoit des réponses JSON sans flux SSE. Les données ne permettent pas d’attribuer un gain à l’un d’eux. "
             "Les [exports Office](office/README.md), les [interruptions simulées](concurrency/README.md) "
             "et les [essais Git](followup.md) restent hors du score.", "",
             "## Effet par tâche", "",
             "| Tâche | Stable | Candidate | Écart en réussites | Appels | USD locaux |",
             "|---|---:|---:|---:|---|---|", *details, "",
             f"En retirant une tâche à la fois, l’écart de résolution varie de {signed(lo)} à {signed(hi)} points. "
             "Cette plage mesure la sensibilité à la sélection des tâches. Elle ne constitue pas un intervalle de confiance.", "",
             f"**Seulement quatre tâches distinctes.** Sur les 16 inversions possibles des étiquettes par tâche, "
             f"{extreme} donnent un écart absolu au moins aussi grand que celui observé. "
             "Même sous hypothèse d’échangeabilité des versions, la plus petite proportion bilatérale possible "
             "est 2/16, soit 12,5 %. Le plan alterné ne garantit pas cette hypothèse. Les douze paires ne sont "
             "pas douze tâches indépendantes.", "",
             "## Repères indicatifs sur ces quatre tâches", "", *positions, "",
             "Chaque position compare une seule version de Bird aux 25 harnais publics sur ces mêmes tâches. "
             "Le signe = indique une égalité exacte. Le coût par réussite exclut les harnais sans réussite. "
             "L’indice commun additionne 70 fois le taux de réussite divisé par le meilleur taux et 30 fois le coût "
             "minimal par essai divisé par celui du harnais, sur les 25 contrôles et les deux versions de Bird.", "",
             "Les prix simulés appliquent la [grille du classement](../next24/comparison.md) aux volumes de Bird. "
             "Le cache est reconstitué à partir de chaque reçu Pearl soldé. Les différences de fournisseur, de machine, "
             "de chronométrage et de règles d’arrêt avec Harbor empêchent d’en déduire un rang ou un gain de vitesse.", "",
             "## Consommation observée", "",
             "| Version | USD soldés | USD/essai | USD/réussite | Entrées | En cache | Sorties | Appels | "
             "Lectures bornées/lectures | Commandes | Écritures |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, arm in zip(("Stable", "Candidate"), arms, strict=True):
        paid = prior.costs(arm)[0]
        per_pass = fmt(paid/prior.wins(arm), 6) if prior.wins(arm) else "—"
        lines.append(f"| {label} | {fmt(paid,9)} | {fmt(paid/12,6)} | {per_pass} | "
                     f"{fmt_count(total(arm,'prompt_tokens'))} | {fmt_count(compare.sensitivity(arm)[0])} | "
                     f"{fmt_count(total(arm,'output_tokens'))} | {total(arm,'calls')} | "
                     f"{total(arm,'proposed_bounded_reads')}/{total(arm,'proposed_reads')} | "
                     f"{total(arm,'proposed_commands')} | {total(arm,'proposed_writes')} |")
    lines += ["", f"Les 24 essais totalisent **{fmt(prior.costs(rows)[0],9)} USD** de reçus d’inférence. "
              "Les lectures, commandes et écritures comptent des propositions du modèle. Une lecture bornée indique "
              "un argument entier `to_line` dans `project_read`. Le nombre d’actions effectivement exécutées peut différer.",
              "", *paired_details(arms), "", "## Protocole et limites", "",
              "Les deux versions ont été programmées en alternant l’ordre de soumission d’une paire à l’autre, "
              "avec exécution parallèle. L’ordre de fin et les conditions de cache peuvent donc varier. "
              "Le plan reprend les quatre premières tâches Terminal du calendrier. Chaque paire partage tâche, "
              "numéro d’essai, effort élevé, route Pearl et délai. Aucune graine commune n’est supposée. "
              "Les verdicts vérifiés à l’échéance sont conservés. Une interruption, un incident technique, "
              "une réserve non soldée ou une paire incomplète empêche le calcul.", "",
              f"Stable `{REVISIONS['reference']}` · candidate `{REVISIONS['candidate']}`.", "",
              "Ces tâches de développement déjà utilisées ne représentent ni les 195 tâches du classement "
              "ni les capacités de Bird sur DeepSWE ou les documents.", "",
              "[Paires](trials.csv) · [Plan](../next24/schedule.csv) · "
              "[Références 0.1.19](../next24/pricing/task_metrics.csv) · [Calcul](report.py)", ""]
    return "\n".join(lines)


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if len(reader.fieldnames or []) != len(FIELDS) or set(reader.fieldnames) != FIELDS:
            raise ValueError("Unexpected CSV header")
        return list(reader)


def chart(rows):
    from round34.charts import panel
    a, b = map(prior.bucket, validate(rows))
    return panel(list(LIMITS), a, b, ["Bird stable", "Bird 35"], "Version stable et candidat 35 · comparaison locale")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=HERE / "trials.csv")
    parser.add_argument("--output", type=Path, default=HERE / "report.md")
    args = parser.parse_args()
    args.output.write_text(report(read(args.input)), encoding="utf-8")


if __name__ == "__main__":
    main()

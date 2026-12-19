"""Public counts only. No prompts, commands, patches, filenames or model output."""
import csv
import re
from decimal import Decimal as D

from random20 import draw, results

FIELDS = "slot stop passed total preserved regressions_total patch_bytes".split()


def read(series, trials):
    with (results.HERE/f"checks{series}.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected checks schema")
    return validate(trials, rows)


def validate(trials, rows):
    slots = {r["slot"]: r for r in trials if r["status"] in ("pass", "fail")}
    if len(slots) != len(rows) or set(slots) != {r["slot"] for r in rows}:
        raise ValueError("Expected one verification per graded attempt")
    for row in rows:
        t = slots[row["slot"]]
        deep = t["benchmark"] == "deep-swe"
        if row["stop"] not in {"answer", "empty_output", "local_deadline", "stopped", "no_progress", "stuck", "timeout"}:
            raise ValueError("Unknown stopping condition")
        for i, key in enumerate(FIELDS[2:]):
            if not deep and i >= 2:
                if row[key] != "":
                    raise ValueError("Unexpected repository receipt")
            elif not re.fullmatch("0|[1-9][0-9]{0,10}", row[key]):
                raise ValueError("Invalid count")
        ok, total, kept, prev, size = (int(row[k] or "0") for k in FIELDS[2:])
        passed = t["status"] == "pass"
        if (total <= 0 or ok > total or kept > prev or passed != (ok == total and kept == prev)
                or passed and deep and not size):
            raise ValueError("Verdict does not match verification")
    return {r["slot"]: r for r in rows}


def details(series):
    trials = results.read(results.HERE/f"trials{series}.csv")
    checks = read(series, trials)
    by_slot = {int(r["slot"]): r for r in trials}
    labels = {"pass": "✓", "fail": "×", "infra": "incident"}
    actions = {"answer": "réponse", "empty_output": "sortie vide", "local_deadline": "échéance",
               "stopped": "arrêt", "no_progress": "sans progrès", "stuck": "blocage", "timeout": "délai"}
    out = [f"## Bird {series} · les 20 tâches", "",
           "Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. "
           "Les nouvelles exigences et les tests existants sont séparés pour les dépôts. "
           "Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.", "",
           f"[Vérifications](checks{series}.csv) · [Mesures](trials{series}.csv)", ""]
    for bench, label in zip(draw.SIZES, ("Terminal-Bench 2.1", "DeepSWE 1.1"), strict=True):
        out.extend([f"### {label}", "", "| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |",
                    "|---|---|---|---|---:|---:|"])
        for i, (b, task) in enumerate(draw.draw(draw.inventory()), 1):
            if b != bench:
                continue
            row = [f"`{task}`"]
            graded = []
            for slot in (i, i+20, i+40):
                trial = by_slot.get(slot)
                if not trial or trial["status"] == "infra":
                    row.append("incident" if trial else "—")
                    continue
                graded.append(trial)
                c = checks[str(slot)]
                cell = f"{labels[trial['status']]} {c['passed']}/{c['total']}"
                if c["patch_bytes"]:
                    cell += f" · {c['preserved']}/{c['regressions_total']} existants"
                    if c["patch_bytes"] == "0":
                        cell += " · correctif vide"
                if c["stop"] != "answer":
                    cell += " · " + actions[c["stop"]]
                row.append(cell)
            row += ([str(sum(int(r["calls"]) for r in graded)),
                     f"{sum(D(r['usd']) for r in graded):.5f}".replace(".", ",")] if graded else ["—", "—"])
            out.append("| " + " | ".join(row) + " |")
        out.append("")
    return out + ["Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. "
                  "Les contrôles partiels ne rapportent aucun point de résolution.", ""]

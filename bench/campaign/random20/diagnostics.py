"""Public counts only. No prompts, commands, patches, filenames or model output."""
import csv
import re
from decimal import Decimal as D

from random20 import draw, results

FIELDS = "slot stop passed total preserved regressions_total patch_bytes".split()
INCIDENT_FIELDS = results.FIELDS + "source replaced stop reserved_usd".split()


def validate_incidents(trials, rows):
    """Only superseded infra receipts are extra spend beyond the trial rows."""
    slots = {r["slot"]: r for r in trials}
    seen, replaced, pending = set(), set(), set()
    for r in rows:
        key, source = r["slot"], r["source"]
        active = slots.get(key)
        if (not active or (key, source) in seen or source not in ("original", "replacement")
                or r["replaced"] not in ("0", "1")
                or any(r[k] != active[k] for k in ("benchmark", "task", "attempt", "revision"))
                or not re.fullmatch("[a-z_]{1,30}", r["stop"])
                or not re.fullmatch("[0-9]{1,10}", r["calls"])
                or not all(re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,9})?", r[k])
                           for k in ("usd", "reserved_usd", "seconds"))):
            raise ValueError("Invalid incident receipt")
        seen.add((key, source))
        if r["replaced"] == "1":
            if source != "original" or r["status"] != "infra":
                raise ValueError("Cannot replace a verdict")
            replaced.add(key)
        elif any(r[k] != active[k] for k in results.FIELDS):
            raise ValueError("Wrong active receipt")
        elif r["status"] == "infra":
            pending.add(key)
        elif D(r["reserved_usd"]) <= 0 or r["stop"] != "local_deadline":
            raise ValueError("Graded receipt without a pending deadline")
    if (pending != {k for k, r in slots.items() if r["status"] == "infra"}
            or any(k not in replaced for k, source in seen if source == "replacement")):
        raise ValueError("Missing original incident")
    return rows


def incidents(series, trials):
    path = results.HERE / f"incidents{series}.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != INCIDENT_FIELDS:
            raise ValueError("Unexpected incident fields")
        return validate_incidents(trials, list(reader))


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
    events = incidents(series, trials)
    pending = {r["slot"] for r in events if r["replaced"] == "0" and D(r["reserved_usd"])}
    by_slot = {int(r["slot"]): r for r in trials}
    labels = {"pass": "✓", "fail": "×", "infra": "incident"}
    actions = {"answer": "réponse", "empty_output": "sortie vide", "local_deadline": "échéance",
               "stopped": "arrêt", "no_progress": "sans progrès", "stuck": "blocage", "timeout": "délai"}
    out = [f"## Bird {series} · les 20 tâches", "",
           "Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. "
           "Les nouvelles exigences et les tests existants sont séparés pour les dépôts. "
           "Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.", "",
           f"[Vérifications](checks{series}.csv) · [Mesures](trials{series}.csv)", ""]
    if events:
        excluded = [r for r in events if r["status"] == "infra"]
        replaced = sum(int(r["replaced"]) for r in excluded)
        reserved = sum(D(r["reserved_usd"]) for r in events)
        observed = sum(D(r["usd"]) for r in excluded)
        calls = sum(int(r["calls"]) for r in excluded)
        out += [f"[Incidents et réserves](incidents{series}.csv) · {len(excluded)} essais hors score, "
                f"dont {replaced} remplacés. Ces essais comptent {calls} appels avec reçu et "
                f"{observed:.9f} USD observés, exclus du tableau. "
                "Seuls les incidents techniques peuvent être remplacés.", ""]
        if reserved:
            out += [f"Réserve supplémentaire sur l’ensemble des essais · {reserved:.9f} USD. "
                    "Le montant final est inconnu. Les lignes notées avec une réserve affichent — en USD. "
                    "Aucun classement par coût ou score combiné.", ""]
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
            amount = "—"
            if graded and not any(r["slot"] in pending for r in graded):
                amount = f"{sum(D(r['usd']) for r in graded):.5f}".replace(".", ",")
            row += [str(sum(int(r["calls"]) for r in graded)) if graded else "—", amount]
            out.append("| " + " | ".join(row) + " |")
        out.append("")
    return out + ["Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. "
                  "Les contrôles partiels ne rapportent aucun point de résolution.", ""]

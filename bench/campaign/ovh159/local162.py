"""Offline Git and Python triples. No agent, provider, or grader calls.

From bench/campaign, PYTHONPATH=. python -BP -m ovh159.local162 --collect ../../../ovai153
writes local162.json and local162.md. Without --collect, read only the aggregate
and print the same report. No task names or per-task logs leave the collector.
"""

import argparse
import json
import math
from decimal import Decimal
from pathlib import Path

from . import ovh161 as previous

SOURCE = Path(__file__).with_suffix(".json")
REVISION = "e4f93d6e048391adc6149f0927c5285f693bcf51"
PLAN = "82b624e5ecb3f918697e446e468b2b1a732600595691c2bc2bb6e45512b0d056"
FIXTURES = {
    "git": previous.GIT_PIN,
    "python": "732407921790a110067eff1c3a70355e347a704d3f4fc1fb1773a10ccd37e2ae",
}
ARMS = {"162": "Bird H162", "161": "Bird H161", "mini": "mini-swe-agent v2.4.6"}
PANELS = {"git": "Git", "python": "Python"}
CONTROLS = {
    "review": "Rappels de livraison Git",
    "repeated": "Rappels après répétition",
    "cuts": "Réponses coupées",
    "rejected": "Propositions refusées hors coupure",
    "oversized": "Dont groupes trop volumineux",
    "removed_extensions": "Champs facultatifs retirés",
    "reduced_groups": "Tours raccourcis",
    "dropped_groups": "Tours retirés",
}
MEASURES = ("passed", "calls", "inputs", "outputs", "nano_est", "runs", "nonzero")
BINDING = {"revision": REVISION, "model": previous.MODEL, "plan_sha256": PLAN}
check = previous.check
number = previous.number


def plan(root):
    data = (root / "terminal162/plan.json").read_bytes()
    check(previous.digest(data) == PLAN)
    current = json.loads(data)
    prior = previous.plans(root)
    expected = {(s, n) for s, a, n in prior if a == "bird-on"}
    check(len(current) == len(expected) == sum(previous.SIZE.values()))
    check({tuple(item) for item in current} == expected)
    return current


def controls(end, suite, cuts):
    counters = end["counters"]
    top = suite == "git"
    check(("controls" in end) == top and ("controls" in counters) != top)
    values = end["controls"] if top else counters["controls"]
    mandatory = {
        "calls",
        "stop",
        "runs",
        "nonzero",
        "removed_extensions",
        "reduced_groups",
        "dropped_groups",
    }
    check(
        type(values) is dict
        and mandatory <= values.keys() <= mandatory | set(CONTROLS) | {"timeouts"}
    )
    calls = number(values["calls"])
    check(
        end["calls"] == calls
        and all(number(values[k]) == counters[k] for k in ("runs", "nonzero"))
    )
    stop = values["stop"]
    check(stop in ("answer", "stuck", "timeout", "budget", "unverified"))
    check(end["stop"] == ("other" if stop == "unverified" else stop))
    # Counter omits events that never occurred. A final transport timeout can
    # precede the decoding of the last response.
    counts = {k: number(values.get(k, 0)) for k in CONTROLS}
    check(all(v <= calls for v in counts.values()))
    check(number(values.get("timeouts", 0)) <= counters["nonzero"])
    check(
        counts["oversized"] <= counts["rejected"]
        and counts["cuts"] + counts["rejected"] <= calls
    )
    check(
        counts["review"] <= int(top) and (stop != "unverified" or counts["review"] == 1)
    )
    check(0 <= cuts - counts["cuts"] <= int(stop == "timeout"))
    return counts


def project(records, suite, arm, name):
    wire = "mini-on" if arm == "mini" else "bird-on"
    fixture, row = previous.project(records, suite, wire, name)
    if records:
        check(records[0].get("revision") == (REVISION if arm == "162" else None))
    if not isinstance(row, dict):
        return fixture, row
    end = records[-1]
    counters = end["counters"]
    check(number(end["active"]) == int(arm != "mini"))
    runs, errors = number(counters["runs"]), number(counters["nonzero"])
    check(errors <= runs)
    nano = 310 * row["inputs"] + 1250 * row["outputs"]
    check(
        type(end["usd_max"]) in (int, float)
        and math.isfinite(end["usd_max"])
        and abs(end["usd_max"] * 10**9 - nano) <= 5.0001
    )
    result = {k: row[k] for k in ("passed", "calls", "inputs", "outputs")}
    result.update(nano_est=nano, runs=runs, nonzero=errors)
    if arm == "162":
        result["controls"] = controls(end, suite, row["length_calls"])
    else:
        check("controls" not in end and "controls" not in counters)
    return fixture, result


def summarize(rows):
    # Each entry is one planned exercise. No independent one-arm numerator
    # and no partial token bills enter the matched estimates.
    complete = [g for g in rows if all(isinstance(g[a], dict) for a in ARMS)]
    coverage = {
        a: {
            "graded": sum(isinstance(g[a], dict) for g in rows),
            "infra": sum(g[a] == "infra" for g in rows),
        }
        for a in ARMS
    }
    results = {a: {k: sum(g[a][k] for g in complete) for k in MEASURES} for a in ARMS}
    events = {}
    for k in CONTROLS:
        counts = [g["162"]["controls"][k] for g in complete]
        events[k] = {"events": sum(counts), "trials": sum(v > 0 for v in counts)}
    return {
        "matched": len(complete),
        "coverage": coverage,
        "results": results,
        "controls": events,
    }


def collect(root):
    rows = {s: [] for s in PANELS}
    fixtures = {s: {} for s in PANELS}
    for suite, name in plan(root):
        group = {}
        for arm in ARMS:
            folder = "terminal162" if arm == "162" else "terminal161"
            prefix = "mini-on" if arm == "mini" else "bird-on"
            source = root / folder / f"{prefix}-{name}.jsonl"
            fixture, group[arm] = project(previous.read_log(source), suite, arm, name)
            if fixture is not None:
                check(fixtures[suite].setdefault(name, fixture) == fixture)
        rows[suite].append(group)
    for suite, items in fixtures.items():
        check(
            previous.digest(json.dumps(sorted(items.items())).encode())
            == FIXTURES[suite]
        )
    return validate({**BINDING, "panels": {s: summarize(rows[s]) for s in PANELS}})


def validate(data):
    check(type(data) is dict and data.keys() == BINDING.keys() | {"panels"})
    check(
        all(data[k] == v for k, v in BINDING.items())
        and data["panels"].keys() == PANELS.keys()
    )
    for suite, g in data["panels"].items():
        check(g.keys() == {"matched", "coverage", "results", "controls"})
        check(g["coverage"].keys() == g["results"].keys() == ARMS.keys())
        check(g["controls"].keys() == CONTROLS.keys())
        n = number(g["matched"])
        total = previous.SIZE[suite]
        for a in ARMS:
            coverage = g["coverage"][a]
            check(coverage.keys() == {"graded", "infra"})
            check(n <= number(coverage["graded"]) <= total - number(coverage["infra"]))
            r = g["results"][a]
            check(r.keys() == set(MEASURES))
            for v in r.values():
                number(v)
            check(r["passed"] <= n <= r["calls"] <= 40 * n)
            check(r["nonzero"] <= r["runs"])
            check(r["nano_est"] == 310 * r["inputs"] + 1250 * r["outputs"])
            check(n or not any(r.values()))
        check(
            n >= total - sum(total - item["graded"] for item in g["coverage"].values())
        )
        events = g["controls"]
        for k, r in events.items():
            check(r.keys() == {"events", "trials"})
            check(number(r["trials"]) <= min(n, number(r["events"])))
            check(bool(r["events"]) == bool(r["trials"]))
            check(r["events"] <= g["results"]["162"]["calls"])
            if k == "review":
                check(
                    r["events"] == r["trials"] and (suite == "git" or not r["events"])
                )
        check(
            all(
                events["oversized"][k] <= events["rejected"][k]
                for k in ("events", "trials")
            )
        )
        check(
            events["cuts"]["events"] + events["rejected"]["events"]
            <= g["results"]["162"]["calls"]
        )
    return data


def load():
    return validate(json.loads(SOURCE.read_bytes()))


def amount(nano, n):
    return f"{Decimal(nano) / (10**9 * n):.3f}".replace(".", ",") + " $"


def report(data):
    groups = validate(data)["panels"]
    lines = [
        "# Bird H162 · Git et Python sur OVHcloud",
        "",
        (
            f"**{previous.MODEL}** · Un essai par tâche et par variante. Le tableau retient seulement les tâches avec trois verdicts. "
            "Chaque coût moyen couvre toutes les tâches retenues, succès et échecs compris."
        ),
        "",
        "| Série | Tâches communes / prévues | Harnais | Réussites | Taux | Appels | USD estimés par tâche |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for s, label in PANELS.items():
        g = groups[s]
        n = g["matched"]
        for a, arm in ARMS.items():
            r = g["results"][a]
            if n:
                score = f"{r['passed']}/{n}"
                pct = f"{100 * r['passed'] / n:.1f}".replace(".", ",") + " %"
                cost = amount(r["nano_est"], n)
                calls = str(r["calls"])
            else:
                score = pct = cost = calls = "—"
            lines.append(
                f"| {label} | {n}/{previous.SIZE[s]} | {arm} | {score} | {pct} | {calls} | {cost} |"
            )
    lines += [
        "",
        (
            "Le tarif de calcul est de 0,31 USD par million de jetons d’entrée et 1,25 USD par million de jetons de sortie. "
            "Ces estimations d’inférence excluent l’hébergement et les essais hors comparaison. Elles ne constituent pas une facture."
        ),
        "",
        "## Couverture des essais",
        "",
        "| Série | Verdicts H162 | Verdicts H161 | Verdicts mini | Erreurs d’infrastructure | Autres essais sans verdict |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s, label in PANELS.items():
        c = groups[s]["coverage"]
        total = previous.SIZE[s]
        infra = sum(x["infra"] for x in c.values())
        other = 3 * total - infra - sum(x["graded"] for x in c.values())
        lines.append(
            "| "
            + " | ".join(
                [
                    label,
                    *[f"{c[a]['graded']}/{total}" for a in ARMS],
                    str(infra),
                    str(other),
                ]
            )
            + " |"
        )
    lines += [
        "",
        (
            "Le correcteur Git vérifie la livraison sur la branche prévue et teste le fichier du commit. "
            "Pour Python, il teste le module dans un dossier neuf, sans obligation de commit. "
            "Un tiret indique une absence de comparaison. Un essai sans verdict reste hors score."
        ),
        "",
        "## Interventions de H162 sur les tâches communes",
        "",
        (
            "Chaque case indique le nombre d’événements puis le nombre d’essais concernés. "
            "Un groupe trop volumineux est déjà inclus dans les refus. Une réponse coupée ne détermine pas le verdict."
        ),
        "",
        "| Compteur final | Git | Python |",
        "|---|---:|---:|",
    ]
    for key, label in CONTROLS.items():
        parts = [label]
        for suite in PANELS:
            group = groups[suite]
            item = group["controls"][key]
            shown = group["matched"] and (key != "review" or suite == "git")
            parts.append(f"{item['events']} · {item['trials']}" if shown else "—")
        lines.append("| " + " | ".join(parts) + " |")
    lines += [
        "",
        "## Conditions de comparaison",
        "",
        (
            "Les trois variantes reçoivent le même énoncé de départ, le même compteur et le même environnement isolé. "
            "Chaque commande démarre à la racine du projet via `/bin/sh`. Les fichiers persistent entre les commandes. "
            "Les limites communes sont de 40 appels, 850 secondes et 16 384 jetons de sortie par appel. "
            "Le compteur rejette une requête JSON de plus de 145 000 caractères."
        ),
        "",
        (
            f"[Bird H162](https://github.com/dubrouarthur/Bird-Harness/blob/{REVISION}/birds/harness/terminal_agent.py) "
            "ajoute ses propres consignes avec `solve()` et attend `echo BIRD_TASK_COMPLETE`. "
            "Sur Git, un contrôle de la branche, de la modification de HEAD et de l’état du dépôt peut déclencher une demande de revue. "
            "Ce contrôle ne remplace pas le correcteur. Il est absent en Python. "
            "Le [test DeepSWE H162](ds162.md) utilise séparément le gabarit externe et le schéma Bash de mini-swe-agent. "
            "Les résultats des deux protocoles restent séparés."
        ),
        "",
        (
            "Les trois variantes autorisent le renvoi du champ facultatif de raisonnement. "
            "H162 et H161 correspondent à `bird-on` dans deux campagnes distinctes. Le témoin est `mini-on`. "
            "Les essais [H161 et mini](ovh161.md) ont été effectués séparément. "
            "La sélection des tâches avec verdict peut dépendre des limites et de la durée. "
            "Petits échantillons, sans classement officiel ni conclusion causale."
        ),
        "",
        (
            "Le [collecteur](local162.py) vérifie les plans, les empreintes des fichiers initiaux, la révision H162 et les cumuls du compteur. "
            "Depuis `bench/campaign`, `PYTHONPATH=. python -BP -m ovh159.local162` reproduit le tableau à partir des [agrégats](local162.json)."
        ),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    args = parser.parse_args(argv)
    if args.collect is None:
        print(report(load()))
        return
    data = collect(args.collect)
    text = report(data)
    SOURCE.write_text(
        json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    SOURCE.with_suffix(".md").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

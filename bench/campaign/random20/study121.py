"""Paired action study. Run with PYTHONPATH=bench:bench/campaign. No model or network."""

import csv
from collections import defaultdict
from random import Random
from statistics import mean, median

from random20 import paired88 as p
from random20.events121 import AGENTS, FIELDS

PIN = "af5cef201455c2556c33cb948cd3e27a5debe992eeef5b5dbdd1e3e3d3ad5850"


def load():
    traces = p.pinned("events121.csv", PIN)
    keys = set()
    for r in traces:
        for k in ("attempt", "slot", "passed", "calls", *FIELDS):
            r[k] = int(r[k])
            p.require(r[k] >= 0, k)
        slot = r["slot"] + 20 * (r["attempt"] - 1)
        key = (r["harness"], slot)
        p.require(
            key not in keys and r["harness"] in AGENTS and 1 <= r["slot"] <= 20, "key"
        )
        p.require(p.PLAN[r["slot"]]["task"] == p.PLAN[slot]["task"], "task")
        p.require(r["passed"] == p.REFERENCE[key[0]][slot], "verdict")
        p.require(r["last_edit"] <= r["turns"] <= r["actions"], "order")
        keys.add(key)
    p.require(len(keys) == 720, "missing attempt")
    with (p.HERE / "action-profile.csv").open() as f:
        previous = {r["file_sha256"] for r in csv.DictReader(f)}
    p.require(
        len(previous) == 165 and previous <= {r["sha256"] for r in traces},
        "older digests",
    )
    return traces


def contrast(rows, metric):
    """One weight per (task, harness). Missing measurements are never coded as false."""
    cells = defaultdict(lambda: ([], []))
    for r in rows:
        value = metric(r)
        if value is not None:
            cells[r["slot"], r["harness"]][r["passed"]].append(value)
    return {
        k: (mean(won), mean(lost)) for k, (lost, won) in cells.items() if won and lost
    }


def interval(values, n=4000):
    """Cluster resampling. Preserve all harnesses and all repetitions of a task."""
    groups = defaultdict(list)
    for (slot, _), (w, l) in values.items():
        groups[slot].append(w - l)
    if len(groups) < 2:
        return None
    clusters = [(sum(v), len(v)) for v in groups.values()]
    rand = Random(121)
    trials = []
    for _ in range(n):
        sample = rand.choices(clusters, k=len(clusters))
        trials.append(sum(t[0] for t in sample) / sum(t[1] for t in sample))
    trials.sort()
    return trials[n // 40], trials[-n // 40 - 1]


def measures():
    yield "Appels du modèle", lambda r: r["calls"]
    yield (
        "Tours avec plusieurs outils (%)",
        lambda r: 100 * r["groups"] / r["turns"] if r["turns"] else None,
    )
    yield (
        "Position de la première écriture (%)",
        lambda r: 100 * r["first_edit"] / r["turns"] if r["edits"] else None,
    )
    yield (
        "Écritures consécutives max. sans sonde",
        lambda r: r["max_streak"] if r["edits"] else None,
    )
    yield (
        "Alternances écriture → sonde → écriture",
        lambda r: r["checkpoints"] if r["edits"] else None,
    )
    yield (
        "Test ou exemple après dernière écriture (%)",
        lambda r: 100 * r["final_retest"] if r["edits"] else None,
    )
    yield (
        "Suite après dernière écriture (%)",
        lambda r: 100 * (r["suite_last"] > r["last_edit"]) if r["edits"] else None,
    )
    yield (
        "Commande de test identique rejouée sur la version finale (%)",
        lambda r: 100 * r["final_replay"] if r["edits"] else None,
    )
    yield (
        "Diff ou état Git après dernière écriture (%)",
        lambda r: 100 * (r["review_last"] > r["last_edit"]) if r["edits"] else None,
    )
    yield (
        "Commit demandé après dernière écriture (%)",
        lambda r: 100 * (r["last_commit"] > r["last_edit"]) if r["edits"] else None,
    )
    yield (
        "Commandes identiques pour 100 commandes",
        lambda r: 100 * r["repeats"] / r["shells"] if r["shells"] else None,
    )
    yield (
        "Tours d’écriture pour 100 tours",
        lambda r: (
            100 * (r["checkpoints"] + r["lost_after"] + 1) / r["turns"]
            if r["edits"]
            else None
        ),
    )


def comparison(rows):
    for name, metric in measures():
        pairs = contrast(rows, metric)
        if not pairs:
            continue
        tasks = len({i for i, h in pairs})
        w, l = map(mean, zip(*pairs.values()))
        bounds = interval(pairs)
        ci = "[{:+.1f}, {:+.1f}]".format(*bounds) if bounds else "—"
        signs = " / ".join(
            str(sum((a > b) - (a < b) == s for a, b in pairs.values()))
            for s in (1, 0, -1)
        )
        yield f"| {name} | {len(pairs)} · {tasks} | {w:.1f} | {l:.1f} | {w - l:+.1f} | {ci} | {signs} |"


def enrich(traces):
    extra = p.pinned(
        "signals121.csv",
        "918320443e464cb2cd1b43913ad0efd7f4872a5b9e232dfafee61819123853ac",
    )
    table = {
        r["sha256"]: {k: int(v) for k, v in r.items() if k != "sha256"} for r in extra
    }
    p.require(len(table) == len(extra) == 396, "signals")
    for x in traces:
        if p.PLAN[x["slot"]]["benchmark"] == "deep-swe":
            signals = table.pop(x["sha256"])
            p.require(
                0
                <= signals["failures"] + signals["greens"] + signals["ambiguous"]
                == signals["with_result"]
                <= signals["suite_actions"],
                "observations",
            )
            x.update(signals)
    p.require(not table, "unmatched observations")


def signals(rows):
    for field, name, scale in (
        ("suite_actions", "Commandes de test détectées", 1),
        ("scopes", "Sélections de tests distinctes", 1),
        ("failures", "Sorties avec marqueur d’échec", 1),
        ("ambiguous", "Sorties sans marqueur concluant", 1),
        ("green_after_last", "Au moins un marqueur positif final (%)", 100),
        (
            "recovered_scope",
            "Échec puis marqueur positif sur même sélection après modification (%)",
            100,
        ),
        ("authored_case", "Écritures contenant un marqueur de test", 1),
        (
            "authored_early",
            "Marqueur de test dans les deux premiers tours d’écriture (%)",
            100,
        ),
    ):
        pairs = contrast(rows, lambda r, key=field, factor=scale: r[key] * factor)
        w, l = map(mean, zip(*pairs.values()))
        ci = "[{:+.2f}, {:+.2f}]".format(*interval(pairs))
        yield f"| {name} | {w:.2f} | {l:.2f} | {w - l:+.2f} | {ci} |"


def robustness(rows):
    pairs = contrast(rows, lambda r: 100 * r["authored_early"])
    for col, name in enumerate(("tâche", "harnais")):
        values = [
            mean(w - l for k, (w, l) in pairs.items() if k[col] != x)
            for x in {k[col] for k in pairs}
        ]
        yield f"{name} retiré{'e' if not col else ''} à tour de rôle, de {min(values):+.1f} à {max(values):+.1f} points"


def ratio(rows):
    return f"{sum(x['passed'] for x in rows)}/{len(rows)}" if rows else "—"


def after(x):
    return (
        x["last_edit"] > 0 and min(x["review_last"], x["last_commit"]) > x["last_edit"]
    )


def local(x):
    return x["green_after_last"] and not x["local_failed_last"]


def report(traces):
    enrich(traces)
    ds = [x for x in traces if p.PLAN[x["slot"]]["benchmark"] == "deep-swe"]
    tb = [x for x in traces if p.PLAN[x["slot"]]["benchmark"] == "terminal-bench-2.1"]
    both = [x for x in ds if after(x)]
    yield "# 720 trajectoires publiques · Comparaisons à tâche et harnais identiques"
    yield ""
    yield "[Lire les conclusions et les sources](study121.md) · [Données d’action](events121.csv) · [Signaux de test](signals121.csv)"
    yield ""
    yield (
        "Qwen4-35B-A3B-FP8, effort élevé. Panel de 20 tâches sur 195 (10,26 %). "
        "Douze harnais, trois essais par tâche. Les répétitions ne sont pas des tâches supplémentaires. "
        "Le tableau est descriptif. Bird a un seul essai par tâche et un fournisseur différent. "
        "Ses rangs locaux sur les premiers essais figurent dans [le tableau apparié](paired88.md)."
    )
    yield ""
    yield "| Harnais public | DeepSWE 11/108 | Terminal 9/87 | Appels médians DeepSWE | Appels médians Terminal |"
    yield "|---|---:|---:|---:|---:|"
    for h in AGENTS:
        deep, term = ([x for x in sample if x["harness"] == h] for sample in (ds, tb))
        yield f"| {h} | {ratio(deep)} | {ratio(term)} | {median(x['calls'] for x in deep)} | {median(x['calls'] for x in term)} |"
    yield f"| Ensemble | {ratio(ds)} | {ratio(tb)} | {median(x['calls'] for x in ds)} | {median(x['calls'] for x in tb)} |"
    yield ""
    yield "## DeepSWE · Lire les résultats des commandes"
    yield ""
    yield (
        "Nombre de réussites officielles du vérificateur parmi les essais correspondant à chaque colonne. "
        "Les populations se recouvrent. Un marqueur positif désigne un fragment de sortie reconnu sans marqueur négatif "
        "sur la dernière version détectée. Cela ne garantit ni l’exécution intégrale ni le succès de la suite."
    )
    yield ""
    yield "| Tâche | Tous | Revue et demande de commit après écriture | Marqueur local positif final sans négatif | Test apparent dans les deux premiers tours d’écriture |"
    yield "|---|---:|---:|---:|---:|"
    for slot in [*sorted({x["slot"] for x in ds}), None]:
        d = [x for x in ds if not slot or x["slot"] == slot]
        label = p.PLAN[slot]["task"] if slot else "Total"
        yield (
            "| "
            + label
            + " | "
            + " | ".join(
                ratio([x for x in d if f(x)])
                for f in (lambda x: True, after, local, lambda x: x["authored_early"])
            )
            + " |"
        )
    yield ""
    yield (
        f"Sur {sum(x['suite_actions'] for x in ds)} commandes à une seule sélection reconnue, {sum(x['with_result'] for x in ds)} ont "
        f"une sortie texte associée dont {sum(x['ambiguous'] for x in ds)} sans marqueur interprétable. Les absences restent inconnues."
    )
    yield ""
    yield "## Différences dans les groupes à verdicts mixtes"
    yield ""
    yield (
        "Un groupe réunit un harnais et une tâche. Chaque colonne compare les moyennes des réussites et échecs du même groupe, "
        "puis donne le même poids à chaque groupe où les deux existent. Écart en points pour les pourcentages. "
        "Les intervalles exploratoires à 95 % rééchantillonnent les tâches entières 4 000 fois, graine 121. "
        "Peu de tâches indépendantes, indicateurs corrélés et comparaisons multiples. Aucune conclusion causale."
    )
    for title, rows in [
        ("DeepSWE", ds),
        ("DeepSWE avec revue et demande de commit après écriture", both),
        ("Terminal-Bench", tb),
    ]:
        yield ""
        yield f"### {title} · {len(rows)} essais avant appariement"
        yield ""
        yield "Les trois nombres de la dernière colonne indiquent dans combien de groupes la mesure est plus grande, égale ou plus petite en cas de réussite. Les positions et séquences sans écriture identifiée sont exclues des mesures correspondantes."
        yield ""
        yield "| Mesure | Groupes · tâches | Réussite | Échec | Écart | Intervalle | + / = / − |"
        yield "|---|---:|---:|---:|---:|---:|---:|"
        yield from comparison(rows)
        if rows is tb:
            continue
        yield ""
        yield f"Signaux de sortie et de vérification sur {len(contrast(rows, lambda x: x['calls']))} groupes mixtes."
        yield ""
        yield "| Mesure | Réussite | Échec | Écart | Intervalle |"
        yield "|---|---:|---:|---:|---:|"
        yield from signals(rows)
        yield ""
        yield (
            "Sensibilité de l’écart sur le premier marqueur de test avec "
            + " et ".join(robustness(rows))
            + "."
        )
    yield ""
    yield "Sur Terminal-Bench, nombre de tâches se vérifient par d’autres moyens que les suites logicielles reconnues. Les zéros de détection ne permettent pas de conclure à l’absence de contrôle."


if __name__ == "__main__":
    print("\n".join(report(load())))

"""DeepSWE public counters for two Qwen4-high harnesses, all tasks.

From bench/campaign set PYTHONPATH=..:. and invoke python -BP -m ovh159.deepwide.
--refresh emits CSV, reading public data only. --archive accepts a pinned local copy.
The offline report consumes only fixed projections. No model or grader is run.
"""

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

from random20 import frozen_hub as hub
from random20.deep_swe_usage import table
from random20.paired88 import PLAN, require

HERE = Path(__file__).parent
SLOTS = (7, 9, 14, 15, 19)
NAMES = {"mini-swe-agent": "mini", "openhands-sdk": "OpenHands"}
META = ("harness", "task", "slot", "attempt", "passed", "calls", "usd", "output")
CSV = HERE / "deepwide.csv"


def trials(archive):
    raw = (
        hub.verify(archive.read_bytes(), hub.DIGEST, hub.SIZE)
        if archive
        else hub.read_public(hub.ARCHIVE, hub.DIGEST, hub.SIZE)
    )
    cells = hub.split_cells(raw)
    slots = {
        s["task"]: i
        for i, s in PLAN.items()
        if s["benchmark"] == "deep-swe" and s["attempt"] == "1"
    }
    require(len(slots) == 11 and set(SLOTS) <= set(slots.values()), "original draw")
    pairs, skipped = {}, Counter()
    for name in NAMES:
        path = f"results/{name}/Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv"
        for r in table(cells[path]):
            require(
                (r["model"], r["effort"], r["benchmark"], r["harness"], r["provider"])
                == (hub.MODEL, "high", "deep-swe", name, "hf-endpoint"),
                "mixed cell",
            )
            if r["verdict"] == "infra-excluded" and not r["attempt"]:
                skipped[name] += 1
                continue
            key = (name, r["task"], int(r["attempt"]))
            require(
                r["verdict"] in ("pass", "fail") and key not in pairs, "invalid trial"
            )
            pairs[key] = r
    tasks = sorted({t for _, t, _ in pairs})
    require(
        len(tasks) == 108
        and len(pairs) == 648
        and set(slots) <= set(tasks)
        and skipped == {"mini-swe-agent": 1},
        "incomplete cohort",
    )
    for i, t in enumerate(tasks, 1):
        for name in NAMES:
            for a in range(1, 4):
                key = (name, t, a)
                r = pairs[key]
                info = {
                    "harness": name,
                    "task": i,
                    "slot": slots.get(t, 0),
                    "attempt": a,
                    "passed": int(r["verdict"] == "pass"),
                    "calls": int(r["calls"]),
                    "usd": r["cost_usd"],
                    "output": int(r["output_tokens"]),
                }
                yield info


def refresh(archive):
    writer = csv.DictWriter(sys.stdout, fieldnames=META, lineterminator="\n")
    writer.writeheader()
    writer.writerows(trials(archive))


def select(row):
    return row["slot"] in SLOTS


def position(rows, key):
    """Count all five-task subsets. Keep all trials of a task and all paired harnesses together."""
    groups = defaultdict(int)
    target = sum(r[key] for r in rows if select(r))
    for r in rows:
        groups[r["task"]] += r[key]
    k = len(SLOTS)
    ways = [Counter() for _ in range(k + 1)]
    ways[0][0] = 1
    for value in groups.values():
        for size in range(k, 0, -1):
            for subtotal, count in ways[size - 1].items():
                ways[size][subtotal + value] += count
    freq = ways[k]
    total = sum(freq.values())
    require(total == math.comb(len(groups), k) and freq[target] > 0, "subset count")
    return target, sum(v for x, v in freq.items() if x < target), freq[target], total


def load(receipts):
    data = CSV.read_bytes()
    require(
        hashlib.sha256(data).hexdigest()
        == "392ecbcfe37887e0c0dfb5fead6eeb878282eb286d0f6169da2520824280fa45",
        "changed public counts",
    )
    rows = []
    for r in table(data):
        rows.append(
            {
                k: (v if k == "harness" else Decimal(v) if k == "usd" else int(v))
                for k, v in r.items()
            }
        )
    require(
        {(r["harness"], r["task"], r["attempt"]) for r in rows}
        == {(h, i, a) for h in NAMES for i in range(1, 109) for a in range(1, 4)}
        and len(rows) == 648,
        "panel",
    )
    local = [r for r in json.loads(receipts.read_text()) if r["slot"] in SLOTS]
    keys = sorted(
        (r["slot"], r["reward"], r["calls"], r["nano"], r["output"]) for r in local
    )
    require(
        hashlib.sha256(json.dumps(keys).encode()).hexdigest()
        == "42118a6f39470b3dac58805d6f9aa91ce34dc38c9eb5c474e66ea905bef05f40",
        "changed Bird counts",
    )
    require(
        all(
            r["attempt"] == "1"
            and r["task"] == PLAN[r["slot"]]["task"]
            and r["revision"] == "ff18b053f7f710a65fbe0649e8a216ef13aef36f"
            for r in local
        ),
        "mismatched Bird task",
    )
    bird = [
        {"slot": i, "passed": v, "calls": c, "usd": Decimal(n) / 10**9, "output": o}
        for i, v, c, n, o in keys
    ]
    return rows, bird


def n(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def line(*items):
    print("| " + " | ".join(map(str, items)) + " |")


def score(g):
    return f"{sum(r['passed'] for r in g)}/{len(g)}"


def show_position(rows, key):
    v, lt, eq, total = position(rows, key)
    return f"{n(v, 0)} | {n(100 * lt / total, 2)} % | {n(100 * (lt + eq) / total, 2)} %"


def show_contrast(g, label):
    groups = defaultdict(list)
    for r in g:
        groups[r["task"]].append(r)
    hist = Counter(sum(r["passed"] for r in h) for h in groups.values())
    mixed = [h for h in groups.values() if 0 < sum(r["passed"] for r in h) < 3]
    pairs = [
        tuple(mean(r["calls"] for r in h if r["passed"] == v) for v in (1, 0))
        for h in mixed
    ]
    a, b = map(mean, zip(*pairs))
    line(
        label,
        " / ".join(str(hist[i]) for i in range(4)),
        len(pairs),
        n(a),
        n(b),
        n(median(a - b for a, b in pairs)),
        f"{sum(a < b for a, b in pairs)}/{len(pairs)}",
    )


def report(rows, bird):
    groups = {
        label: [r for r in rows if r["harness"] == name]
        for name, label in NAMES.items()
    }
    five = [r for r in rows if select(r)]
    print("""# DeepSWE 1.1 · Les cinq tâches de H159 parmi les 108

Les cinq tâches avec verdict H159 dans cet instantané portent les numéros **7, 9, 14, 15 et 19**. Sur le Hub, mini-swe-agent et OpenHands SDK y réussissent ensemble **17 essais sur 30** (56,7 %), contre **335 sur 618** (54,2 %) ailleurs. Ce groupe est proche du milieu de la distribution des réussites publiques. Il demande relativement peu d’appels aux deux témoins.

## Les premiers essais, à tâche identique

| Harnais et fournisseur | Succès | Appels | Jetons de sortie | Sortie par appel | USD déclarés |
|---|---:|---:|---:|---:|---:|""")
    first = {
        label: [r for r in g if select(r) and r["attempt"] == 1]
        for label, g in groups.items()
    }
    for label, g in [
        ("Bird H159 · Pearl", bird),
        *[(h + " · Hub", g) for h, g in first.items()],
    ]:
        calls = sum(r["calls"] for r in g)
        out = sum(r["output"] for r in g)
        line(
            label,
            score(g),
            n(calls, 0),
            n(out, 0),
            n(out / calls),
            n(sum(r["usd"] for r in g), 6),
        )
    print("""
Un appel désigne une requête au modèle. Une même requête peut proposer plusieurs outils. Les routeurs, tarifs, limites et conventions de comptage diffèrent. Les identités de poids et de quantification entre Pearl et le Hub restent à établir. Ces coûts ne mesurent donc pas à eux seuls l’efficacité des harnais. Les essais Pearl des témoins, [étudiés séparément](provider.md), sont exclus.

| N° | Bird, appels | mini, succès | mini, appels min–max | OpenHands, succès | OpenHands, appels min–max |
|---:|---:|---:|---:|---:|---:|""")
    for item in bird:
        s = item["slot"]
        parts = []
        for name in NAMES:
            g = [r for r in five if r["harness"] == name and r["slot"] == s]
            calls = [r["calls"] for r in g]
            parts.extend([score(g), f"{min(calls)}–{max(calls)}"])
        line(s, item["calls"], *parts)
    print("""
Bird dépasse les trois nombres d’appels de mini sur chacune des cinq tâches. Face à OpenHands, il dépasse les trois valeurs sur les tâches 9, 15 et 19. Il reste dans leur plage sur la 7 et en dessous sur la 14. Sur la 19, les six essais publics réussissent. Sur la 7, les deux témoins échouent au premier essai, puis chacun réussit une fois.

## Les trois tentatives publiques

| Harnais | Tâches | Succès | Taux | Appels moyens | USD moyens | Sortie moyenne en jetons |
|---|---|---:|---:|---:|---:|---:|""")
    for label, g in groups.items():
        for scope, h in (
            ("5 de H159", [r for r in g if select(r)]),
            ("103 autres", [r for r in g if not select(r)]),
            ("108", g),
        ):
            line(
                label,
                scope,
                score(h),
                n(100 * mean(r["passed"] for r in h)) + " %",
                n(mean(r["calls"] for r in h)),
                n(mean(r["usd"] for r in h), 6),
                n(mean(r["output"] for r in h), 0),
            )
    print("""
## Où se situent ces cinq tâches ?

On considère les **111 469 176** groupes possibles de cinq tâches parmi les 108. Pour chaque tâche, ses trois tentatives restent ensemble. La ligne combinée garde aussi les deux harnais ensemble. Les colonnes donnent la part des groupes situés sous le total observé, puis la part en incluant les ex æquo.

| Référence | Succès | Moins | Au plus | Appels | Moins | Au plus |
|---|---:|---:|---:|---:|---:|---:|""")
    for label, g in [
        *groups.items(),
        ("Ensemble", rows),
        ("Ensemble, tirage de 11 seulement", [r for r in rows if r["slot"]]),
    ]:
        line(label, show_position(g, "passed"), show_position(g, "calls"))
    print("""
La dernière ligne restreint le calcul aux **462** groupes possibles dans les onze tâches DeepSWE du tirage initial. Ces positions décrivent les résultats publics. Les cinq verdicts disponibles peuvent dépendre de l’ordre d’exécution et de la durée des essais. Cette comparaison ne donne ni une probabilité d’échec de Bird ni un classement officiel.

## À tâche identique, réussir demande-t-il plus d’appels ?

| Harnais | Tâches avec 0 / 1 / 2 / 3 succès | Tâches mixtes | Appels en cas de succès | En cas d’échec | Écart médian | Moins d’appels en cas de succès |
|---|---:|---:|---:|---:|---:|---:|""")
    for label, g in groups.items():
        show_contrast(g, label)
    print(
        """
Pour les tâches où les deux verdicts existent, on calcule séparément les deux moyennes au sein de chaque tâche, puis on donne le même poids à chaque tâche. L’écart médian porte sur les différences succès moins échec au sein de chaque tâche. Les échantillons mixtes des deux harnais diffèrent. Aucun sens de variation uniforme ne ressort.

## Provenance et reproduction

[Archive publique du Hub]("""
        + hub.BASE
        + hub.ARCHIVE
        + """) · [Table de compteurs](deepwide.csv) · [Calcul](deepwide.py) · [Reçus H159](receipts.json) · [Tirage](../random20/schedule.csv)

Version 0.1.19, Qwen4-35B-A3B-FP8, effort élevé, fournisseur hf-endpoint. Une ligne d’infrastructure de mini sans numéro de tentative est écartée. Les 648 lignes notées restent incluses. Le champ `task` désigne le rang du nom de tâche dans l’ordre trié de l’archive. Le champ `slot` vaut zéro en dehors des onze tâches du tirage. Les jetons et les montants reprennent les déclarations agrégées du Hub. Certains relevés par appel sont incomplets, comme le signale [le contrôle détaillé](publicmetrics.md). Aucun montant manquant par appel n’est reconstitué.

Depuis `bench/campaign`, la première commande reconstruit le rapport hors ligne. La deuxième reconstruit la table à partir de la seule archive agrégée, dont l’empreinte est contrôlée avant lecture. Ajouter `--archive CHEMIN` pour une copie locale.

```sh
PYTHONPATH=..:. python -BP -m ovh159.deepwide
PYTHONPATH=..:. python -BP -m ovh159.deepwide --refresh
```"""
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--receipts", type=Path, default=HERE / "receipts.json")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.refresh:
        refresh(args.archive)
    else:
        report(*load(args.receipts))

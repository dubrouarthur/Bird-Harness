"""Common first trials, cost decomposition and repeatability. No new inferences."""

from collections import Counter
from decimal import Decimal
from random20 import paired88 as p, contrast152, study121

BIRDS = (117, 119, 139, 147)
WITNESSES = ("openhands-sdk", "mini-swe-agent", "qwen-code", "deepseek-harness")
CATEGORIES = ("empty", "submitted", "solved")


def paired():
    data = p.experiments()
    groups = contrast152.grouped(data)
    groups = {k: groups[k] for k in CATEGORIES}
    slots = sorted(s for chunk in groups.values() for s in chunk)
    p.require(
        len(set(slots)) == len(slots) == 10 and all(1 <= i <= 20 for i in slots), "draw"
    )
    p.require(len(p.REFERENCE) == 25, "controls changed")
    by_agent = {}
    for h in BIRDS:
        rows = [data[h][i] for i in slots]
        p.require(
            all(
                r["benchmark"] == "deep-swe"
                and r["local_loopback"]
                and r["reward"] in (0, 1)
                for r in rows
            ),
            "profile or receipt",
        )
        by_agent[h] = {
            r["slot"]: (r["reward"], r["calls"], Decimal(r["nano"]) / 10**9)
            for r in rows
        }
    for h, row in p.REFERENCE.items():
        by_agent[h] = {i: (row[i], *p.PUBLIC_METERS[h][i]) for i in slots}

    def total(h, idx=0, keys=slots):
        return sum(by_agent[h][i][idx] for i in keys)

    trials = study121.load()
    summary = {}
    for h in (*BIRDS, *WITNESSES):
        wins = total(h)
        ranking = [total(w) for w in p.REFERENCE]
        if h in BIRDS:
            ranking.append(wins)
        else:
            ranking.append(total(147))
        repeats = []
        if h in WITNESSES:
            for n in (1, 2, 3):
                selected = [
                    r
                    for r in trials
                    if r["harness"] == h and r["attempt"] == n and r["slot"] in slots
                ]
                p.require(
                    sorted(r["slot"] for r in selected) == slots, "trace mismatch"
                )
                repeats.append(sum(r["passed"] for r in selected))
            p.require(repeats[0] == wins, "trace/receipt mismatch")
        summary[h] = dict(
            wins=wins,
            rank=1 + sum(w > wins for w in ranking),
            tied=ranking.count(wins) > 1,
            calls=total(h, 1),
            cost=total(h, 2),
            repeats=repeats,
            parts=[(total(h, 0, keys), total(h, 1, keys)) for keys in groups.values()],
        )
    missing = Counter()
    retained = Counter()
    for i in groups["submitted"]:
        row = data[147][i]
        missing[row["f2p_total"] - row["f2p_passed"]] += 1
        retained.update(
            {k: row[k] for k in ("f2p_total", "f2p_passed", "p2p_total", "p2p_passed")}
        )
    return summary, missing, retained


def render():
    summary, missing, retained = paired()
    names = {
        117: "Bird H117",
        119: "Bird H119",
        139: "Bird H139",
        147: "Bird H147",
        "openhands-sdk": "OpenHands SDK",
        "mini-swe-agent": "mini-swe-agent",
        "qwen-code": "Qwen Code",
        "deepseek-harness": "DeepSeek Harness",
    }
    a, b = summary[147], summary["openhands-sdk"]
    parts = [x[1] - y[1] for x, y in zip(a["parts"], b["parts"], strict=True)]
    diff = a["calls"] - b["calls"]
    report = [
        "# Pourquoi le nombre d’appels baisse sans gain de résolution",
        "",
        "**DeepSWE 1.1 · Qwen4 35B-A3B · effort élevé.** Les quatre versions de Bird ont un premier verdict sur les mêmes dix tâches. "
        "Les rangs sont locaux et portent uniquement sur les réussites. Chaque version de Bird est insérée séparément parmi les 25 références publiques. "
        "Les rangs des références incluent H147. Le signe = indique un ex æquo.",
        "",
        "| Harnais | Réussites | Rang sur 26 | Appels | Inférence USD | Réussites aux essais 1, 2 et 3 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for h, r in summary.items():
        position = ("=" if r["tied"] else "") + str(r["rank"])
        rep = " · ".join(map(str, r["repeats"])) or "Série incomplète"
        report.append(
            f"| {names[h]} | {r['wins']}/10 | {position} | {r['calls']} | {r['cost']:.5f} | {rep} |"
        )
    report.extend(
        [
            "",
            "## Où vont les appels supplémentaires",
            "",
            "Les groupes sont définis après observation des résultats de H147. Chaque cellule donne les réussites et les appels cumulés du premier essai. "
            "Les trois groupes ne permettent pas de prédire une prochaine tentative.",
            "",
            "| Groupe selon le résultat de H147 | Bird H147 | OpenHands SDK | mini-swe-agent | Écart d’appels avec OpenHands |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for i, (label, n) in enumerate(
        (("Correctif vide", 3), ("Livré et rejeté", 6), ("Réussi", 1))
    ):

        def cell(h):
            wins, calls = summary[h]["parts"][i]
            return f"{wins}/{n} · {calls}"

        report.append(
            f"| {label} | {cell(147)} | {cell('openhands-sdk')} | {cell('mini-swe-agent')} | {parts[i]:+} |"
        )
    report.extend(
        [
            "",
            f"Les correctifs vides représentent {parts[0]} des {diff} appels supplémentaires ({parts[0] / diff:.1%}). "
            "Un dépôt modifié sans correctif livré ne permet pas de savoir si les changements locaux auraient passé les tests.",
            "",
            f"Les six correctifs rejetés après livraison préservent {retained['p2p_passed']}/{retained['p2p_total']} contrôles existants. "
            f"Ils réussissent {retained['f2p_passed']}/{retained['f2p_total']} nouveaux contrôles. "
            f"Il en manque exactement un sur {missing[1]} tâches. Chaque tâche exige tous ses contrôles. "
            "Le nombre de tests réussis ne donne aucun point partiel.",
            "",
            "## Portée de la mesure",
            "",
            "Tirage initial de 20/195 tâches dont 11/108 DeepSWE. Les 10/108 avec verdict commun représentent 9,26 % de DeepSWE. "
            "Les répétitions ne remplacent aucun premier essai. Les coûts excluent l’hébergement et les interruptions sans note. "
            "Les compteurs et tarifs de Pearl Research diffèrent du proxy du Hub. L’identité des poids avec le FP8 du Hub reste à établir. "
            "Bird utilise uniquement la boucle locale sur DeepSWE. Des références historiques ont pu être mesurées en ligne.",
            "",
            "[Protocole](../random20/protocol150.md) · [Données publiques](../random20/controls79.csv) · [Reçus Bird](../random20/receipts89.json) · [Traces agrégées](../random20/events121.csv)",
            "",
            "Recalcul hors ligne depuis `bench/campaign` avec `PYTHONPATH=..:. python -m ovh157.deepswe`.",
        ]
    )
    return "\n".join(report) + "\n"


if __name__ == "__main__":
    print(render(), end="")

"""Recompute the cost/quality frontier against the fixed Qwen reference slice."""
from collections import Counter
import csv
from decimal import Decimal as D
from pathlib import Path
from statistics import median

from next24 import compare
from twelve import leaderboard

HERE = Path(__file__).parent


def evaluate(wins, unit_cost, pool):
    if type(wins) is not int or not 0 <= wins <= 36 or not unit_cost.is_finite() or unit_cost <= 0:
        raise ValueError("Invalid projected values")
    highest = max(wins, max(r["passes"] for r in pool.values()))
    cheapest = min(unit_cost, min(r["hlb_usd_per_trial"] for r in pool.values()))

    def index(n, price):
        return 70 * D(n) / highest + 30 * cheapest / price

    me = index(wins, unit_cost)
    others = {h: index(r["passes"], r["hlb_usd_per_trial"]) for h, r in pool.items()}
    top = max(others.values())
    return me, top, 1 + sum(v > me for v in others.values()), sorted(h for h in others if others[h] == top)


def limit(wins, pool):
    lo, hi = D(0), D(1)
    for _ in range(80):
        mid = (lo + hi) / 2
        me, best, _, _ = evaluate(wins, mid, pool)
        if me > best:
            lo = mid
        else:
            hi = mid
    return lo


def analysis():
    old = compare.local33()
    controls = compare.public_slices()[0]
    costs = compare.sensitivity(old)[1] / len(old)
    data, groups = compare.inputs()
    names = groups[compare.prices.TB]
    loss = Counter(r["task"] for r in old if r["verdict"] != "pass")
    top = max(r["passes"] for r in controls.values())
    won = len(old) - sum(loss.values())
    leaders = sorted(h for h, r in controls.items() if r["passes"] == top)
    table = []
    for name in sorted(names, key=lambda x: (-loss[x], x)):
        rows = [r for r in old if r["task"] == name]
        public = [data[h, name] for h in controls]
        calls = sum(int(r["calls"]) for r in rows)
        out = sum(int(r["output_tokens"]) for r in rows)
        price = compare.sensitivity(rows)[1]
        table.append((name, 3 - loss[name], *(data[h, name]["passes"] for h in leaders), calls,
                      median(x["calls"] for x in public), out, median(x["output_tokens"] for x in public), price))
    return won, costs, controls, leaders, table


def page():
    won, cost, controls, leaders, table = analysis()
    me, best, rank, _ = evaluate(won, cost, controls)
    leader_names = [leaderboard.DISPLAY[h] for h in leaders]
    lines = [
        "# Bird et les 25 références sur les 12 tâches de terminal", "",
        f"**Bird 33 en local** obtient {won}/36 et un indice simulé de {me:.2f} ({rank}/26). "
        f"La meilleure référence atteint {best:.2f}. Les deux premiers totaux de résolution atteignent 29/36. "
        "Sur ces entrées, il faut au moins six réussites de plus pour les dépasser à effectif inchangé.", "",
        "Cette analyse utilise le dernier panel local complet, avec ses arrêts de coût comptés en échecs. "
        "Les règles de temps et l’infrastructure diffèrent. Aucune inscription de Bird sur le classement officiel.", "",
        "## Quelle combinaison de coût et de qualité viser ?", "",
        "À chaque ligne, le maximum de réussites et le minimum de coût sont recalculés en incluant Bird. "
        "L’indice vaut 70 × réussites / maximum + 30 × minimum / coût. "
        "Le tarif simulé de Bird 33 est de %.7f USD par essai. Les montants utilisent le tarif de référence, "
        "pas la facture du fournisseur." % cost, "",
        "| Hypothèse Bird | Indice au coût de Bird 33 | Meilleur concurrent recalculé | Rang simulé de Bird | Coût limite pour la première place, USD/essai |",
        "|---:|---:|---|---:|---:|",
    ]
    for n in (won, 28, 29, 30, 31, 32, 33):
        score, target, place, ids = evaluate(n, cost, controls)
        high = ", ".join(leaderboard.DISPLAY[h] for h in ids)
        lines.append(f"| {n}/36 | {score:.2f} | {high} · {target:.2f} | {place}/26 | {limit(n, controls):.7f} |")
    lines += ["", "Les seuils sont arrondis. Il faut rester en dessous du seuil exact pour gagner sans égalité. "
              "À 30/36, viser 0,0050 USD par essai. À coût simulé constant, viser 32/36. "
              "Ces objectifs ne prédisent ni une réussite ni un rang sur les 195 tâches.", "",
              "## Où se concentrent les écarts ?", "",
              "Chaque ligne totalise trois essais. Les médianes sont calculées sur 25 harnais. Les deux colonnes "
              "après Bird montrent les réussites des premiers en résolution sur le panel complet.", "",
              "| Tâche | Bird 33 | " + " | ".join(leader_names) + " | Appels Bird | Médiane | Sorties Bird en jetons | Médiane | Coût simulé Bird, USD |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in table:
        lines.append("| " + " | ".join([str(x) for x in row[:-1]] + [f"{row[-1]:.5f}"]) + " |")
    lines += ["", "Un grand nombre de tours courts et une longue génération sans retour d’outil appellent "
              "des traitements distincts. Les compteurs décrivent ces profils sans en démontrer la cause. "
              "Les noms des tâches et les notes externes n’entrent jamais dans la décision de l’agent.", "",
              "Sources disponibles dans [les métriques de référence](../next24/pricing/task_metrics.csv) "
              "et [les 36 essais locaux](../twelve/trials.csv). Depuis le répertoire campaign, exécuter "
              "`python -m round34.frontier` pour reconstruire cette page.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    (HERE / "frontier.md").write_text(page(), encoding="utf-8")

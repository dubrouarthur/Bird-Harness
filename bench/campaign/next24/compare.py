"""Frozen Harness Hub task slices and a separate, local Bird comparison. No external calls."""
import csv
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import median

from .pricing import pricing as prices
from .schedule import allocation
from twelve.leaderboard import DISPLAY

HERE = Path(__file__).parent
D = Decimal


def inputs():
    data = prices.verify(*[(prices.HERE / f).read_text(encoding="utf-8")
                           for f in ("task_metrics.csv", "sources.csv")])
    groups = prices.panel()
    expected = {(b, t, n) for b, tasks in groups.items() for t in tasks for n in (1, 2, 3)}
    if {(b, t, n) for _, b, t, n in allocation()} != expected or len(expected) != 72:
        raise ValueError("Check fixed sample")
    if set(h for h, _ in data) != set(DISPLAY):
        raise ValueError("Reference set changed")
    return data, groups


def numbers(data, tasks):
    rows = {h: prices.aggregate(data, h, tasks) for h in DISPLAY}
    best = max(v["rate"] for v in rows.values())
    cheap = min(v["hlb_usd_per_trial"] for v in rows.values())
    for v in rows.values():
        v["relative"] = 70 * v["rate"] / best + 30 * cheap / v["hlb_usd_per_trial"]
        v["calls_per_trial"] = D(v["calls"]) / v["scored"]
    return rows


def front(rows):
    # A harness belongs to this set if no other one matches or beats
    # its success, dollar cost and time, with at least one strict win.
    def criteria(v):
        return (-v["passes"], v["hlb_usd_per_trial"], v["agent_s_per_trial"])
    points = {k: criteria(v) for k, v in rows.items()}
    return {h for h, p in points.items()
            if not any(q != p and all(a <= b for a, b in zip(q, p, strict=True)) for q in points.values())}


def public_slices():
    data, groups = inputs()
    return [numbers(data, tasks) for tasks in (groups[prices.TB], groups[prices.SWE],
                                              groups[prices.TB] + groups[prices.SWE])]


def counterfactual(i, o, nano):
    """Infer integer cached input from a *settled* Pearl invoice only.

    The caller must rule out remaining reservations, discounts or other fees.
    This is route sensitivity, never the official meter or an observed bill.
    """
    if any(type(x) is not int or x < 0 for x in (i, o, nano)) or i == 0:
        raise ValueError("Invalid invoice")
    cached, residual = divmod(40 * i + 300 * o - nano, 40 - 3)
    if residual or not 0 <= cached <= i:
        raise ValueError("The three token prices do not reconstruct this receipt")
    return cached, D(prices.price(i, cached, o)) / prices.UNIT


def local33():
    with (HERE.parent / "twelve/trials.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if (len(rows) != 36 or {(r["task"], int(r["attempt"])) for r in rows} !=
            {(t, n) for _, b, t, n in allocation() if b == prices.TB}
            or any(r["verdict"] not in ("pass", "fail") or r["effort"] != "high" or
                   r["model"] != "Qwen4-35B-A3B" for r in rows)):
        raise ValueError("Expected the complete local release 33 panel")
    return rows


def sensitivity(rows):
    invoices = []
    for r in rows:
        charge = D(r["usd_with_reserves"]) * 10**9
        if charge != int(charge) or D(r.get("reserve_usd", "0")):
            raise ValueError("Incomplete settlement")
        invoices.append(counterfactual(int(r["prompt_tokens"]), int(r["output_tokens"]), int(charge)))
    return sum(c for c, _ in invoices), sum(x for _, x in invoices)


def kinds(rows, wins):
    counts = Counter((r["passes"] > wins) - (r["passes"] < wins) for r in rows.values())
    return counts[1], counts[0], counts[-1]


def fmt(v, n=2):
    return f"{v:.{n}f}".replace(".", ",")


def fmt_count(n):
    return f"{n:,}".replace(",", " ")


def comparison(trials):
    a, b, all_rows = public_slices()
    wins = sum(r["verdict"] == "pass" for r in trials)
    upper, equal, lower = kinds(a, wins)
    cost = sum(D(r["usd_with_reserves"]) for r in trials)
    inputs = sum(int(r["prompt_tokens"]) for r in trials)
    cached, simulated = sensitivity(trials)
    calls = sum(int(r["calls"]) for r in trials)
    secs = sum(D(r["seconds"]) for r in trials)
    total = sum(v["scored"] for v in all_rows.values())
    dropped = sum(v["infra_excluded"] for v in all_rows.values())
    leaders = front(all_rows)
    lines = [
        "# Qwen4‑35B‑A3B · les 24 tâches retenues", "",
        f"**OpenHands SDK obtient {max(v['passes'] for v in all_rows.values())}/72** sur les 24 tâches réunies. "
        "Sur les douze tâches de terminal, Copilot CLI et mini-swe-agent arrivent en tête. "
        "Le changement de sélection modifie donc la cible.", "",
        f"Ces calculs reprennent {fmt_count(total)} essais publics notés de 25 harnais en effort élevé, après exclusion "
        f"de {dropped} incidents d’infrastructure. Les 12 tâches Terminal-Bench 2.1 et les 12 tâches DeepSWE 1.1 "
        "ont trois répétitions chacune. Ce sous-ensemble de développement représente 24 des 195 tâches de "
        "[Harness Hub 0.1.19](../twelve/leaderboard.md). Aucun rang de Bird n’en découle.", "",
        "## Quelle cible viser sur chaque sélection ?", "",
        "| Mesure | Terminal · 36 essais | DeepSWE · 36 essais | Ensemble · 72 essais |",
        "|---|---:|---:|---:|",
    ]
    for label, key, digits, direction in (
        ("Réussites", "passes", 0, max), ("Indice relatif 70/30", "relative", 2, max),
        ("USD par essai", "hlb_usd_per_trial", 5, min), ("USD par réussite", "hlb_usd_per_pass", 5, min),
        ("Durée par essai en s", "agent_s_per_trial", 1, min), ("Appels par essai", "calls_per_trial", 1, min),
        ("Tâches réussies trois fois", "pass_all3", 2, max)):
        values = []
        for pool in (a, b, all_rows):
            target = direction(v[key] for v in pool.values())
            names = ", ".join(sorted(DISPLAY[h] for h in pool if pool[h][key] == target))
            value = fmt(target, digits) if key != "pass_all3" else fmt(100 * target, 1) + " %"
            values.append(f"{names} · {value}")
        lines.append("| " + " | ".join([label, *values]) + " |")
    lines += ["| **Bird 33 · local** | **24/36** | Non mesuré | Non classé |", "", "Chaque colonne recalcule l’indice des 25 références sur sa seule sélection. "
              "Il additionne 70 fois le taux de réussite divisé par le meilleur taux et 30 fois le coût minimal par essai "
              "divisé par le coût du harnais. Sur les 24 tâches les deux familles ont le même effectif. "
              "Les indices des trois colonnes ont donc des bases différentes.", "",
              "## Les 25 harnais sur les mêmes 24 tâches", "",
              "Le tableau est trié par réussites puis par coût. Le symbole ◆ indique qu’aucun autre harnais de cette sélection "
              "n’égale ou n’améliore simultanément les réussites, le coût et la durée avec un gain strict sur au moins un critère. "
              "Les écarts ne constituent pas des tests de significativité.", "",
              "| Harnais | Terminal /36 | DeepSWE /36 | Total /72 | 3 sur 3 | USD/essai | s/essai | Appels/essai | 70/30 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    lines.append(f"| **Bird 33 · local** | **{wins}** | Non mesuré | Non classé | — | — | — | — | — |")
    for h in sorted(all_rows, key=lambda x:(-all_rows[x]["passes"], all_rows[x]["hlb_usd_per_trial"])):
        v = all_rows[h]
        cols = [DISPLAY[h] + (" ◆" if h in leaders else ""), a[h]["passes"], b[h]["passes"],
                v["passes"], fmt(100*v["pass_all3"], 1) + " %", fmt(v["hlb_usd_per_trial"], 5),
                fmt(v["agent_s_per_trial"], 1), fmt(v["calls_per_trial"], 1), fmt(v["relative"])]
        lines.append("| " + " | ".join(map(str, cols)) + " |")
    lines += ["", "## Repère local antérieur sur le terminal", "",
              f"Bird 33 a obtenu **{wins}/36**. Parmi les 25 valeurs publiques, {upper} sont supérieures, {equal} identiques "
              f"et {lower} inférieures. La médiane est de {median(v['passes'] for v in a.values())}/36. "
              f"Bird a utilisé {fmt(D(calls)/36,1)} appels et {fmt(secs/36,1)} secondes par essai. "
              "La machine, le chronométrage et les règles d’arrêt diffèrent de Harbor.", "",
              f"Les reçus locaux totalisent {fmt(cost, 6)} USD, soit {fmt(cost/36, 5)} USD par essai. "
              f"En conservant les volumes et en appliquant uniquement la grille de prix du classement, le coût théorique "
              f"devient {fmt(simulated,6)} USD, soit {fmt(simulated/36,5)} USD par essai. "
              "Cette simulation isole l’effet du tarif. Elle ne prédit ni le cache ni le prix d’une exécution sous Harbor.", "",
              f"Les 36 reçus soldés donnent {fmt_count(cached)} jetons en cache sur {fmt_count(inputs)} entrées par reconstruction. "
              "Pour chaque reçu, on soustrait le coût payé en milliardièmes de dollar du prix de toutes les entrées à 40 "
              "et de toutes les sorties à 300, puis on divise par 37, la réduction unitaire en cache. "
              "Les résultats doivent être des entiers compris entre zéro et le nombre d’entrées. "
              "Cette méthode suppose ces trois prix constants sans autre frais ni réduction.", "",
              "[Tâches et résultats](pricing/verdict_counts.csv) · [Volumes et temps](pricing/task_metrics.csv) · "
              "[Tarifs et sources](pricing/method.md) · [Essais Bird 33](../twelve/trials.csv) · "
              "[Ordre des 72 essais](schedule.csv) · [Recalcul](compare.py)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    print(comparison(local33()), end="")

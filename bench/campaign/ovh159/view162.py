"""One row per shared cohort. Scores first, costs descriptive only."""
from decimal import Decimal
from statistics import median

from . import ds161, ds162, local162, peer_phases, view161


def cells(en, n, results):
    if not n:
        return ["Pending" if en else "En attente"] * 3
    best = max(item["passed"] for item in results)
    out = []
    for item in results:
        wins = item["passed"]
        score = f"{100 * wins / n:.1f}"
        money = f"{Decimal(item['nano_est']) / (n * 10**9):.3f}"
        if not en:
            money = money.replace(".", ",") + " $"
            score = score.replace(".", ",") + " %"
        else:
            money = "$" + money
            score += "%"
        score += f" ({wins}/{n})"
        if wins == best and best > 0:
            score = f"**{score}**"
        out.append(f"{score}<br>*{money}*")
    return out


def brief(en):
    panels = local162.load()["panels"]
    base = view161.BASE
    prior = ds161.collect(ds161.parse(ds161.SOURCE.read_bytes()))
    new = ds162.collect(ds162.parse(ds162.SOURCE.read_bytes()))
    matches = ds162.crossover(new, prior)
    trials = [
        {"passed": sum(g[i]["reward"] for g in matches.values()),
         "nano_est": sum(g[i]["nano_est"] for g in matches.values())}
        for i in range(3)
    ]
    if en:
        lead = "One attempt per task. Success rate above estimated inference USD per task, excluding hosting. Only tasks graded for all three enter each row."
        header = "Benchmark | Shared / planned"
        note = ("Development results only. The Git and Python panels use Bird's own instructions. "
                "DeepSWE uses mini's instructions and Bash schema for H162 and mini. "
                "At the time of this earlier experiment, the CLI used H117. No official rank.")
        older = "Earlier measurements and other cohorts"
    else:
        lead = "Un essai par tâche. Taux de réussite puis coût moyen estimé de l’inférence par tâche en USD, hors hébergement. Chaque ligne retient les tâches notées pour les trois harnais."
        header = "Banc d’essai | Communes / prévues"
        note = ("Résultats expérimentaux. Git et Python utilisent les consignes propres à Bird. "
                "Pour DeepSWE, H162 et mini reçoivent les consignes et le schéma Bash de mini. "
                "Lors de cette ancienne expérience, la CLI utilisait H117. Aucun rang officiel.")
        older = "Mesures précédentes et autres échantillons"
    label = "Public benchmark" if en else "Benchmark public"
    local = "Local experiments with Bird's own instructions" if en else "Tests locaux avec les consignes de Bird"
    headers = [f"| {header} | Bird H162 | Bird H161 | mini-swe-agent 2.4.6 |",
               "|---|:---:|:---:|:---:|:---:|"]
    lines = [f"**DeepSeek-V4.1-Flash-1017 · OVHcloud** · {lead}", "", f"#### {label}", "", *headers]
    n = len(matches)
    lines += [f"| [DeepSWE 1.1]({base}/ds162.md) | {n}/{len(ds162.SLOTS)} | " + " | ".join(cells(en, n, trials)) + " |"]
    labels = {15:"FastAPI", 14:"kgateway", 7:"Bandit", 9:"Clack", 10:"sqlite-utils",
              17:"python-statemachine", 19:"Task", 12:"eicrud", 4:"Koota", 18:"ofetch", 3:"Boa"}
    for slot in ds162.SLOTS:
        items = (new[slot,"bird"].grade, prior[slot,"bird"].grade, prior[slot,"mini"].grade)
        if all(g is None for g in items):
            continue
        def status(g):
            if g is None:
                return "—"
            return ("**Pass**" if en else "**Réussi**") if g["reward"] else ("Fail" if en else "Échec")
        lines.append(f"| ↳ {labels[slot]} | {sum(g is not None for g in items)}/3 " + ("grades" if en else "verdicts") + " | " + " | ".join(map(status, items)) + " |")
    lines += ["", ("— No verdict. The sample covers 11 of 108 tasks (10.2%)." if en else "— Sans verdict. Tirage de 11 tâches sur 108 (10,2 %)."),
              "", f"#### {local}", "", *headers]
    for name in ("git", "python"):
        title = local162.PANELS[name]
        planned = view161.ovh161.SIZE[name]
        n = panels[name]["matched"]
        data = [panels[name]["results"][a] for a in ("162", "161", "mini")]
        lines.append(f"| [{title}]({base}/local162.md) | {n}/{planned} | " + " | ".join(cells(en, n, data)) + " |")
    return "\n".join([*lines, "", note, "",
                      f"[H162]({base}/port162.md) · [OpenHands vs mini]({base}/contrast162.md) · "
                      f"[Qwen4-35B-A3B]({base}/results.md)", "",
                      f"<details><summary>{older}</summary>", "", view161.brief(en), "", "</details>"])


def contrast():
    dataset = peer_phases.load()
    pairs = list(zip(dataset[::2], dataset[1::2], strict=True))
    lines = [
        "# DeepSWE · Quand un seul harnais réussit",
        "",
        "Sur les 108 tâches du premier essai Qwen4-35B-A3B à effort élevé, OpenHands SDK en résout 61 et mini-swe-agent 55. "
        "Les compteurs ci-dessous viennent de 216 trajectoires publiques. Chaque cellule donne OpenHands puis mini.",
        "",
        "| Résultat des deux harnais | Tâches | Tâches avec suite après la dernière édition | Tâches avec revue Git après la dernière édition | Intervalles avec test entre deux éditions, médiane | Appels, médiane |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, key in [("OpenHands seul", (1, 0)), ("mini seul", (0, 1)),
                      ("Les deux", (1, 1)), ("Aucun", (0, 0))]:
        chosen = [p for p in pairs if tuple(x["passed"] for x in p) == key]

        def pair(field, count=False):
            def metric(i):
                values = [p[i][field] for p in chosen]
                return sum(v > 0 for v in values) if count else median(values)
            return " / ".join(f"{metric(i):g}".replace(".", ",") for i in (0, 1))

        lines.append(f"| {name} | {len(chosen)} | {pair('checks_after', True)} | {pair('reviews_after', True)} | {pair('repairs')} | {pair('calls')} |")
    lines += [
        "",
        "Sur les 23 succès propres à OpenHands, celui-ci lance une suite après sa dernière édition dans 18 cas, mini dans 12. "
        "Sur les 17 succès propres à mini, le sens s’inverse (11 contre 14). "
        "Les deux harnais vérifient aussi des tâches qu’ils ratent. Pour Bird, l’hypothèse à tester est de repérer une vérification invalidée par une édition ultérieure et de relancer uniquement le contrôle concerné.",
        "",
        "Le nombre brut de tours ne donne pas une règle d’arrêt. OpenHands effectue davantage d’appels médians dans les quatre groupes. "
        "Ces groupes sont constitués après observation du résultat. Un indice de test ne prouve ni son exécution complète, ni sa couverture, ni son succès.",
        "",
        "Le [contrôle de fin d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/critic_mixin.py#L76-L137) "
        "peut proposer une reprise bornée. Sa présence dans le code ne démontre pas son activation lors des essais du Hub.",
        "",
        "[Source et limites des compteurs](peer_phases.md) · [Données](peer_phases.csv) · [Calcul](view162.py)",
    ]
    return "\n".join(lines) + "\n"

"""Post-hoc check on common tasks with all three grades, never an official leaderboard."""
import csv
from collections import Counter
from fractions import Fraction

from random20 import draw, results
from twelve.leaderboard import DISPLAY


def common(first, second, suite):
    def graded(rows):
        selected = [r for r in rows if r["benchmark"] == suite and r["status"] in {"pass", "fail"}]
        if any(r["attempt"] not in {"1", "2", "3"} for r in selected):
            raise ValueError("Wrong attempt")
        keys = {(r["task"], r["attempt"]): r["status"] for r in selected}
        if len(keys) != len(selected):
            raise ValueError("Duplicate trial")
        return {t for t,n in Counter(t for t,_ in keys).items() if n == 3}
    return graded(first) & graded(second)


def rates(first, second, suite):
    tasks = common(first, second, suite)
    if not tasks:
        return tasks, {}
    with (results.HERE.parent / f"qwen-{suite}.csv").open() as f:
        controls = [r for r in csv.DictReader(f) if r["task"] in tasks]
    if len(controls) != len(tasks) or {r["task"] for r in controls} != tasks:
        raise ValueError("Missing controls")
    total = 3*len(tasks)
    scores = {h: Fraction(sum(int(r[h]) for r in controls), total) for h in DISPLAY}
    for label, side in (("before", first), ("after", second)):
        scores[label] = Fraction(sum(r["status"] == "pass" for r in side
                                     if r["benchmark"] == suite and r["task"] in tasks), total)
    return tasks, scores


def describe(scores, label):
    # Insert each Bird snapshot separately, without rounding or tie-breaking.
    score = scores[label]
    rank = 1 + sum(scores[h] > score for h in DISPLAY)
    sign = "=" if any(scores[h] == score for h in DISPLAY) else ""
    return f"{pct(score)} · {sign}{rank}/{len(DISPLAY)+1}"


def pct(score):
    return f"{100*float(score):.2f} %".replace(".", ",")


def report():
    history = [s for s,_ in results.entries()]
    if len(history) < 2:
        return []
    before, after = history[-2:]
    first, second = [results.read(results.HERE/f"trials{s}.csv") for s in (before,after)]
    results.reference()
    out = ["### Tâches avec trois verdicts dans chaque version", "",
           "Ce contrôle a posteriori exclut toute tâche incomplète d’un côté ou de l’autre. "
           "Les 25 références sont recalculées sur cette même intersection. "
           "Les incidents peuvent modifier la composition du groupe. Ce sous-ensemble ne remplace ni le tirage enregistré ni le classement officiel.", "",
           f"| Banc | Tâches communes | Bird {before} | Bird {after} | Évolution | Meilleure référence |",
           "|---|---:|---:|---:|---:|---|"]
    def line(name, n, size, values):
        high = max(values[h] for h in DISPLAY)
        names = ", ".join(sorted(DISPLAY[h] for h in DISPLAY if values[h] == high))
        movement = f"{float((values['after'] - values['before']) * 100):+.2f}".replace(".", ",")
        out.append(f"| {name} | {n}/{size} · {pct(Fraction(n,size))} | {describe(values,'before')} | "
                   f"{describe(values,'after')} | {movement} pts | {names} · {pct(high)} |")
    groups = []
    covered = 0
    for suite, (size, _) in draw.SIZES.items():
        tasks, scores = rates(first, second, suite)
        if scores:
            line(suite, len(tasks), size, scores)
            covered += len(tasks)
            groups.append(scores)
    if len(groups) == len(draw.SIZES):
        macro = {h: sum(group[h] for group in groups)/len(groups) for h in groups[0]}
        line("Macro", covered, sum(size for size,_ in draw.SIZES.values()), macro)
    return out + [""] if groups else []


def brief(en):
    keys = [s for s, _ in results.entries()]
    if len(keys) < 2:
        return []
    a,b = keys[-2:]
    first, second = [results.read(results.HERE/f"trials{s}.csv") for s in (a,b)]
    data = [rates(first, second, suite) for suite in draw.SIZES]
    if any(not tasks for tasks,_ in data):
        return []
    n = sum(len(tasks) for tasks,_ in data)
    macro = {key: sum(values[key] for _,values in data)/len(data) for key in data[0][1]}
    lead = max(macro[key] for key in DISPLAY)
    leaders = ", ".join(sorted(DISPLAY[h] for h in DISPLAY if macro[h] == lead))
    evolution = describe(macro,"before")+" → "+describe(macro,"after")
    if en:
        return [f"On the {n} tasks with all three grades for both versions, the two-suite mean for Bird {a} → {b} is "
                + evolution.replace(",", ".") + f". Best reference on these tasks · {leaders} {pct(lead).replace(',', '.')}. "
                "Incomplete tasks are excluded from this diagnostic only.", ""]
    return [f"Sur les {n} tâches avec trois verdicts par version, la moyenne des deux bancs de Bird {a} à {b} "
            f"passe de {evolution.split(' → ')[0]} à {evolution.split(' → ')[1]}. Meilleure référence sur ces tâches · "
            f"{leaders} {pct(lead)}. Seul ce diagnostic écarte les tâches incomplètes.", ""]

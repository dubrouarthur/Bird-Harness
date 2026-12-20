"""Three-trial repeatability and paired uncertainty on the common graded tasks.

See hlb/scoring.py at the Space revision pinned in hub_protocol.py. This local
diagnostic specializes the estimators to exactly three trials and a single setup.
"""
import csv
from decimal import Decimal
from fractions import Fraction
import random
from statistics import quantiles

from random20 import complete, diagnostics, draw, hub_protocol, results
from twelve.leaderboard import DISPLAY

METRICS = ("3 sur 3", "Essai moyen", "Au moins 1 sur 3")
SAMPLES = 2000
SEED = 20261020


def rates(counts):
    counts = tuple(counts)
    if not counts or any(type(n) is not int or not 0 <= n <= 3 for n in counts):
        raise ValueError("Expected successes out of exactly three grades")
    n = len(counts)
    return (Fraction(counts.count(3), n), Fraction(sum(counts), 3*n),
            Fraction(n-counts.count(0), n))


def assemble(first, second):
    """Align by task, independently of the order of the public or local rows."""
    both = {}
    for suite in draw.SIZES:
        names = sorted(complete.common(first, second, suite))
        if not names:
            return {}
        with (results.HERE.parent / f"qwen-{suite}.csv").open(encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["task"] in names]
        if sorted(r["task"] for r in rows) != names:
            raise ValueError("Expected one reference row per paired task")
        controls = {r["task"]: r for r in rows}
        if any(row[h] not in ("0", "1", "2", "3") for row in rows for h in DISPLAY):
            raise ValueError("Unknown reference score")
        frame = {h: tuple(int(controls[t][h]) for t in names) for h in DISPLAY}
        for which, records in (("before", first), ("after", second)):
            frame[which] = tuple(sum(r["status"] == "pass" for r in records
                                     if r["benchmark"] == suite and r["task"] == t) for t in names)
        both[suite] = (names, frame)
    return both


def aggregate(both):
    """Equal weight per suite. Never use a pooled total as the macro estimate."""
    if set(both) != set(draw.SIZES):
        raise ValueError("Both suites required")
    groups = {suite: {k: rates(counts) for k, counts in frame.items()}
              for suite, (_, frame) in both.items()}
    groups["Macro"] = {key: tuple(sum(values)/len(values) for values in
                                   zip(*(g[key] for g in groups.values()), strict=True))
                       for key in (*DISPLAY, "before", "after")}
    return groups


def paired_interval(both, baseline="before"):
    """Resample complete tasks with their three attempts intact within each suite."""
    if set(both) != set(draw.SIZES):
        raise ValueError("Both suites required")
    values = [0.0] * SAMPLES
    for suite, (names, frame) in sorted(both.items()):
        if not names or sorted(set(names)) != list(names):
            raise ValueError("Expected sorted unique tasks")
        n = len(names)
        if len(frame[baseline]) != n or len(frame["after"]) != n:
            raise ValueError("Mismatched task counts")
        gaps = [x/3 - y/3 for x, y in zip(frame["after"], frame[baseline], strict=True)]
        rng = random.Random(f"{SEED}:{suite}:{n}")
        for i in range(SAMPLES):
            values[i] += sum(rng.choices(gaps, k=n)) / n
    cuts = quantiles([round(x / len(both), 12) for x in values], n=40, method="inclusive")
    return cuts[0], cuts[-1]


def comparison():
    history = [s for s, _ in results.entries()]
    if len(history) < 2:
        return None
    a, b = history[-2:]
    sides = [results.read(results.HERE / f"trials{s}.csv") for s in (a, b)]
    both = assemble(*sides)
    if not both:
        return None
    return a, b, sides, both, aggregate(both)


def points(x, en=False):
    out = f"{float(x)*100:+.2f}"
    return out if en else out.replace(".", ",")


def brief(en, link):
    data = comparison()
    if not data:
        return []
    a, b, _, both, groups = data
    macro = groups["Macro"]
    old, new = [complete.pct(macro[key][0]) for key in ("before", "after")]
    lo, hi = paired_interval(both)
    url = f"{link}/random20/scores.md#regularite"
    shift = macro["after"][1] - macro["before"][1]
    if en:
        return [f"[Three wins out of three]({url}) · Bird {a} → {b} · {old.replace(',', '.')} → "
                f"{new.replace(',', '.')}. Mean score change {points(shift, True)} pp, paired 95% interval "
                f"[{points(lo, True)}, {points(hi, True)}] pp.", ""]
    return [f"[Trois réussites sur trois]({url}) · Bird {a} → {b} · {old} → {new}. "
            f"Le score moyen varie de {points(shift)} points, avec un intervalle à 95 % de {points(lo)} à {points(hi)} points.", ""]


def report():
    data = comparison()
    if not data:
        return []
    a, b, sides, both, groups = data
    n = sum(len(names) for names, _ in both.values())
    out = ['<a id="regularite"></a>', "", "### Régularité sur les mêmes tâches", "",
           f"Les deux versions sont comparées sur les mêmes {n} tâches, avec trois essais par tâche et par version. "
           "La première mesure exige trois réussites. La dernière compte les tâches réussies au moins une fois. "
           "Elle suppose qu’un évaluateur sache reconnaître la bonne réponse parmi les tentatives.", "",
           f"| Banc | Mesure | Bird {a} | Bird {b} | Meilleure référence locale |",
           "|---|---|---:|---:|---|"]
    for group, scores in groups.items():
        for i, label in enumerate(METRICS):
            values = {h: rates_[i] for h, rates_ in scores.items()}
            best = max(values[h] for h in DISPLAY)
            leaders = ", ".join(sorted(DISPLAY[h] for h in DISPLAY if values[h] == best))
            out.append(f"| {group} | {label} | {complete.describe(values,'before')} | "
                       f"{complete.describe(values,'after')} | {leaders} · {complete.pct(best)} |")
    for suite, (names, frame) in both.items():
        old, new = frame["before"], frame["after"]
        out += ["", f"**{suite}** · Sur {len(names)} tâches, {sum(k > 0 for k in old)} → {sum(k > 0 for k in new)} "
                f"réussies au moins une fois et {old.count(3)} → {new.count(3)} réussies trois fois. "
                f"Tâches réussies uniquement par Bird {a} · {sum(y == 0 < x for x, y in zip(old, new))}. "
                f"Uniquement par Bird {b} · {sum(x == 0 < y for x, y in zip(old, new))}."]
    macro = groups["Macro"]
    lo, hi = paired_interval(both)
    shift = macro["after"][1] - macro["before"][1]
    note = ("Cet intervalle contient zéro. Ces essais ne suffisent donc pas à départager les versions."
            if lo <= 0 <= hi else "Cet intervalle exclut zéro sur le sous-ensemble étudié.")
    leader = max(DISPLAY, key=lambda h: macro[h][1])
    lead_lo, lead_hi = paired_interval(both, leader)
    gap = macro["after"][1] - macro[leader][1]
    out += ["", f"**Évolution du score moyen** · {points(shift)} points, intervalle apparié à 95 % "
            f"de {points(lo)} à {points(hi)} points. {note}", "",
            f"**Bird {b} face à {DISPLAY[leader]}** · {points(gap)} points, intervalle apparié à 95 % "
            f"de {points(lead_lo)} à {points(lead_hi)} points. Cette référence arrive en tête sur le score moyen "
            "de cet échantillon. La comparaison est descriptive et ne corrige pas la sélection du meilleur résultat "
            "parmi 25 références.", "",
            f"[Méthode de Harness Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/"
            f"blob/{hub_protocol.REVISION}/hlb/scoring.py) · {SAMPLES} tirages avec remise par banc, "
            f"graine {SEED}. On conserve les trois tentatives de chaque tâche ensemble et on pondère les deux bancs "
            "à égalité. Les rangs bruts comptent les références strictement meilleures avant arrondi. "
            "Ils ne tiennent pas compte des groupes d’égalité statistique du classement officiel. "
            "La sélection après exclusion des incidents et les changements de contrôleur limitent l’interprétation.", "",
            "#### Ressources sur ce même sous-ensemble", "",
            "| Série | Essais | Succès | Appels | Minutes cumulées | Inférence USD | USD par succès |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    pending = {r["slot"] for build, records in zip((a, b), sides, strict=True)
               for r in diagnostics.incidents(build, records)
               if r["replaced"] == "0" and Decimal(r["reserved_usd"])}
    for build, records in zip((a, b), sides, strict=True):
        rows = [r for r in records if r["task"] in both[r["benchmark"]][0] and r["status"] in {"pass", "fail"}]
        if len(rows) != 3*n:
            raise ValueError("Resource cohort differs from the graded tasks")
        cost = sum(Decimal(r["usd"]) for r in rows)
        wins = sum(r["status"] == "pass" for r in rows)
        settled = all(r["slot"] not in pending for r in rows)
        amount = f"{cost:.5f}" if settled else "—"
        each = f"{cost/wins:.5f}" if wins and settled else "—"
        mins = sum(Decimal(r["seconds"]) for r in rows)/60
        out.append((f"| Bird {build} | {len(rows)} | {wins} | {sum(int(r['calls']) for r in rows)} | "
                    f"{mins:.1f} | {amount} | {each} |").replace(".", ","))
    return out + ["", "Ces totaux incluent les échecs notés. Ils excluent les incidents et l’hébergement. Une réserve ouverte sur un essai retenu masque les coûts des deux versions. "
                  "Le prix par succès divise le coût d’inférence total par le nombre de réussites. "
                  "La durée cumulée ne mesure pas le temps d’attente d’un utilisateur. "
                  "Les différences de fournisseur et de mesure ne permettent pas de classer les coûts face aux références.", ""]

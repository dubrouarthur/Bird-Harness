"""Descriptive within-task contrasts from pinned public action counts. No model content."""
from collections import defaultdict
from statistics import mean, median

try:
    from .causes114 import actions, failure
    from . import paired88 as p
except ImportError:
    from causes114 import actions, failure
    import paired88 as p


def matched():
    groups = defaultdict(list)
    first_after, passed = 0, 0
    for r in actions():
        groups[r["harness"], r["task"]].append(r)
        if r["verdict"] == "pass":
            passed += 1
            if (0 < int(r["first_edit"]) < int(r["first_suite"])
                    and 0 < int(r["last_edit"]) < int(r["last_suite"])):
                first_after += 1
    diffs = defaultdict(list)
    for group in groups.values():
        p.require(len(group) == 3, "missing attempt")
        good = [r for r in group if r["verdict"] == "pass"]
        bad = [r for r in group if r["verdict"] == "fail"]
        if good and bad:
            for k in ("suite", "calls", "review", "edit"):
                diffs[k].append(mean(int(r[k]) for r in good) - mean(int(r[k]) for r in bad))
    return first_after, passed, diffs


def report():
    n, m, diffs = matched()
    lines = ["## Retester le comportement pendant les modifications", "",
             f"Sur les {m} trajectoires publiques réussies, {n} présentent une première suite repérée après "
             "la première édition et une suite après la dernière édition. Une comparaison exigeant une mesure "
             "avant écriture ne couvre donc pas tous ces parcours.", "",
             "Pour chaque couple harnais et tâche ayant à la fois des réussites et des échecs parmi ses trois "
             "essais, on soustrait la moyenne des échecs de celle des réussites. Chaque couple a le même poids.", "",
             "| Mesure | Plus lors des réussites | Égalité | Moins | Écart médian | Écart moyen |",
             "|---|---:|---:|---:|---:|---:|"]
    for k, label in (("suite", "Tours avec signature de test"), ("calls", "Appels"),
                     ("review", "Tours de revue"), ("edit", "Tours avec édition")):
        d = diffs[k]
        lines.append(f"| {label} | {sum(x>0 for x in d)}/{len(d)} | {d.count(0)} | "
                     f"{sum(x<0 for x in d)} | {median(d):+.1f} | {mean(d):+.1f} |")
    lines += ["", "Les catégories sont des indices lexicaux. Elles ne prouvent ni l’exécution ni la couverture "
              "d’un cas distinct. Les valeurs extrêmes modifient la moyenne. Plusieurs catégories ont été examinées "
              "après observation des résultats. Aucune conclusion causale.", "",
              "## Premiers essais par tâche", "",
              "Chaque cellule indique les nouveaux tests réussis, les anciens tests préservés et le verdict. "
              "La note porte sur la tâche entière. Les tirets indiquent l’absence de verdict. "
              "H115 vise trois cas de développement sélectionnés sur les échecs de H114.", "",
              "| Tâche | " + " | ".join(f"H{v}" for v in p.RECENT) + " | Réussites publiques au même essai |",
              "|---|" + "---|" * len(p.RECENT) + "---:|"]
    data = p.experiments()
    for i, t in sorted(p.PLAN.items()):
        if t["benchmark"] != "deep-swe" or t["attempt"] != "1":
            continue
        cells = [t["task"]]
        for v in p.RECENT:
            r = data.get(v, {}).get(i)
            cells.append("—" if not r else f"{r['f2p_passed']}/{r['f2p_total']} · "
                         f"{r['p2p_passed']}/{r['p2p_total']} · {failure(r)}")
        cells.append(f"{sum(ref[i] for ref in p.REFERENCE.values())}/{len(p.REFERENCE)}")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())

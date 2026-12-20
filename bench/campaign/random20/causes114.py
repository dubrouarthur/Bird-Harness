"""Reproduce the fixed diagnostic and separately show newly graded DeepSWE runs."""
from collections import Counter
import statistics

try:
    from . import paired88 as p
except ImportError:
    import paired88 as p

FIXED = (4, 7, 9, 10, 14, 15, 17, 19)
PROFILE_SHA = "dfadaa03b23cdacaacec4c5b5cab9163eead234f67d9a9cbe556e930044c2ff5"


def actions():
    """Only public tool categories. Indices use turns with tool calls, not API calls."""
    data = p.pinned("action-profile.csv", PROFILE_SHA)
    tasks = {(r["task"], r["attempt"]): i for i, r in p.PLAN.items() if r["benchmark"] == "deep-swe"}
    names = {"claude-code", "deepseek-harness", "mini-swe-agent", "openhands-sdk", "oppi"}
    expected = {(h, i) for h in names for i in tasks.values()}
    for row in data:
        i = tasks[row["task"], row["attempt"]]
        h = row["harness"]
        p.require((h, i) in expected and row["status"] == "ok", "duplicate or missing profile")
        expected.remove((h, i))
        p.require(row["verdict"] == ("pass" if p.REFERENCE[h][i] else "fail"), "verdict")
        for k in ("first_suite", "last_suite", "last_edit", "last_commit", "last_review"):
            p.require(0 <= int(row[k]) <= int(row["turns"]), "turn index")
    p.require(not expected and len(data) == 165, "panel")
    return data


def aggregate(rows):
    return (
        len(rows),
        sum(0 < 2 * int(r["first_suite"]) <= int(r["turns"]) for r in rows),
        sum(0 < int(r["last_edit"]) <= int(r["last_suite"]) for r in rows),
        sum(0 < int(r["last_edit"]) <= int(r["last_review"]) for r in rows),
        sum(0 < int(r["last_edit"]) <= int(r["last_commit"]) for r in rows),
        statistics.median(int(r["calls"]) for r in rows),
    )


def failure(r):
    if r["reward"]:
        return "résolu"
    if not r["patch"]:
        return "diff vide"
    if r["dirty"]:
        return "modifications hors commit"
    if r["p2p_passed"] < r["p2p_total"]:
        return "régression observée"
    if r["f2p_passed"] < r["f2p_total"]:
        return "nouveaux tests incomplets"
    return "à examiner"


def show():
    all_runs = p.experiments()
    rows = [all_runs[107][s] for s in FIXED]
    clean = [r for r in rows if failure(r) == "nouveaux tests incomplets"]
    lines = ["## Échecs et observations sur les huit essais fixes de H107", ""]
    for label, count in Counter(map(failure, rows)).items():
        lines.append(f"* {label.capitalize()} · {count}/{len(rows)}")
    lines += ["", f"Sur les {len(clean)} échecs avec diff propre et tests existants préservés, "
              f"{sum(r['p2p_passed'] for r in clean)} tests existants réussissent. "
              f"{sum(r['f2p_total']-r['f2p_passed'] for r in clean)} nouveaux tests échouent sur "
              f"{sum(r['f2p_total'] for r in clean)}.", "",
              "| Verdict public | Trajectoires | Test en première moitié | Test final | Revue finale | Commit final | Appels médians |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    data = actions()
    for verdict, label in (("pass", "Réussite"), ("fail", "Échec")):
        stats = aggregate([r for r in data if r["verdict"] == verdict])
        lines.append(f"| {label} | " + " | ".join(f"{n:g}" for n in stats) + " |")
    lines += ["", "## Reprises diagnostiques sur eicrud, emplacement 52", "",
              "| Version | Nouveaux | Existants | Diff en octets | Appels | Inférence USD | Verdict |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for v, runs in sorted(all_runs.items()):
        if 52 not in runs:
            continue
        r = runs[52]
        lines.append(f"| H{v} | {r['f2p_passed']}/{r['f2p_total']} | {r['p2p_passed']}/{r['p2p_total']} | "
                     f"{r['patch']} | {r['calls']} | {r['nano']/1e9:.5f} | {failure(r)} |")
    slots = [i for i, task in p.PLAN.items() if task["attempt"] == "1" and task["benchmark"] == "deep-swe"]
    panel = all_runs.get(114, {})
    graded = [s for s in slots if s in panel]
    lines += ["", "## H114 expérimentale, premiers essais", "",
              f"{len(graded)}/{len(slots)} verdicts enregistrés sur le tirage de {len(slots)}/108 tâches. "
              "Les essais absents sont sans verdict dans ce relevé. Les reprises 52 sont exclues."]
    if graded:
        lines += ["", "| Tâche | Nouveaux | Existants | Appels | Verdict |", "|---|---:|---:|---:|---|"]
        for s in graded:
            r = panel[s]
            lines.append(f"| {r['task']} | {r['f2p_passed']}/{r['f2p_total']} | "
                         f"{r['p2p_passed']}/{r['p2p_total']} | {r['calls']} | {failure(r)} |")
        wins = sum(panel[s]["reward"] for s in graded)
        counts = [sum(ref[i] for i in graded) for ref in p.REFERENCE.values()]
        lines += ["", f"H114 résout {wins}/{len(graded)}. Meilleure référence sur ces mêmes essais "
                  f"{max(counts)}/{len(graded)}. Rang local {1+sum(n>wins for n in counts)}/26 "
                  f"avec {counts.count(wins)} autre(s) harnais à égalité."]
    return "\n".join(lines)


if __name__ == "__main__":
    print(show())

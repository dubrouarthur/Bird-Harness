"""Audit missing patches separately from incomplete changes. Public receipts only."""
from statistics import median

try:
    from . import phases100 as phases
except ImportError:
    import phases100 as phases

p = phases.p


def stats(rows):
    if any(r["benchmark"] != "deep-swe" for r in rows):
        raise ValueError("DeepSWE receipts only")
    empty = [r for r in rows if not r["patch"]]
    dirty = sum(r.get("dirty") is True for r in empty)
    clean = sum(r.get("dirty") is False for r in empty)
    return dict(
        trials=len(rows), tasks=len({r["task"] for r in rows}),
        solved=sum(r["reward"] for r in rows), calls=sum(r["calls"] for r in rows),
        empty=len(empty), dirty=dirty, clean=clean, unknown=len(empty)-dirty-clean,
        empty_calls=sum(r["calls"] for r in empty),
        any_new=sum(r["f2p_passed"] > 0 for r in rows),
        regressions=sum(r["p2p_passed"] < r["p2p_total"] for r in rows),
    )


def compare():
    arms = {**p.group(p.read())[0], **p.experiments()}
    rows = [r for data in arms.values() for r in data.values() if r["benchmark"] == "deep-swe"]
    reference = [r for r in rows if r["v"] <= 102]
    trials = [r for r in rows if r["v"] in (105, 106, 107, 108, 109) and r["slot"] in (15, 17, 19)]
    return stats(reference), sorted(trials, key=lambda x: (x['slot'], x['v']))


def leaders(slot):
    group = [r for r in phases.read() if int(r["slot"]) == slot and r["verdict"] == "pass"]
    def describe(k):
        series = [int(r[k]) for r in group]
        return min(series), median(series), max(series)
    return len(group), {key: describe(key) for key in ("go_run", "go_test", "calls", "edits", "tests")}


def render():
    before, trials = compare()
    lines = [
        "| Tâche | Bird | Appels | Diff en octets | Nouveaux tests | Tests existants | Inférence USD | Verdict | Autres harnais ayant réussi |",
        "|---|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    for row in trials:
        slot, version = row["slot"], row["v"]
        controls = [ref[slot] for ref in p.REFERENCE.values()]
        task = {15: "FastAPI · signalement des dépréciations", 17: "Python · portée des données", 19: "Go · export du graphe"}[slot]
        url = "https://github.com/dubrouarthur/Bird-Harness/tree/" + row["revision"]
        columns = [task, f"[{version}]({url})", row["calls"], row["patch"],
                   f'{row["f2p_passed"]}/{row["f2p_total"]}', f'{row["p2p_passed"]}/{row["p2p_total"]}',
                   f'{row["nano"]/1e9:.6f}'.replace(".", ","), "Réussi" if row["reward"] else "Échec",
                   f"{sum(controls)}/{len(controls)}"]
        lines.append("| " + " | ".join(map(str, columns)) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(compare()[0])
    print(render())
    for slot in (17, 19):
        print(slot, leaders(slot))

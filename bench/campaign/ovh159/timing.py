"""Public timing sensitivity and content-free counters for completed Bird sessions."""

import re
from statistics import median

from ovh159.public_replay import HARNESSES, panel
from random20.paired88 import require


def public():
    rows = panel()
    labels = dict(zip(HARNESSES, ("OpenHands SDK", "mini-swe-agent"), strict=True))
    lines = [
        "| Harnais | Verdict | Essais | Premier tour avec édition, médiane | Après 20 | Après 40 | Après 60 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for h in HARNESSES:
        for outcome in (1, 0):
            cohort = [r for r in rows if r["harness"] == h and r["passed"] == outcome]
            require(
                all(0 < r["first_edit"] <= r["turns"] for r in cohort),
                "unobserved edit",
            )
            starts = [r["first_edit"] for r in cohort]
            late = " | ".join(str(sum(i > n for i in starts)) for n in (20, 40, 60))
            mid = f"{median(starts):g}".replace(".", ",")
            lines.append(
                f"| {labels[h]} | {'Succès' if outcome else 'Échec'} | {len(starts)} | {mid} | {late} |"
            )
    return "\n".join(lines)


def decode(line, receipt):
    """Diagnostic only. A missing sequence cannot change an independent grade."""
    require(receipt["v"] == 159, "foreign trial")
    head, slot, seq = line.split()
    require(head == "flow159" and str(receipt["slot"]) == slot, "wrong flow")
    require(
        len(seq) <= 3000
        and re.fullmatch(
            r"(?:-|[dbfreutxwapcoFREUTXWAPCO]+)(?:\.(?:-|[dbfreutxwapcoFREUTXWAPCO]+))*",
            seq,
        ),
        "unknown action category",
    )
    groups = seq.split(".")
    require(len(groups) == receipt["calls"], "missing requests")

    def first(symbols):
        return next(
            (
                i
                for i, group in enumerate(groups, 1)
                if set(group).intersection(symbols)
            ),
            None,
        )

    return {
        "first_saved_edit": first("AW"),
        "first_other_revision": first("XETU"),
        "first_native_commit": first("cC"),
        "refused": seq.count("d"),
        "rejected": seq.count("b"),
        "no_action": groups.count("-"),
        "tool_error": seq.lower().count("f"),
        "read_only": sum(set(g.lower()) <= {"r", "p"} for g in groups),
    }


def within_task():
    """Equal task weight. Compare only trials of the same harness on the same task."""
    from statistics import mean

    rows = panel()
    lines = [
        "## À tâche identique, quel rythme distingue les réussites des échecs ?",
        "",
        (
            "Pour chaque harnais, on garde les tâches qui ont au moins un succès et un échec "
            "parmi les trois tentatives. On calcule les deux moyennes au sein de chaque tâche, "
            "puis la moyenne sur les tâches avec le même poids pour chacune. "
            "Les colonnes indiquent le rang moyen du premier tour observé pour chaque action."
        ),
        "",
        "| Harnais | Tâches mixtes | Action | Succès | Échec | Plus tôt en cas de succès |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for harness, label in zip(
        HARNESSES, ("OpenHands SDK", "mini-swe-agent"), strict=True
    ):
        cohort = [r for r in rows if r["harness"] == harness]
        groups = {}
        for r in cohort:
            groups.setdefault(r["slot"], []).append(r)
        require(
            len(groups) == 11
            and all(
                len(g) == 3 and {t["attempt"] for t in g} == {1, 2, 3}
                for g in groups.values()
            ),
            "public attempt mismatch",
        )
        mixed = [g for g in groups.values() if {r["passed"] for r in g} == {0, 1}]
        for field, event in (
            ("first_edit", "Édition"),
            ("first_suite", "Test sans édition simultanée"),
        ):
            require(
                all(0 < r[field] <= r["turns"] for g in mixed for r in g),
                "missing timing",
            )
            values = [
                [mean(t[field] for t in g if t["passed"] == status) for g in mixed]
                for status in (1, 0)
            ]
            earlier = sum(a < b for a, b in zip(*values, strict=True))
            wins, losses = [f"{mean(times):.2f}".replace(".", ",") for times in values]
            n = len(mixed)
            lines.append(
                f"| {label} | {n} | {event} | {wins} | {losses} | {earlier}/{n} |"
            )
    lines += [
        "",
        (
            "Le premier test repéré arrive en moyenne plus tard dans les réussites d’OpenHands "
            "et plus tôt dans celles de mini-swe-agent. Les séries portent sur des tâches en partie "
            "différentes. Elles ne permettent ni de fixer un délai universel ni de déduire qu’un test "
            "précoce cause un succès. La détection repose sur les catégories d’outils et de commandes "
            "du [relevé public](../random20/events121.py)."
        ),
    ]
    return "\n".join(lines)

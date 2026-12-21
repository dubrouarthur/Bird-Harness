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

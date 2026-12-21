"""Render local DeepSWE first-attempt totals from already collected H159 grades."""

import re
from decimal import Decimal

from random20 import paired88 as p

BIRD = (159, 147, 117)
PEERS = {"openhands-sdk": "OpenHands SDK", "mini-swe-agent": "mini-swe-agent"}
DRAW = {
    i
    for i, task in p.PLAN.items()
    if task["benchmark"] == "deep-swe" and task["attempt"] == "1"
}


def _matched(rows):
    data = p.experiments()
    data[159] = {}
    revision = None
    for r in rows:
        p.require(
            type(r) is dict
            and r.get("v") == 159
            and r.get("slot") in DRAW
            and r.get("attempt") == "1"
            and type(r.get("reward")) is int,
            "expected a graded H159 first attempt",
        )
        sha = r.get("revision")
        p.require(
            type(sha) is str
            and re.fullmatch("[0-9a-f]{40}", sha)
            and sha == p.PILOTS.get(159, sha)
            and revision in (None, sha)
            and all(v == 159 or other != sha for v, other in p.PILOTS.items()),
            "mixed or historic revision",
        )
        revision = sha
        p.require(r["slot"] not in data[159], "duplicate H159 grade")
        p.group([r], versions={159: sha}, matched=False)
        data[159][r["slot"]] = r
    for v in BIRD:
        for i in DRAW.intersection(data[v]):
            r = data[v][i]
            p.require(
                r.get("local_loopback") is True
                and r.get("host_pin_expanded") is (i == 12),
                "network",
            )
            p.require(
                all(r[k] == data[119][i][k] for k in ("f2p_total", "p2p_total")),
                "different verifier",
            )
    panel = DRAW.intersection(data[117], data[147])
    shared = panel.intersection(data[159])
    p.require(
        len(p.REFERENCE) == 25
        and PEERS.keys() <= p.REFERENCE.keys()
        and all(
            shared <= ref.keys() and shared <= p.PUBLIC_METERS[h].keys()
            for h, ref in p.REFERENCE.items()
        ),
        "incomplete public controls",
    )
    return data, shared, len(panel)


def render(rows, en=True):
    """Compare one Bird revision at a time with 25 controls on identical tasks."""
    data, shared, panel_size = _matched(rows)
    n, total = len(shared), p.SUITES["deep-swe"][1]
    ranked = n == panel_size and n >= 10
    count = len(data[159])
    lines = [
        f"**DeepSWE 1.1 · Qwen4-35B-A3B · {'high effort' if en else 'effort élevé'}**",
        "",
        (
            f"H159 verdicts on {count}/{len(DRAW)} drawn tasks. Shared first attempts on {n}/{total} tasks."
            if en
            else f"H159 a reçu {count}/{len(DRAW)} verdicts sur le tirage. Premiers essais communs sur {n}/{total} tâches."
        ),
    ]
    if not n:
        return (
            "\n".join(
                lines + ["No comparison yet." if en else "Comparaison en attente."]
            )
            + "\n"
        )
    scores = {h: sum(ref[i] for i in shared) for h, ref in p.REFERENCE.items()}
    birds = {v: sum(data[v][i]["reward"] for i in shared) for v in BIRD}
    lines += [
        "",
        (
            "| Harness | Solved | Model calls | Inference USD |"
            if en
            else "| Harnais | Résolues | Appels modèle | Inférence USD |"
        )
        + ((" Local rank |" if en else " Rang local |") if ranked else ""),
        "|---|---:|---:|---:|" + ("---:|" if ranked else ""),
    ]

    def add(label, wins, meters, peers):
        calls, prices = zip(*meters)
        line = f"| {label} | {wins}/{n} | {sum(calls)} | {sum(prices):.6f} |"
        if ranked:
            rank = 1 + sum(value > wins for value in peers)
            line += f" {'=' if wins in peers else ''}{rank}/26 |"
        lines.append(line)

    for v in BIRD:
        arm = data[v]
        add(
            f"H{v}",
            birds[v],
            [(arm[i]["calls"], Decimal(arm[i]["nano"]) / 10**9) for i in shared],
            list(scores.values()),
        )
    for h, name in PEERS.items():
        add(
            name,
            scores[h],
            [p.PUBLIC_METERS[h][i] for i in shared],
            [value for other, value in scores.items() if other != h] + [birds[159]],
        )
    lines += [
        "",
        (
            "Totals exclude hosting and unpaired trials. Bird used Pearl Research. "
            "FP8 parity is unconfirmed. Outside the official leaderboard."
            if en
            else "Les totaux excluent l’hébergement et les essais sans paire. Bird utilise Pearl Research. "
            "La parité FP8 reste à confirmer. Hors classement officiel."
        ),
    ]
    if ranked:
        lines.append(
            "Descriptive ranks by tasks solved, each Bird version against 25 controls. "
            "Public rows face H159. = marks a tie."
            if en
            else "Rangs descriptifs par nombre de tâches résolues, chaque version de Bird face à 25 références. "
            "Les lignes publiques incluent H159. = indique une égalité."
        )
    return "\n".join(lines) + "\n"

"""One row per revision and benchmark. Keep the denominator visible in each row."""

from html import escape

from random20 import delivery145, ledger144
from random20 import paired88 as p


def common(arms, suite):
    first = {
        s for s, t in p.PLAN.items() if t["benchmark"] == suite and t["attempt"] == "1"
    }
    for v in sorted(arms):
        if v <= 117:
            continue
        ids = sorted(first & arms[v].keys() & arms[117].keys())
        if not ids:
            continue
        for s in ids:
            for n in (117, v):
                r = arms[n][s]
                p.require(
                    r["slot"] == s
                    and r["v"] == n
                    and r["revision"] == p.PILOTS[n]
                    and all(
                        r[k] == p.PLAN[s][k] for k in ("attempt", "task", "benchmark")
                    )
                    and type(r["reward"]) is int
                    and r["reward"] in (0, 1),
                    "ungraded or mismatched pair",
                )
            if suite == "deep-swe":
                p.require(
                    all(
                        arms[117][s][k] == arms[v][s][k]
                        for k in ("f2p_total", "p2p_total")
                    ),
                    "different suite",
                )
        base, cand = [sum(arms[n][s]["reward"] for s in ids) for n in (117, v)]
        scores = [sum(t[s] for s in ids) for t in p.REFERENCE.values()]
        p.require(len(scores) == 25, "missing reference")
        rank = 1 + sum(value > cand for value in scores)
        yield (
            v,
            len(ids),
            base,
            cand,
            max(scores),
            ("=" if cand in scores else "") + str(rank),
        )


def render(en):
    tr = lambda a, b: a if en else b
    arms = p.experiments()
    blocks = [
        ("DeepSWE 1.1", list(common(arms, "deep-swe"))),
        ("Terminal-Bench 2.1", list(common(arms, "terminal-bench-2.1"))),
    ]
    height = 395 + sum(61 + 42 * len(rows) for _, rows in blocks)
    title = tr("Bird vs H117 on shared tasks", "Bird et H117 sur les tâches communes")
    desc = tr(
        "Local ranks against 25 public controls. The lower tables have row-specific samples.",
        "Rangs locaux face à 25 témoins publics. Les deux tableaux du bas ont un échantillon par ligne.",
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}" role="img">',
        f"<title>{title}</title><desc>{desc}</desc>",
        f'<rect width="920" height="{height}" rx="16" fill="#fafbff"/>',
        '<g font-family="system-ui, sans-serif" fill="#192946">',
    ]

    def label(x, y, t, size=15, weight=500, color="#192946"):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(t))}</text>'
        )

    label(30, 40, title, 26, 720)
    label(30, 69, desc, 15, 450, "#455474")
    blue, gray = "#1655b4", "#626e82"
    scores, best = delivery145.compare(arms)
    label(30, 106, tr("Macro score · 19 common first attempts", "Score macro · 19 premiers essais communs"), 18, 710)
    label(690, 106, tr("Local ranks / 26", "Rangs locaux / 26"), 15, 600, gray)
    def score_y(value):
        return 211 - round(104 * value)

    y_best = score_y(best)
    out.append(f'<path d="M30 {y_best}H673" stroke="#237959" stroke-width="2" stroke-dasharray="6 5"/>')
    label(690, y_best + 5, "OpenHands SDK " + delivery145.percent(best, en), 15, 700, "#237959")
    points = []
    for x, (v, record) in zip((110, 355, 595), scores.items(), strict=True):
        pos = score_y(record["macro"])
        points.append(f"{x},{pos}")
        label(x-40, pos-11, delivery145.percent(record["macro"], en), 16, 700, blue)
        label(x-58, 225, f"H{v}   ·   {record['rank']}/26", 16, 650)
    out.append(f'<polyline fill="none" stroke="{blue}" stroke-width="3" points="{" ".join(points)}"/>')
    for point in points:
        x, y = point.split(",")
        out.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{blue}"/>')
    label(690, 194, "½ DeepSWE", 14, 550, gray)
    label(690, 216, "½ Terminal-Bench", 14, 550, gray)
    out.append('<path d="M30 248H890" stroke="#dce2ee"/>')
    y = 261
    for name, rows in blocks:
        label(30, y + 22, name, 19, 710)
        for x, t, c in [
            (30, "Bird", blue),
            (122, tr("Solved", "Résolues"), blue),
            (473, "H117", gray),
            (585, tr("Best public", "Meilleur public"), gray),
            (762, tr("Bird rank", "Rang Bird"), blue),
        ]:
            label(x, y + 47, t, 14, 650, c)
        y += 61
        for v, n, b, a, best, rank in rows:
            if v == max(p.PILOTS):
                out.append(
                    f'<rect x="16" y="{y - 2}" width="888" height="40" rx="8" fill="#e9f1ff"/>'
                )
            label(30, y + 23, f"H{v}", 16, 700)
            label(122, y + 23, f"{a}/{n}", 16, 700, blue)
            for k, value, col in [(6, a, blue), (19, b, gray)]:
                for width, color in [
                    (256, "#dce2ee"),
                    (round(256 * value / n, 2), col),
                ]:
                    if width:
                        out.append(
                            f'<rect x="184" y="{y + k}" width="{width}" height="8" rx="3" fill="{color}"/>'
                        )
            label(473, y + 23, f"{b}/{n}", 16, 550, gray)
            label(585, y + 23, f"{best}/{n}", 16, 550)
            label(762, y + 23, f"{rank}/26", 16, 700, blue)
            if n < 5:
                out.append(f'<rect x="833" y="{y + 3}" width="77" height="27" rx="6" fill="#ffefcf"/>')
                label(842, y + 21, tr(f"{n} tasks", f"{n} tâches"), 13, 650, "#83470c")
            y += 42
        y += 9
    for x, color, name in [(30, blue, tr("Candidate", "Candidat")), (172, gray, "H117")]:
        out.append(f'<rect x="{x}" y="{y + 6}" width="24" height="8" rx="3" fill="{color}"/>')
        label(x + 33, y + 16, name, 14, 650, color)
    label(300, y + 16, tr("= tied on solves", "= ex æquo sur les réussites"), 14, 550)
    label(583, y + 16, tr("First graded attempts only", "Premiers essais notés uniquement"), 14, 550)
    label(
        30,
        y + 43,
        tr(
            "Qwen4-35B-A3B · high effort · local comparison only · missing grades excluded",
            "Qwen4-35B-A3B · effort élevé · comparaison locale · essais sans verdict exclus",
        ),
        14,
        450,
        gray,
    )
    totals = ledger144.audit(arms)
    n, calls = totals["graded"], totals["extra_calls"]
    price = f"{totals['extra_nano'] / 1e9:.4f}"
    label(30, y + 68, tr(
        f"H139 · {n}/20 graded · 1 interruption excluded · {calls} ungraded calls (USD {price})",
        f"H139 · {n}/20 notés · 1 interruption exclue · {calls} appels hors score ({price.replace('.', ',')} USD)",
    ), 14, 600, "#83470c")
    return "\n".join(out + ["</g></svg>", ""])

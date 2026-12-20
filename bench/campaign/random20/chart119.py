"""DeepSWE local comparison, using the intersection of first-attempt verdicts."""
from html import escape

if __package__:
    from . import paired88 as p
else:
    import paired88 as p

COLORS = {86: "#506882", 117: "#235BAB", 118: "#006958", 119: "#743C96", 120: "#984418", 124: "#A01952", 126: "#005E80"}
LABELS = {
    3: "Boa", 4: "Koota", 7: "Bandit", 9: "Clack", 10: "sqlite-utils",
    12: "eicrud", 14: "kgateway", 15: "FastAPI", 17: "python-statemachine",
    18: "ofetch", 19: "Go · graph export",
}


def _graded(runs, slot):
    # A new draw can reuse a slot number. Never mix tasks or count a pending job.
    row = runs.get(slot)
    return (isinstance(row, dict) and type(row.get("reward")) is int and row["reward"] in (0, 1)
            and all(row.get(k) == p.PLAN[slot][k] for k in ("task", "benchmark", "attempt")))


def paired(pilots):
    baseline, _ = p.group(p.read(), matched=False)
    arms = {86: baseline[86], 117: pilots.get(117, {})}
    ids = [i for i, t in sorted(p.PLAN.items()) if t["benchmark"] == "deep-swe"
           and t["attempt"] == "1" and all(_graded(runs, i) for runs in arms.values())]
    # Missing grades must not turn into zeroes or erase the existing comparison.
    # Add candidates chronologically, independent of their scores and of input order.
    for version in sorted(COLORS.keys() - arms.keys()):
        shared = [i for i in ids if _graded(pilots.get(version, {}), i)]
        if shared:
            arms[version] = pilots[version]
            ids = shared
    if len(arms) < 3:
        return [], arms
    p.require(len(p.REFERENCE) == 25, "public controls")
    for i in ids:
        p.require(len({(a[i]["f2p_total"], a[i]["p2p_total"]) for a in arms.values()}) == 1,
                  f"test population changed on slot {i}")
    return ids, arms


def picture(en, path, pilots):
    """Include a text alternative with the counts, even when images are disabled."""
    ids, arms = paired(pilots)
    if not ids:
        return []
    scores = " · ".join(f"H{v} {sum(arms[v][i]['reward'] for i in ids)}/{len(ids)}" for v in arms)
    label = "Same tasks, first attempts" if en else "Mêmes tâches, premiers essais"
    src = f"{path}/paired119-{'en' if en else 'fr'}.svg"
    return ["", f"![{label} · {scores}]({src})"]


def render(en, pilots=None):
    ids, arms = paired(p.experiments() if pilots is None else pilots)
    n = len(ids)
    if not n:
        return None
    tr = lambda a, b: a if en else b
    refs = [sum(row[i] for i in ids) for row in p.REFERENCE.values()]
    ink, grey, teal = "#122B42", "#445B70", "#006958"
    offset = 37 * (len(arms) - 3)
    # Leave room for the longest task name and the French controls heading.
    # Six versions use narrower gutters without shrinking the text.
    extra = max(0, len(arms) - 6) * 92
    right = 920 + extra
    if len(arms) >= 6:
        center, step, half = 498 + extra // 2, 92, 42
    else:
        center, step = 484, min(157, 506 // len(arms))
        half = min(55, (step - 14) // 2)
    columns = [center + (2 * i + 1 - len(arms)) * step // 2 for i in range(len(arms))]
    w, h = 948 + extra, 350 + offset + 35 * n + 21 * (3 in ids)
    title = tr("DeepSWE 1.1 · Matched local results", "DeepSWE 1.1 · Résultats locaux appariés")
    desc = tr("Same tasks, one first attempt per version. Only a complete solution earns a point.",
              "Mêmes tâches, un premier essai par version. Seule une solution complète donne un point.")
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{title}</title><desc id="description">{desc}</desc>',
        '<rect width="100%" height="100%" fill="#F7FAFC" rx="14"/>',
        f'<g font-family="system-ui, sans-serif" fill="{ink}">',
    ]

    def text(x, y, value, size=16, color=ink, bold=False, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{700 if bold else 400}" fill="{color}">{escape(str(value))}</text>')

    text(26, 37, title, 23, bold=True)
    text(right, 36, "Qwen4-35B-A3B · high", 17, grey, anchor="end")
    text(26, 66, tr(f"{n}/108 tasks · first attempts · best of 25 public controls on these tasks {max(refs)}/{n}",
                    f"{n}/108 tâches · premiers essais · meilleur des 25 témoins publics sur ces tâches {max(refs)}/{n}"), 16, grey)
    text(26, 101, "Bird", 15, grey, True)
    text(134, 101, tr("Tasks solved", "Tâches résolues"), 15, grey, True)
    for x, label in ((595, tr("Local rank", "Rang local")), (722, tr("Calls", "Appels")),
                     (right, tr("Inference USD", "Inférence USD"))):
        text(x, 101, label, 15, grey, True, "end")
    for row, v in enumerate(arms):
        color = COLORS[v]
        y = 131 + 37 * row
        runs = [arms[v][i] for i in ids]
        wins = sum(r["reward"] for r in runs)
        rank = 1 + sum(r > wins for r in refs)
        cost = sum(r["nano"] for r in runs) / 1e9
        text(26, y, f"H{v}", 18, color, True)
        svg.append(f'<rect x="134" y="{y-14}" width="238" height="15" rx="4" fill="#DCE5ED"/>')
        if wins:
            svg.append(f'<rect x="134" y="{y-14}" width="{238*wins/n:.2f}" height="15" rx="4" fill="{color}"/>')
        text(450, y, f"{wins}/{n}", 18, color, True, "end")
        text(595, y, f"{'=' if wins in refs else ''}{rank}/26", 17, anchor="end")
        text(722, y, sum(r["calls"] for r in runs), 17, anchor="end")
        text(right, y, f"{cost:.4f}".replace(".", "." if en else ","), 17, anchor="end")

    svg.append(f'<path d="M26 {225+offset}H{right+2}" stroke="#C0CDDA"/>')
    text(26, 251+offset, tr("Task", "Tâche"), 15, grey, True)
    for x, v in zip(columns, arms, strict=True):
        text(x, 251+offset, f"H{v}", 15, grey, True, "middle")
    text(right, 251+offset, tr("Public passes", "Témoins en réussite"), 15, grey, True, "end")
    for j, i in enumerate(ids):
        y = 281 + offset + j * 35
        text(26, y, LABELS[i], 16, bold=True)
        for x, v in zip(columns, arms, strict=True):
            win = arms[v][i]["reward"]
            svg.append(f'<rect x="{x-half}" y="{y-19}" width="{2*half}" height="26" rx="6" '
                       f'fill="{"#D6F1E9" if win else "#E7ECF2"}"/>')
            text(x, y, tr("Solved", "Résolue") if win else tr("Failed", "Échec"),
                 15, teal if win else grey, bool(win), "middle")
        text(right, y, f"{sum(row[i] for row in p.REFERENCE.values())}/25", anchor="end")

    y = 307 + offset + n * 35
    text(26, y, tr("Each Bird version vs. 25 controls · = denotes a tie · no official rank",
                   "Chaque version face à 25 témoins · = indique une égalité · aucun rang officiel"), 15, grey)
    text(26, y+21, tr("Bird via Pearl · Hub on a pinned FP8 endpoint · costs exclude compute and grading",
                      "Bird via Pearl · Hub sur serveur FP8 fixe · coûts hors machines et correction"), 15, grey)
    if 3 in ids:
        text(26, y+42, tr("Boa used Rust 1.91.1 for H86 and 1.92.0 in the reference image.",
                           "Boa utilisait Rust 1.91.1 sur H86 et 1.92.0 dans l’image de référence."), 15, grey)
    return "\n".join([*svg, "</g></svg>", ""])

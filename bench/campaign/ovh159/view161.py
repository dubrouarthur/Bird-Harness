"""Bilingual dashboard views of the validated DeepSeek counters. Offline snapshots only."""

from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from . import ds161, ovh161

SOURCE = Path(__file__).with_name("ovh161.csv")
BASE = "https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159"
REVISIONS = (("117", "H117"), ("159", "H159"), ("160", "H160"), ("bird-on", "H161"))
SIZE = ovh161.SIZE["git"]


def load():
    return ovh161.decode(SOURCE.read_bytes())


def complete(index):
    """The full Git comparison deliberately excludes partially graded arms."""
    points = []
    for arm, label in REVISIONS:
        row = index["git", "all", arm, ""]
        if row["graded"] != SIZE:
            raise ValueError(
                "The four-revision Git chart requires all 18 verdicts per revision"
            )
        points.append((label, row["passed"], row["calls"]))
    return points


def paired(index, panel):
    bird = index[panel, "pair", "bird-on", "mini-on"]
    mini = index[panel, "pair", "mini-on", "bird-on"]
    return bird["graded"], bird["passed"], mini["passed"]


def _paired_costs(index, suite):
    # Nanodollars per token at $0.31 / $1.25 per million input / output.
    values = []
    for arm, peer in (("bird-on", "mini-on"), ("mini-on", "bird-on")):
        row = index[suite, "pair", arm, peer]
        values.append((row["passed"], 310 * row["inputs"] + 1250 * row["outputs"]))
    return index[suite, "pair", "bird-on", "mini-on"]["graded"], values


def _deep_costs():
    trials = ds161.collect(ds161.parse(ds161.SOURCE.read_bytes()))
    pairs = [
        s
        for s in ds161.SLOTS
        if all(trials[s, a].grade is not None for a in ("bird", "mini"))
    ]
    values = []
    for arm in ("bird", "mini"):
        graded = [trials[s, arm].grade for s in pairs]
        values.append(
            (sum(r["reward"] for r in graded), sum(r["nano_est"] for r in graded))
        )
    return len(pairs), values


def _cells(en, count, values):
    if not count:
        return ["—", "—"]
    costs = [
        (Decimal(nano) / (10**9 * count)).quantize(Decimal("0.001"))
        for _, nano in values
    ]
    result = []
    for i, (passed, _) in enumerate(values):
        rate = f"{100 * passed / count:.1f}"
        rate = rate + "%" if en else rate.replace(".", ",") + " %"
        score = f"{rate} ({passed}/{count})"
        cost = f"${costs[i]}" if en else str(costs[i]).replace(".", ",") + " $"
        if passed > values[1 - i][0]:
            score = f"**{score}**"
        cost = f"***{cost}***" if costs[i] < costs[1 - i] else f"*{cost}*"
        result.append(f"{score}<br>{cost}")
    return result


def brief(en):
    index = ovh161.validate(load())
    _, passed, calls = complete(index)[-1]
    title = f"**{ovh161.MODEL}** · "
    if en:
        lead = "Matched tasks only (bird-on and mini-on). Each cell shows the success rate and estimated mean inference cost per task in USD. Bold marks the higher score and the lower cost."
        header = (
            "| Benchmark | Graded pairs / planned | Bird H161 | mini-swe-agent v2.4.6 |"
        )
        note = (
            f"Across all 18 synthetic Git tasks, Bird solved **{passed}/{SIZE}** in **{calls} model calls**. "
            "Small samples. No official rank."
        )
    else:
        lead = "Tâches communes uniquement (bird-on et mini-on). Chaque case indique le taux de réussite et le coût moyen estimé de l’inférence par tâche en USD. Le meilleur score et le coût le plus bas figurent en gras."
        header = "| Banc d’essai | Paires notées / prévues | Bird H161 | mini-swe-agent v2.4.6 |"
        note = (
            f"Sur les 18 tâches Git synthétiques, Bird en a résolu **{passed}/{SIZE}** en **{calls} appels au modèle**. "
            "Petits échantillons. Aucun rang officiel."
        )
    lines = [title + lead, "", header, "|---|:---:|:---:|:---:|"]
    for name, file, planned, (count, values) in (
        ("Git", "ovh161.md", ovh161.SIZE["git"], _paired_costs(index, "git")),
        ("Python", "ovh161.md", ovh161.SIZE["python"], _paired_costs(index, "python")),
        ("DeepSWE 1.1", "ds161.md", len(ds161.SLOTS), _deep_costs()),
    ):
        cells = _cells(en, count, values)
        lines.append(
            f"| [{name}]({BASE}/{file}) | {count}/{planned} | {cells[0]} | {cells[1]} |"
        )
    return "\n".join([*lines, "", note])


def image(en, link):
    alt = (
        "Bird revisions on the same 18 Git tasks · successes and model calls"
        if en
        else "Révisions de Bird sur les 18 mêmes tâches Git · succès et appels au modèle"
    )
    return f"![{alt}]({link}/ovh159/git161-{'en' if en else 'fr'}.svg)"


def chart(en, rows=None):
    index = ovh161.validate(load() if rows is None else rows)
    points = complete(index)
    size, bird, mini = paired(index, "git")
    maximum = ((max(calls for _, _, calls in points) + 99) // 100) * 100
    title = "Bird · 18 shared Git tasks" if en else "Bird · 18 tâches Git communes"
    subtitle = (
        "Local experiment · one trial per task"
        if en
        else "Expérience locale · un essai par tâche"
    )
    solved = "Tasks solved" if en else "Tâches résolues"
    calls = "Model calls" if en else "Appels au modèle"
    if size:
        foot = (
            f"Both graded on {size}/{SIZE} tasks"
            if en
            else f"Verdicts communs sur {size}/{SIZE} tâches"
        )
        foot += f" · H161 (bird-on) {bird}/{size} · mini-on {mini}/{size}"
    else:
        foot = (
            "Awaiting matched results for mini-on."
            if en
            else "Comparaison avec mini-on en attente."
        )
    desc = " / ".join(
        f"{label} · {score}/{SIZE} · {count} {calls.lower()}"
        for label, score, count in points
    )
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="932" height="372" viewBox="0 0 932 372" role="img" aria-labelledby="heading details">',
        f'<title id="heading">{title}</title>',
        f'<desc id="details">{escape(desc)}. {escape(foot)}</desc>',
        '<rect width="932" height="372" rx="14" fill="#f7fafc"/>',
        '<g font-family="system-ui, sans-serif" fill="#162e45" font-size="17">',
        f'<text x="32" y="41" font-weight="700" font-size="25">{title}</text>',
        f'<text x="900" y="40" text-anchor="end" font-weight="600" font-size="16">{ovh161.MODEL}</text>',
        f'<text x="32" y="69" fill="#475e70">{subtitle}</text>',
        '<path d="M32 86H900 M32 312H900" stroke="#cddbe3"/>',
        '<rect x="17" y="260" width="898" height="43" fill="#e1f1ef" rx="7"/>',
        '<text x="32" y="113" font-weight="600">Bird</text>',
        f'<text x="148" y="113" fill="#09645b" font-weight="600">{solved}</text>',
        f'<text x="529" y="113" fill="#245488" font-weight="600">{calls}</text>',
        f'<text x="829" y="113" text-anchor="end" font-size="15" fill="#475e70">0 – {maximum}</text>',
        '<path d="M499 99V294" stroke="#cddbe3"/>',
    ]
    for i, (label, score, count) in enumerate(points):
        y = 146 + i * 45
        svg.append(f'<g id="{label}" font-weight="600">')
        svg.append(f'<text x="32" y="{y + 6}">{label}</text>')
        for k in range(SIZE):
            color = "#0b796c" if k < score else "#ccdadd"
            svg.append(
                f'<rect x="{148 + 15 * k}" y="{y - 9}" width="12" height="18" rx="2" fill="{color}"/>'
            )
        svg.extend(
            [
                f'<text x="472" y="{y + 6}" text-anchor="end">{score}/{SIZE}</text>',
                f'<rect x="529" y="{y - 8}" width="300" height="16" rx="4" fill="#dce6ef"/>',
                f'<rect x="529" y="{y - 8}" width="{300 * count / maximum:.2f}" height="16" rx="4" fill="#346da6"/>',
                f'<text x="898" y="{y + 6}" text-anchor="end">{count}</text>',
                "</g>",
            ]
        )
    svg.extend(
        [f'<text x="32" y="347" font-weight="600">{escape(foot)}</text>', "</g></svg>"]
    )
    return "\n".join(svg) + "\n"

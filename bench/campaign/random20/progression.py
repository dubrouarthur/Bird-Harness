"""Offline SVG for the fixed 20-task draw. Partial waves show coverage only."""
from decimal import Context, Decimal, localcontext
from html import escape

from random20 import results
from twelve.leaderboard import DISPLAY

BENCHES = ("terminal-bench-2.1", "deep-swe", "overall")
NAMES = ("Terminal-Bench 2.1", "DeepSWE 1.1", "Macro 50/50")
TARGET = (9, 11, 20)
CENTRES = (208, 420, 632)
COLORS = ("#1e50b7", "#006e61", "#4435ac")
INK, MUTED, RULE, GOLD = "#102444", "#455d79", "#d9e3ee", "#8b4b08"
WIDTH, ROW, GROUP = 750, 88, 8


def _checked(summary):
    """Treat ungraded slots (including infrastructure errors) as missing."""
    graded, done, scores = 0, 0, []
    for key, target in zip(BENCHES, TARGET):
        r = summary[key]
        n, tasks = r["graded"], r["covered"]
        if (r["target"] != target or not 0 <= tasks <= target or not 0 <= r["wins"] <= n
                or not 3*tasks <= n <= 3*tasks + 2*(target-tasks)
                or not 0 <= r["infra"] <= 3*target-n):
            raise ValueError("Invalid trial counts")
        if key == "overall":
            if n != graded or tasks != done:
                raise ValueError("Inconsistent totals")
            expected = sum(scores)/2 if None not in scores else None
        else:
            graded += n
            done += tasks
            expected = Decimal(r["wins"])/n if n else None
        if r["rate"] != expected:
            raise ValueError("Inconsistent resolution rate")
        scores.append(expected if tasks == target else None)
    return scores


def _rank(value, ref):
    tie = "=" if value in ref.values() else ""
    return f"{tie}{1 + sum(score > value for score in ref.values())}/26"


def _adjacent(values):
    return any(a is not None and b is not None for a, b in zip(values, values[1:]))


def render(en=True):
    """Return one self-contained image. GitHub Markdown links to the detailed report."""
    with localcontext(Context(prec=28)):
        return _render(list(results.entries()), results.reference(), en)


def _render(entries, controls, en):
    def tr(english, french):
        return english if en else french

    def pct(rate):
        value = f"{100 * rate:.2f}"
        return (value if en else value.replace(".", ",")) + " %"

    if not entries or len({k for k, _ in entries}) != len(entries):
        raise ValueError("Missing or repeated version")
    labels = tr("Graded trials", "Essais notés")
    pending = tr("Pending", "En attente")
    caveat = tr("Local ranks only", "Rangs indicatifs")
    title = tr("Bird · Fixed draw of 20 tasks", "Bird · Tirage fixe de 20 tâches")
    details = [tr("Three attempts per task. 25 public references. No official rank",
                  "Trois essais par tâche. 25 références publiques. Aucun rang officiel")]
    best = []
    for key, name in zip(BENCHES, NAMES):
        ref = controls[key]
        if len(ref) != 25 or set(ref) != set(DISPLAY):
            raise ValueError("Incomplete public references")
        leader = max(ref.values())
        leaders = sorted(DISPLAY[h] for h in ref if ref[h] == leader)
        names = ", ".join(leaders)
        details.append(f"{name} · {names} · {pct(leader)}")
        if len(names) > 20:
            names = leaders[0] + f" + {len(leaders)-1}"
        best.append((names, pct(leader)))

    waves = []
    for version, summary in entries:
        scores = _checked(summary)
        cells = []
        for i, key in enumerate(BENCHES):
            score = scores[i]
            n = summary[key]["graded"]
            total = TARGET[i]*3
            value = pending if score is None else pct(score) + " · " + _rank(score, controls[key])
            details.append(f"Bird {version} · {NAMES[i]} · {labels} {n}/{total} · {value}")
            cells.append((n, total, score, value))
        waves.append((version, cells))

    svg = []

    def text(x, y, value, size=20, color=INK, weight=600, align="middle"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, color=RULE, width=1.5):
        svg.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>')

    text(22, 38, title, 26, INK, 750, "start")
    text(728, 38, "Qwen4-35B-A3B", 22, MUTED, 650, "end")
    text(22, 72, tr("3 attempts per task", "3 essais par tâche"), 20, MUTED, 500, "start")
    text(728, 72, tr("25 public references", "25 références publiques"), 20, MUTED, 500, "end")
    y = 93
    for start in range(0, len(waves), GROUP):
        group = waves[start:start+GROUP]
        line(20, y, 730, y)
        text(22, y+34, "Bird", 19, MUTED, 650, "start")
        text(22, y+78, tr("Best", "Max."), 19, GOLD, 650, "start")
        for i, x in enumerate(CENTRES):
            text(x, y+34, NAMES[i], 19, INK, 700)
            text(x, y+65, best[i][1], 21, GOLD, 750)
            text(x, y+95, best[i][0], 18, MUTED, 550)
        y += 111
        for version, cells in group:
            if version == waves[-1][0]:
                svg.append(f'<rect x="10" y="{y}" width="730" height="{ROW}" rx="10" fill="#eff5ff"/>')
            else:
                line(20, y, 730, y)
            text(58, y+52, version, 23, INK, 750)
            for i, (n, total, score, value) in enumerate(cells):
                x = CENTRES[i]
                length = 100
                svg.append(f'<rect x="{x-88}" y="{y+22}" width="{length}" height="10" rx="5" fill="#cedaeb"/>')
                if n:
                    svg.append(f'<rect x="{x-88}" y="{y+22}" width="{length*n/total:.2f}" height="10" rx="5" fill="{COLORS[i]}"/>')
                text(x+88, y+34, f"{n}/{total}", 20, COLORS[i], 700, "end")
                if score is not None:
                    text(x, y+67, value, 20, INK, 700)
                else:
                    text(x, y+67, pending, 19, MUTED, 500)
            y += ROW

        # Use the same 0–100% range in each column. Never join across a missing
        # or incomplete suite. A one-wave report has no trend line or zero dot.
        histories = [[cells[i][2] for _, cells in group] for i in range(3)]
        if any(_adjacent(v) for v in histories):
            text(58, y+35, tr("Score", "Taux"), 18, MUTED, 650)
            text(58, y+61, "0–100 %", 17, MUTED, 500)
            for i, values in enumerate(histories):
                if not _adjacent(values):
                    continue
                x = CENTRES[i]
                line(x-85, y+72, x+85, y+72)
                last = None
                for j, rate in enumerate(values):
                    if rate is None:
                        last = None
                        continue
                    a = x-85 + round(170*j/(len(values)-1))
                    b = y+72 - round(61*rate)
                    if last is not None:
                        line(*last, a, b, COLORS[i], 3)
                    svg.append(f'<circle cx="{a}" cy="{b}" r="4" fill="{COLORS[i]}"/>')
                    last = a, b
                text(x-85, y+96, group[0][0], 17, MUTED, 500, "start")
                text(x+85, y+96, group[-1][0], 17, MUTED, 500, "end")
            y += 114
        y += 10

    line(20, y, 730, y)
    text(22, y+30, tr("Bars show graded trials", "Barres · essais notés"), 19, MUTED, 550, "start")
    text(360, y+30, tr("= tie", "= ex æquo"), 19, MUTED, 500)
    text(728, y+30, caveat, 19, INK, 650, "end")
    text(22, y+59, tr("Each score and rank requires all trials in that column.",
                        "Le score et le rang exigent tous les verdicts de la colonne."), 19, MUTED, 500, "start")
    height = y+78
    head = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title details" lang="{tr("en", "fr")}">',
            f'<title id="title">{escape(title)} · Qwen4-35B-A3B</title>',
            f'<desc id="details">{escape(". ".join(details))}</desc>',
            '<rect width="100%" height="100%" rx="16" fill="white"/>',
            f'<rect x=".75" y=".75" width="{WIDTH-1.5}" height="{height-1.5}" rx="16" fill="none" stroke="{RULE}" stroke-width="1.5"/>',
            '<g font-family="system-ui, sans-serif" font-variant-numeric="tabular-nums">']
    return "\n".join([*head, *svg, "</g>", "</svg>"]) + "\n"

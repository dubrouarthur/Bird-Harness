"""Bilingual README chart. No I/O beyond the checked, offline benchmark inputs."""
from decimal import Context, localcontext
from html import escape

from trends import fixed_score

WIDTH = 720
PAGE = 468
INK, MUTED, RULE = "#102444", "#455d79", "#d9e3ee"
BLUE, GREEN, LEAD = "#194fc4", "#006e61", "#965009"


def _pages(points):
    """Keep both arms of a comparison on the same line, even in a long history."""
    groups = []
    for point in points:
        label = point["label"]
        if groups and groups[-1][-1]["label"] == label + "-ref":
            groups[-1].append(point)
        else:
            groups.append([point])
    page = []
    for group in groups:
        if len(page) + len(group) > 7:
            yield page
            page = []
        page.extend(group)
    if page:
        yield page


def _break(a, b):
    # The earlier runs did not record quantization. A new reference arm starts
    # a comparison, not a continuation from the previous experimental build.
    return b["label"].endswith("-ref") or (a["score"] is None) != (b["score"] is None)


def render(en=True):
    """Return a self-contained, scalable SVG string using the frozen controls."""
    with localcontext(Context(prec=28)):
        points = fixed_score.rows()
        data, _ = fixed_score.compare.inputs()
        panel = fixed_score.compare.numbers(data, fixed_score.TASKS)
        return _chart(points, panel, en)


def _chart(points, panel, en):
    def tr(english, french):
        return english if en else french

    def number(x):
        return f"{x:.2f}" if en else f"{x:.2f}".replace(".", ",")

    def label(point):
        name = point["label"]
        return tr("Ref. ", "Réf. ") + name[:-4] if name.endswith("-ref") else name

    def leaders(field):
        best = max(p[field] for p in panel.values())
        return best, sorted(fixed_score.compare.DISPLAY[k] for k, p in panel.items() if p[field] == best)

    def win_rank(row):
        return fixed_score._rank(row["wins"], [p["passes"] for p in panel.values()])

    best, names = leaders("relative")
    wins, winners = leaders("passes")
    if not points or len({p["label"] for p in points}) != len(points):
        raise ValueError("Missing or repeated release")
    for p in points:
        if (not 0 <= p["wins"] <= 9 or (p["score"] is None) != (not p["rank"])
                or (p["score"] is not None and not 0 <= p["score"] <= 100)):
            raise ValueError("Invalid fixed-panel measurement")

    pages = list(_pages(points))
    height = PAGE * len(pages) + 136
    title = tr("Bird on three shared tasks", "Bird sur trois tâches communes") + " · Qwen4-35B-A3B"
    missing = tr("Cost not comparable", "Coût non comparable")
    caveat = tr("Local ranks only", "Rangs indicatifs")
    detail = [tr("Three attempts per task. 25 public controls. No official rank.",
                 "Trois essais par tâche. 25 références publiques. Aucun rang officiel."),
              "70/30 · " + ", ".join(names) + " " + number(best),
              f"{wins}/9 · " + ", ".join(winners)]
    for p in points:
        score = missing if p["score"] is None else f'{number(p["score"])} ({p["rank"]})'
        detail.append(f'{label(p)} · 70/30 {score} · {p["wins"]}/9 ({win_rank(p)})')
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title details" lang="{tr("en", "fr")}">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="details">{escape(". ".join(detail))}</desc>',
        f'<rect width="100%" height="100%" rx="18" fill="#ffffff"/>',
        f'<rect x=".75" y=".75" width="{WIDTH-1.5}" height="{height-1.5}" rx="18" fill="none" stroke="{RULE}" stroke-width="1.5"/>',
        '<g font-family="system-ui, sans-serif" font-variant-numeric="tabular-nums">',
    ]

    def text(x, y, value, size=20, fill=INK, weight=600, align="middle"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{fill}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, color=RULE, width=1.5, dash=""):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        svg.append(f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}"{style}/>')

    text(24, 39, "Bird · Qwen4-35B-A3B", 27, INK, 750, "start")
    text(696, 38, "Terminal-Bench 2.1", 22, MUTED, 600, "end")
    text(24, 70, tr("3 shared tasks × 3 attempts", "3 tâches communes × 3 essais"), 20, MUTED, 500, "start")
    text(696, 70, tr("25 public controls", "25 références publiques"), 20, MUTED, 500, "end")

    for page_idx, page in enumerate(pages):
        svg.append(f'<g transform="translate(0 {88 + PAGE*page_idx})">')
        line(24, 0, 696, 0)
        step = min(170, 544 / max(len(page)-1, 1))
        xs = [round(380 + step*(i-(len(page)-1)/2)) for i in range(len(page))]
        paired = set()
        for i, (x, p) in enumerate(zip(xs, page)):
            if i+1 < len(page) and p["label"] == page[i+1]["label"] + "-ref":
                paired.update((x, xs[i+1]))
                left, right = x-43, xs[i+1]+43
                svg.append(f'<rect x="{left}" y="10" width="{right-left}" height="444" rx="12" fill="#edf5ff"/>')
            if i and _break(page[i-1], p):
                mid = (xs[i-1]+x)//2
                line(mid, 13, mid, 42, "#b1c2d7", 2)
            text(x, 36, label(p), 21, INK, 750)
        text(24, 36, "Bird", 19, MUTED, 600, "start")

        def plot(field, caption, color, top, upper, low, target, reference):
            left, right = 78, 683
            values = [p[field] for p in page]
            least = min((v for v in values if v is not None), default=low)
            low = min(low, 10 * int(least // 10) if field == "score" else least)
            ymax, ymin = top+28, top+132

            def pos(v):
                return ymin-round((ymin-ymax)*(v-low)/(upper-low))

            text(24, top, caption, 22, color, 750, "start")
            text(690, top, reference, 20, LEAD, 650, "end")
            text(58, pos(target)+6, tr("Best", "Max."), 18, LEAD, 600, "end")
            line(left, pos(target), right, pos(target), LEAD, 2, "7 6")
            line(left, ymin, right, ymin)
            text(58, ymin+6, str(int(low)), 18, MUTED, 500, "end")
            for i, (x, value) in enumerate(zip(xs, values)):
                if value is None:
                    text(x, top+89, "—", 23, MUTED, 500)
                    continue
                y = pos(value)
                if i and values[i-1] is not None and not _break(page[i-1], page[i]):
                    line(xs[i-1], pos(values[i-1]), x, y, color, 4)
            for x, p, value in zip(xs, page, values):
                if value is None:
                    continue
                y = pos(value)
                if field == "score":
                    svg.append(f'<circle cx="{x}" cy="{y}" r="7" stroke="white" stroke-width="2.5" fill="{color}"/>')
                    display = number(value)
                else:
                    svg.append(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" rx="2" fill="{color}" stroke="white" stroke-width="2"/>')
                    display = f"{value}/9"
                # A paint-order halo keeps text legible when adjacent values diverge.
                bg = "#edf5ff" if x in paired else "white"
                svg.append(f'<g paint-order="stroke" stroke="{bg}" stroke-width="4" stroke-linejoin="round">')
                text(x, y+31 if y < ymin-30 else y-18, display, 21, color, 750)
                svg.append("</g>")
            text(24, top+165, tr("Rank", "Rang"), 18, MUTED, 600, "start")
            for x, p in zip(xs, page):
                rank = (p["rank"] or "—") if field == "score" else win_rank(p)
                text(x, top+165, rank, 19, MUTED, 600)

        plot("score", tr("Simulated 70/30", "Indice simulé 70/30"), BLUE, 74, 100, 50, best,
             names[0] + (f" + {len(names)-1}" if len(names) > 1 else "") + f" · {number(best)}")
        plot("wins", tr("Passes", "Réussites"), GREEN, 282, 9, 5, wins,
             f"{len(winners)} " + tr("harnesses", "harnais") + f" · {wins}/9")
        svg.append("</g>")

    line(24, height-48, 696, height-48)
    if any(p["score"] is None for p in points):
        text(24, height-17, f"—  {missing}", 19, MUTED, 500, "start")
    text(358, height-17, tr("= tie", "= ex æquo"), 19, MUTED, 500)
    text(696, height-17, caveat, 19, INK, 650, "end")
    svg.extend(["</g>", "</svg>"])
    return "\n".join(svg) + "\n"

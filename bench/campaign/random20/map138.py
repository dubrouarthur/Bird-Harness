"""11 first attempts per row. The 25 controls are fixed for this published panel."""

from html import escape

from random20 import paired88 as p

PUBLIC = "143d3500a19e0169d37862709cda698d21b3af14de4066f1d554d3a767055599"
SLOTS = tuple(
    sorted(i for i, row in p.PLAN.items() if i <= 20 and row["benchmark"] == "deep-swe")
)
VERSIONS = (114, 119, 120)


def panel(controls, arms):
    check = p.require
    check(len(SLOTS) == 11 and len(p.REFERENCE) == 25, "fixed panel")
    peers = {name: {} for name in p.REFERENCE}
    for row in controls:
        name, i = row["harness"], int(row["slot"])
        check(name in peers and i in SLOTS and i not in peers[name], "control key")
        check(
            int(row["solved"]) == p.REFERENCE[name][i] and int(row["calls"]) > 0,
            "control result",
        )
        peers[name][i] = int(row["solved"]), int(row["calls"])
    check(all(len(data) == 11 for data in peers.values()), "incomplete controls")

    def aggregate(name, data):
        return name, tuple(data[i][0] for i in SLOTS), sum(data[i][1] for i in SLOTS)

    public = sorted(
        (aggregate(name, data) for name, data in peers.items()),
        key=lambda t: (-sum(t[1]), t[2], t[0]),
    )
    birds = []
    for version in VERSIONS:
        arm = arms[version]
        check(
            all(
                i in arm
                and arm[i]["v"] == version
                and arm[i]["attempt"] == "1"
                and arm[i]["task"] == p.PLAN[i]["task"]
                and arm[i]["benchmark"] == "deep-swe"
                and arm[i]["revision"] == p.PILOTS[version]
                and arm[i]["reward"] in (0, 1)
                and arm[i]["local_loopback"] is True
                for i in SLOTS
            ),
            "incomplete Bird panel",
        )
        birds.append(
            aggregate(
                f"Bird H{version}",
                {i: (arm[i]["reward"], arm[i]["calls"]) for i in SLOTS},
            )
        )
    return birds, public


def render(en):
    birds, public = panel(p.pinned("public110.csv", PUBLIC), p.experiments())
    scores = [sum(row[1]) for row in public]
    peak = max(row[2] for row in birds + public)
    ink, quiet, teal, blue, pale = "#192943", "#52627a", "#08685f", "#244bac", "#e7ecf2"

    def tr(a, b):
        return a if en else b

    title = tr("DeepSWE 1.1 · Same 11 tasks", "DeepSWE 1.1 · Les 11 mêmes tâches")
    note = tr(
        "First attempts only. Local comparison, no official rank.",
        "Premiers essais uniquement. Comparaison locale, aucun rang officiel.",
    )
    s = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1116" viewBox="0 0 960 1116" role="img">',
        f"<title>{title}</title><desc>{note}</desc>",
        '<rect width="960" height="1116" fill="white"/>',
        '<g font-family="DejaVu Sans, sans-serif" font-size="15">',
    ]

    def label(x, y, value, size=15, color=ink, bold=False, anchor="start"):
        s.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{700 if bold else 400}">{escape(str(value))}</text>'
        )

    def box(x, y, width, height, color, radius=3):
        s.append(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}" rx="{radius}"/>'
        )

    label(23, 37, title, 26, bold=True)
    label(936, 35, "Qwen4-35B-A3B  /  " + tr("High", "Élevé"), 16, quiet, True, "end")
    label(24, 66, note, 15, quiet)
    box(693, 53, 14, 14, teal)
    label(717, 66, tr("Solved", "Résolu"), 14)
    box(810, 53, 14, 14, pale)
    label(834, 66, tr("Unsolved", "Échec"), 14)

    def header(y, title, *, rank=False):
        label(24, y, title, 14, quiet, True)
        for j, slot in enumerate(SLOTS):
            label(249 + 31 * j, y, slot, 13, quiet, True, "middle")
        label(642, y, tr("Solved", "Résolus"), 14, quiet, True, "end")
        if rank:
            label(710, y, tr("Rank", "Rang"), 14, quiet, True, "end")
        label(933, y, tr("Model calls", "Appels modèle"), 14, quiet, True, "end")

    def line(y, row, bird):
        name, grades, calls = row
        if bird:
            box(12, y - 20, 936, 30, "#f1f6ff", 5)
        label(24, y, name, 16, blue if bird else ink, bird)
        for j, grade in enumerate(grades):
            x = 239 + 31 * j
            box(x, y - 15, 20, 20, teal if grade else pale, 4)
            if grade:
                s.append(
                    f'<path d="M{x + 5} {y - 5}l3 3 7-7" fill="none" stroke="white" stroke-width="2"/>'
                )
        total = sum(grades)
        label(642, y, f"{total}/11", 15, ink, True, "end")
        if bird:
            pos = 1 + sum(n > total for n in scores)
            label(
                710,
                y,
                ("=" if total in scores else "") + str(pos),
                15,
                blue,
                True,
                "end",
            )
        box(736, y - 10, 128, 10, pale)
        box(736, y - 10, round(128 * calls / peak, 2), 10, blue if bird else "#6d829e")
        label(933, y, calls, 15, ink, bird, "end")

    header(105, tr("Bird · local rank /26", "Bird · rang local /26"), rank=True)
    for j, row in enumerate(birds):
        line(134 + 34 * j, row, True)
    header(244, tr("25 public controls", "25 témoins publics"))
    for j, row in enumerate(public):
        line(274 + 31 * j, row, False)
    box(24, 1040, 912, 1, pale)
    label(
        24,
        1067,
        tr(
            "Columns show draw slots. Each Bird version is ranked separately against the 25 controls. = denotes a tie.",
            "Colonnes du tirage. Chaque version de Bird est classée séparément face aux 25 témoins. = indique une égalité.",
        ),
        14,
        quiet,
    )
    label(
        24,
        1093,
        tr(
            "Bird via Pearl Research. Hub on a fixed FP8 endpoint. Model serving conditions may differ.",
            "Bird via Pearl Research. Hub sur serveur FP8 fixe. Les conditions d’inférence peuvent différer.",
        ),
        14,
        quiet,
    )
    return "\n".join([*s, "</g></svg>", ""])

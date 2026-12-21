"""Descriptive Qwen call counts on a selected subset, never a leaderboard."""

from html import escape

from random20 import batch146, count146, tokens146

LABELS = {
    4: "Koota",
    9: "Clack",
    10: "sqlite-utils",
    14: "kgateway",
    17: "python-statemachine",
    18: "ofetch",
}


def render(en):
    rows = tokens146.usage()
    controls = {r["slot"]: r for r in batch146.load() if r["attempt"] == 1}
    slots = sorted(count146.LOST, key=lambda s: -rows[s]["gap"])
    if set(slots) != set(controls) or any(
        controls[i]["calls"] != rows[i]["peer"]
        or not controls[i]["passed"]
        or rows[i]["bird_solved"]
        for i in slots
    ):
        raise ValueError("unmatched control")
    total = count146.totals(rows, slots)

    def tr(a, b):
        return a if en else b

    def fmt(x):
        return f"{x:,}" if en else f"{x:,}".replace(",", " ")

    title = tr("Where Bird used more calls", "Où Bird a consommé plus d’appels")
    desc = tr(
        "Six DeepSWE failures for H139 solved by OpenHands on the first attempt.",
        "Six échecs de H139 sur DeepSWE résolus par OpenHands au premier essai.",
    )
    blue, green, dim = "#1c55b5", "#127855", "#4b5c77"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="575" viewBox="0 0 920 575" role="img">',
        f"<title>{title}</title><desc>{desc}</desc>",
        '<rect width="920" height="575" rx="14" fill="#f7f9fd"/>',
        '<g font-family="system-ui,sans-serif" fill="#122849">',
    ]

    def text(x, y, value, size=15, color="#122849", weight=500):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>'
        )

    text(28, 38, title, 25, weight=720)
    text(28, 67, desc, 16, dim)
    for x, label, col in [(28, "Bird H139", blue), (300, "OpenHands SDK", green)]:
        out.append(f'<circle cx="{x + 6}" cy="101" r="6" fill="{col}"/>')
        amount = total["bird" if col == blue else "peer"]
        text(x + 21, 107, f"{label}   {fmt(amount)}", 17, col, 700)
    text(747, 107, tr("Gap", "Écart") + f"  +{total['gap']}", 17, weight=700)
    scale = 425 / max(rows[s]["bird"] for s in slots)
    for j, s in enumerate(slots):
        y = 123 + 60 * j
        r = rows[s]
        out.append(f'<path d="M28 {y}h864" stroke="#dce3ed"/>')
        text(28, y + 35, f"{s:02}", 14, dim)
        text(65, y + 35, LABELS[s], 16, weight=650)
        for k, col, amount in [(0, blue, r["bird"]), (1, green, r["peer"])]:
            w = round(amount * scale)
            out.append(
                f'<rect x="260" y="{y + 12 + k * 21}" width="{w}" height="13" rx="4" fill="{col}"/>'
            )
            text(271 + w, y + 24 + k * 21, amount, 15, col, 650)
        text(801, y + 36, "+" + str(r["gap"]), 18, weight=700)
    out.append('<path d="M28 486h864" stroke="#dce3ed"/>')
    text(
        28,
        519,
        tr(
            "Model calls · Qwen4-35B-A3B · high effort · local Bird logs vs Hub proxy",
            "Appels au modèle · Qwen4-35B-A3B · effort élevé · journaux Bird et compteur du Hub",
        ),
        15,
        dim,
    )
    text(
        28,
        548,
        tr(
            "Selection based on outcomes. The ten shared tasks include four others.",
            "Sélection selon le résultat. Les dix tâches communes comprennent quatre autres cas.",
        ),
        14,
        dim,
    )
    return "\n".join(out + ["</g></svg>", ""])

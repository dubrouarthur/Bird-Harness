"""Regenerate the DeepSWE delivery graph from scored receipts only."""
from pathlib import Path
from xml.sax.saxutils import escape

try:
    from . import audit99 as audit
except ImportError:
    import audit99 as audit

NAMES = {3: "Boa", 4: "Koota", 7: "Bandit", 9: "Clack", 10: "sqlite-utils",
         12: "Eicrud", 14: "kgateway", 15: "FastAPI", 17: "python-statemachine",
         18: "ofetch", 19: "task-graph-export"}


def render():
    dist = audit.difficulty()
    rows = audit.paired88.group(audit.paired88.read())[0][86]
    slots = sorted(audit.SLOTS, key=lambda i: sum(dist[audit.SLOTS[i]]), reverse=True)
    total = sum(rows[i]["calls"] for i in slots)
    lost = sum(rows[i]["calls"] for i in slots if not rows[i]["patch"])
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="624" viewBox="0 0 1000 624" role="img">',
        '<title>DeepSWE 1.1 · Bird 86 sur onze tâches</title>',
        '<desc>Premier essai de Bird et trois essais de chacun des vingt-cinq harnais publics. Les appels ne mesurent pas la qualité du code.</desc>',
        '<rect width="1000" height="624" fill="#fafbff" rx="14"/>',
        '<g font-family="system-ui,sans-serif" fill="#122842">',
    ]

    def text(x, y, value, size=15, color="#122842", bold=400, align="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                   f'font-weight="{bold}" fill="{color}">{escape(str(value))}</text>')

    text(32, 38, "DeepSWE 1.1    /    Où se perdent les appels de Bird ?", 24, bold=700)
    text(32, 69, f"Bird 86  ·  0/11 au premier essai  ·  {lost}/{total} appels sur des tâches sans correctif livré", 17)
    text(32, 114, "Dépôt", bold=650)
    text(234, 114, "Réussites publiques", bold=650)
    text(494, 114, "Appels de Bird", bold=650)
    text(762, 114, "État à la collecte", bold=650)
    for k, i in enumerate(slots):
        r, y = rows[i], 150 + 37*k
        good = sum(dist[audit.SLOTS[i]])
        status, color = (("Correctif reçu", "#007769") if r["patch"] else
                         ("Diff vide · modifié", "#a14b07") if r.get("dirty") else
                         ("Diff vide · propre", "#854256"))
        text(32, y, NAMES[i], bold=550)
        for x, frac, tint, value in [(234, good/75, "#4661a7", f"{good}/75"),
                                     (494, r["calls"]/1000, color, r["calls"])]:
            svg.append(f'<rect x="{x}" y="{y-11}" width="164" height="10" rx="4" fill="#e1e7f2"/>')
            svg.append(f'<rect x="{x}" y="{y-11}" width="{164*frac:.2f}" height="10" rx="4" fill="{tint}"/>')
            text(x+215, y, value, align="end")
        text(762, y, status, color=color, bold=550)
    text(32, 573, "Qwen4-35B-A3B · Effort élevé. Chaque barre bleue regroupe 25 harnais × 3 essais. Bird a un seul essai par tâche.", 14)
    text(32, 599, "Comparaison locale. Serveurs différents. Un dossier modifié peut contenir des fichiers générés. Seuls les commits comptent.", 14)
    return "\n".join([*svg, "</g></svg>", ""])


if __name__ == "__main__":
    Path(__file__).with_name("delivery99.svg").write_text(render(), encoding="utf-8")

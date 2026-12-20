"""Rebuild go102.svg from public command indicators and scored local trials."""

from pathlib import Path
from html import escape

try:
    from . import phases100 as phases
except ImportError:
    import phases100 as phases


def render():
    labels = {
        "deepseek-harness": "DeepSeek Harness",
        "claude-code": "Claude Code",
        "grok-build": "Grok Build",
        "openclaw": "OpenClaw",
        "openhands-sdk": "OpenHands SDK",
        "qwen-code": "Qwen Code",
        "zcode": "ZCode",
        "hermes": "Hermes",
        "mini-swe-agent": "mini-swe-agent",
    }
    references = [
        (
            labels[r["harness"]],
            int(r["calls"]),
            int(r["go_test"]),
            int(r["focus"]),
            r["verdict"] == "pass",
        )
        for r in phases.read()
        if r["slot"] == "19" and r["attempt"] == "1"
    ]
    local = []
    for version, by_slot in phases.p.experiments().items():
        if version < 99 or 19 not in by_slot:
            continue
        r = by_slot[19]
        tools = r["tools"]
        assert version != 99 or not tools.get("looks_test")
        local.append(
            (
                f"Bird {version}",
                r["calls"],
                tools.get("go_test", 0),
                tools.get("focused_go", 0),
                r["reward"] == 1,
            )
        )
    rows = local + references
    height = 270 + 36 * len(rows)
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="950" height="{height}" viewBox="0 0 950 {height}" role="img">',
        "<title>Export du graphe Go · appels modèle et tests détectés au premier essai</title>",
        f'<rect width="950" height="{height}" rx="14" fill="#F6F8FD"/>',
        '<g fill="#17283B" font-family="system-ui, sans-serif">',
    ]

    def text(x, y, s, size=15, weight=450, color="#17283B", anchor="start"):
        doc.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(s))}</text>'
        )

    text(28, 38, "DeepSWE  ·  Export du graphe Go", 25, 720)
    text(
        28,
        67,
        "Qwen4-35B-A3B  /  Effort élevé  /  Un essai par version  /  Comparaison locale",
        16,
    )
    for x, label in [
        (28, "Harnais"),
        (230, "Appels au modèle"),
        (610, "go test"),
        (710, "dont -run"),
        (824, "Verdict"),
    ]:
        text(x, 105, label, 15, 650)
    maxcalls = max(r[1] for r in rows)
    for index, (name, calls, tests, focus, solved) in enumerate(rows):
        local_row = index < len(local)
        y = 142 + index * 36 + (0 if local_row else 33)
        if index == len(local):
            text(
                28,
                y - 35,
                "Harnais publics  ·  sélection sur les résultats des 108 tâches",
                14,
                650,
                "#475D78",
            )
        text(28, y, name, 16, 650 if local_row else 460)
        color = "#195CCD" if local_row else "#697F98"
        doc.append(
            f'<rect x="230" y="{y-11}" width="280" height="10" rx="4" fill="#DFE5F1"/>'
        )
        doc.append(
            f'<rect x="230" y="{y-11}" width="{280*calls/maxcalls:.2f}" height="10" rx="4" fill="{color}"/>'
        )
        text(563, y, calls, 16, 600, color, "end")
        text(638, y, tests, 16, 500, anchor="middle")
        text(741, y, focus, 16, 500, anchor="middle")
        text(
            824,
            y,
            "Réussi" if solved else "Échec",
            15,
            650,
            "#11604B" if solved else "#932A15",
        )
    text(
        28,
        height - 46,
        "Commandes détectées dans les traces. Une commande peut contenir plusieurs instructions.",
        14,
        450,
        "#41556A",
    )
    text(
        28,
        height - 22,
        "Le verdict vient du vérificateur indépendant. Bird et le Hub utilisent des fournisseurs différents.",
        14,
        450,
        "#41556A",
    )
    return "\n".join(doc + ["</g></svg>", ""])


if __name__ == "__main__":
    Path(__file__).with_name("go102.svg").write_text(render(), encoding="utf-8")

"""Render the fixed DeepSWE sample against the full public reference distribution."""

import csv
from pathlib import Path

HERE = Path(__file__).parent


def render():
    with (HERE / "difficulty.csv").open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 108 or any(int(r["hub_scored"]) != 75 for r in rows):
        raise ValueError("unexpected panel")
    order = sorted(rows, key=lambda r: (int(r["hub_pass"]), r["task"]))
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="465" viewBox="0 0 1000 465" role="img" aria-labelledby="title description">',
        '<title id="title">Difficulté des 108 tâches DeepSWE sur Qwen4‑35B‑A3B</title>',
        '<desc id="description">Les 11 tâches fixes ont 52,97 % de réussite contre 51,99 % sur 108. Bird 52 obtient zéro réussite en 31 essais notés.</desc>',
        '<rect width="1000" height="465" fill="#ffffff"/>',
        '<g font-family="system-ui,Arial,sans-serif" fill="#14253d">',
        '<text x="34" y="42" font-size="24" font-weight="700">Les 11 tâches de Bird couvrent plusieurs niveaux de difficulté</text>',
        '<text x="34" y="73" font-size="16">Qwen4‑35B‑A3B  ·  25 harnais × 3 tentatives par tâche  ·  Hub v0.1.20</text>',
    ]
    for i, (color, name) in enumerate(
        [
            ("#2459ce", "11 tâches fixes"),
            ("#b9470a", "dont 3 du pilote"),
            ("#abb9cd", "97 autres tâches"),
        ]
    ):
        x = [80, 335, 600][i]
        out.extend(
            [
                f'<rect x="{x}" y="98" width="13" height="13" fill="{color}"/>',
                f'<text x="{x + 21}" y="110" font-size="16">{name}</text>',
            ]
        )
    for pct in (0, 25, 50, 75, 100):
        y = 365 - pct * 2.25
        out.extend(
            [
                f'<path d="M80 {y}H945" stroke="#d4ddeb"/>',
                f'<text x="68" y="{y + 5}" font-size="14" text-anchor="end">{pct} %</text>',
            ]
        )
    for i, r in enumerate(order):
        h = int(r["hub_pass"]) * 3
        color = (
            "#b9470a"
            if r["diagnostic"] == "1"
            else "#2459ce"
            if r["cohort"] == "fixed"
            else "#abb9cd"
        )
        x = 81 + i * 8
        out.append(
            f'<rect x="{x}" y="{365 - h}" width="6" height="{h}" fill="{color}"/>'
        )
        if color != "#abb9cd":
            out.append(f'<circle cx="{x + 3}" cy="{359 - h}" r="3" fill="{color}"/>')
    out.extend(
        [
            '<text x="80" y="391" font-size="14">Moins souvent résolues</text>',
            '<text x="944" y="391" text-anchor="end" font-size="14">Plus souvent résolues</text>',
            '<text x="34" y="436" font-size="17" font-weight="600">Hub sur 108 tâches   51,99 %</text>',
            '<text x="356" y="436" font-size="17" font-weight="600" fill="#2459ce">Sur les 11 fixes   52,97 %</text>',
            '<text x="651" y="436" font-size="17" font-weight="600">Bird 52   0/31 et 2 incidents</text>',
            "</g></svg>",
        ]
    )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (HERE / "difficulty.svg").write_text(render(), encoding="utf-8")

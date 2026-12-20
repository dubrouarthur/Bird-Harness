"""Render the token volume for two scripted, paired versions."""

import csv
from pathlib import Path

HERE = Path(__file__).parent


def amount(n):
    return f"{n:,}".replace(",", " ")


def render():
    with (HERE / "series79.csv").open(encoding="utf-8") as file:
        data = list(csv.DictReader(file))
    if len(data) != 24 or any(
        a["visible_sets"] != b["visible_sets"]
        for a, b in zip(data[:12], data[12:], strict=True)
    ):
        raise ValueError("unmatched evidence")

    def total(n, case):
        rows = [r for r in data if r["build"] == f"0.1.7.dev{n}" and case(r)]
        return sum(int(r["tokens"]) for r in rows)

    cases = [
        ("Les 12 parcours", lambda r: True),
        ("8 avec recouvrement", lambda r: r["step"] != r["width"]),
        ("4 sans recouvrement", lambda r: r["step"] == r["width"]),
    ]
    rows = [(label, total(78, fn), total(79, fn)) for label, fn in cases]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="454" viewBox="0 0 1000 454" role="img" aria-labelledby="heading summary">',
        '<title id="heading">Jetons d’entrée estimés sur 12 parcours simulés</title>',
        '<desc id="summary">La baisse globale de 27,26 % vient des lectures qui se recouvrent. Hors recouvrement, le volume augmente de 0,02 %.</desc>',
        '<rect width="1000" height="454" fill="white"/>',
        '<g font-family="system-ui,Arial,sans-serif" fill="#162843">',
        '<text x="32" y="46" font-size="26" font-weight="700">Les lectures qui se recouvrent coûtent moins de jetons</text>',
        '<text x="32" y="78" font-size="17">Estimation locale Qwen4‑35B‑A3B · 684 requêtes simulées par version · mêmes lignes repères</text>',
        '<path d="M32 100H966" stroke="#cfd8e6"/>',
    ]
    for i, (label, a, b) in enumerate(rows):
        y = 146 + i * 94
        delta = 100 * (b - a) / a
        pct = f"{delta:+.2f} %".replace(".", ",").replace("-", "−")
        out.extend(
            [
                f'<text x="32" y="{y}" font-size="18" font-weight="600">{label}</text>',
                f'<text x="32" y="{y + 27}" font-size="17" fill="#315274">{pct}</text>',
            ]
        )
        for j, (version, val, ink) in enumerate(
            [("78", a, "#667892"), ("79", b, "#174ec2")]
        ):
            yy = y + 29 * j
            length = 454 * val / rows[0][1]
            out.extend(
                [
                    f'<text x="264" y="{yy}" font-size="16">Bird {version}</text>',
                    f'<rect x="340" y="{yy - 15}" width="{length:.2f}" height="18" rx="3" fill="{ink}"/>',
                    f'<text x="965" text-anchor="end" y="{yy}" fill="{ink}" font-size="18" font-weight="600">{amount(val)}</text>',
                ]
            )
    out.extend(
        [
            '<path d="M32 389H966" stroke="#cfd8e6"/>',
            '<text x="32" y="424" font-size="16">Les deux sous-groupes composent le total. La réussite sur DeepSWE reste à mesurer pour Bird 79.</text>',
            "</g></svg>",
        ]
    )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (HERE / "tokens79.svg").write_text(render(), encoding="utf-8")

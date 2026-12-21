"""Publish measured coverage separately from fixed-panel results."""

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from ovh157 import deepswe
from ovh159 import paired, timing
from random20 import collect159 as collector

HERE = Path(__file__).parent
BASE = "https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159"
RUN = HERE.parent / "random20/run159.json"


@lru_cache(maxsize=1)
def frozen():
    config = collector.base.parse(RUN.read_bytes())
    rows = collector.base.parse((HERE / "receipts.json").read_bytes())
    collector.collect({}, rows, config)
    return rows


def brief(en):
    rows = frozen()
    link = f"[H159 · DeepSWE 1.1 · Qwen4-35B-A3B]({BASE})"
    n = len(rows)
    if en:
        state = (
            f"{sum(r['reward'] for r in rows)}/{n} solved among graded trials."
            if n
            else "Awaiting independent verdicts."
        )
        return (
            f"**{link}** · 11/108 tasks drawn (10.19%). {n}/11 graded. {state} "
            f"Experimental build. No official rank. [Trend]({BASE}/progress.svg) · [Task results]({BASE}/results.md) · [Same-provider audit]({BASE}/provider.md) · [H160 terminal experiment]({BASE}/diagnostic.md)"
        )
    state = (
        f"{sum(r['reward'] for r in rows)}/{n} résolues parmi les essais notés."
        if n
        else "Verdicts indépendants en attente."
    )
    return (
        f"**{link}** · 11/108 tâches tirées (10,19 %). {n}/11 notées. {state} "
        f"Version expérimentale. Aucun rang officiel. [Courbe]({BASE}/progress.svg) · [Détail]({BASE}/results.md) · [Même fournisseur]({BASE}/provider.md) · [Terminal H160]({BASE}/diagnostic.md)"
    )


def incomplete(rows):
    events = collector.base.parse((HERE / "incomplete.json").read_bytes())
    delta, audit = collector.collect(events, rows, collector.base.parse(RUN.read_bytes()))
    collector.need(not delta, "unexpected unregistered grade")
    items = [r for r in audit["ungraded"] if "nano" in r]
    if not items:
        return []
    lines = [
        "",
        "## Inférence observée en dehors du score",
        "",
        "Dernier compteur cumulé par essai, hors hébergement. Un incident remplace le relevé "
        "précédent. Une exécution partielle donne un minimum. [Relevés](incomplete.json)",
        "",
        "| N° | Source | Appels | USD |",
        "|---:|---|---:|---:|",
    ]
    for item in items:
        status = "Incident" if item["source"] == "incident" else "Partiel"
        lines.append(
            f"| {item['slot']} | {status} | {item['calls']} | {Decimal(item['nano']) / 10**9:.9f} |"
        )
    lines += [
        "",
        f"**H159** · {sum(r['calls'] for r in items)} appels sans note "
        f"({Decimal(audit['ungraded_observed_nano']) / 10**9:.9f} USD). "
        f"Total observé avec les essais notés "
        f"**{Decimal(audit['graded_nano'] + audit['ungraded_observed_nano']) / 10**9:.9f} USD**. "
        "Les [essais natifs des témoins](provider.md) sont comptabilisés séparément.",
    ]
    return lines


def report():
    rows = frozen()
    detail = [paired.render(rows, en=False).strip(), ""]
    if rows:
        cost = Decimal(sum(r["nano"] for r in rows)) / 10**9
        detail += [
            (
                f"Tous verdicts H159 confondus, y compris les tâches sans paire, "
                f"{sum(r['reward'] for r in rows)}/{len(rows)} résolues, "
                f"{sum(r['calls'] for r in rows)} appels et {cost:.6f} USD hors hébergement."
            ),
            "",
        ]
    detail += [
        "| N° | Verdict H159 | Appels | USD | Correctif en octets |",
        "|---:|---|---:|---:|---:|",
    ]
    by_slot = {r["slot"]: r for r in rows}
    for i in sorted(collector.SLOTS):
        r = by_slot.get(i)
        if r is None:
            detail.append(f"| {i} | Sans verdict | — | — | — |")
        else:
            result = "Réussite" if r["reward"] else "Échec"
            detail.append(
                f"| {i} | {result} | {r['calls']} | {Decimal(r['nano']) / 10**9:.6f} | {r['patch']} |"
            )
    detail += incomplete(rows)
    detail += [
        "",
        "## Quand les autres harnais commencent-ils à modifier le code ?",
        "",
        timing.public(),
        "",
        (
            "Les colonnes après 20, 40 et 60 comptent les essais dont la première édition observée "
            "arrive après ce nombre de tours d’outils. Les trois tentatives sont incluses. "
            "Un tour peut regrouper plusieurs outils. Les appels du fournisseur peuvent aussi "
            "contenir du texte seul. Ces deux unités ne sont donc pas interchangeables."
        ),
    ]
    detail += ["", timing.within_task()]
    return "\n".join(detail) + "\n"


def chart():
    """Never place a point on the fixed line until all ten trials match."""
    historical = deepswe.paired()[0]
    points = [(v, historical[v]["wins"]) for v in deepswe.BIRDS]
    data, common, size = paired._matched(frozen())
    paired.p.require(size == 10, "fixed comparison changed")
    if len(common) == size:
        points.append((159, sum(data[159][i]["reward"] for i in common)))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="360" viewBox="0 0 900 360">',
        "<title>DeepSWE 1.1 · Qwen4-35B-A3B · dix tâches communes</title>",
        '<rect width="900" height="360" fill="#fafbfd" rx="14"/>',
        '<g font-family="system-ui,sans-serif" fill="#192d46" font-size="16">',
        '<text x="32" y="38" font-weight="700" font-size="22">DeepSWE 1.1 · Qwen4-35B-A3B</text>',
        '<text x="32" y="66">Tâches résolues sur 10 · premiers essais communs · comparaison locale</text>',
    ]
    for score in (0, 5, 9, 10):
        y = 288 - score * 19
        label = {5: "mini-swe-agent", 9: "OpenHands SDK"}.get(score, "")
        color = "#836212" if label else "#cdd6df"
        svg += [
            f'<text x="44" y="{y + 5}" text-anchor="end">{score}</text>',
            f'<path d="M56 {y} H682" stroke="{color}" stroke-dasharray="4 4"/>',
        ]
        if label:
            svg.append(
                f'<text x="700" y="{y + 5}" fill="{color}">{label} · {score}</text>'
            )
    line = " ".join(
        f"{104 + i * 135},{288 - score * 19}" for i, (_, score) in enumerate(points)
    )
    svg.append(
        f'<polyline points="{line}" fill="none" stroke="#1461ba" stroke-width="3"/>'
    )
    for i, (version, score) in enumerate(points):
        x, y = 104 + i * 135, 288 - score * 19
        svg += [
            f'<circle cx="{x}" cy="{y}" r="6" fill="#1461ba"/>',
            f'<text x="{x}" y="{y - 13}" text-anchor="middle" fill="#1461ba" stroke="#fafbfd" stroke-width="5" paint-order="stroke" font-weight="700">{score}</text>',
            f'<text x="{x}" y="320" text-anchor="middle">H{version}</text>',
        ]
    if len(common) < size:
        svg += [
            '<text x="644" y="320" text-anchor="middle">H159</text>',
            f'<text x="644" y="343" text-anchor="middle" font-size="14">{len(common)}/10 verdicts communs</text>',
        ]
    return "\n".join(svg + ["</g></svg>"]) + "\n"

"""Reproduce the internal panel without credentials, inference or shell execution."""

import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from .fixtures import tasks

ROOT = Path(__file__).parent
ARMS = {"117": "Bird H117", "154": "Bird H154", "mini": "mini-swe-agent*"}
PRICE_IN = Decimal("0.00000031")
PRICE_OUT = Decimal("0.00000125")
PANEL_SHA = "d4604d8492e22361e6c216f11f118fce526f9195208e9f47cdcae5b88a5b3029"
URL = "https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh154"


def verify(rows):
    entries = {}
    for row in rows:
        name, arm, rep = row["task"], row["arm"], int(row["attempt"])
        k = (name, rep, arm)
        if name not in tasks or arm not in ARMS or not 1 <= rep <= 3 or k in entries:
            raise ValueError("Unexpected or duplicate trial")
        if (
            row["fixture_sha"]
            != hashlib.sha256(json.dumps(tasks[name]).encode()).hexdigest()
        ):
            raise ValueError("Fixture changed")
        if row["verdict"] not in ("pass", "fail", "ungraded"):
            raise ValueError("Unknown grade")
        graded = row["verdict"] != "ungraded"
        if graded and not all(
            int(row[f]) > 0 for f in ("input_tokens", "output_tokens", "calls")
        ):
            raise ValueError("Missing meters")
        if graded and arm != "mini" and row["outstanding"] not in ("0", "1"):
            raise ValueError("Missing local status")
        entries[k] = row
    if len(entries) != len(tasks) * 3 * len(ARMS):
        raise ValueError("Missing trial")
    return entries


def frozen():
    path = ROOT / "trials.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != PANEL_SHA:
        raise ValueError("Unknown panel digest")
    return verify(list(csv.DictReader(path.read_text().splitlines())))


def common(panel):
    return [
        (n, r)
        for n in tasks
        for r in (1, 2, 3)
        if all(panel[n, r, h]["verdict"] != "ungraded" for h in ARMS)
    ]


def totals(panel, keys, h):
    rows = [panel[n, r, h] for n, r in keys]
    if any(row["verdict"] == "ungraded" for row in rows):
        raise ValueError("No verdict")

    def total(field):
        return sum(int(row[field]) for row in rows)

    return (
        sum(row["verdict"] == "pass" for row in rows),
        total("calls"),
        total("input_tokens") * PRICE_IN + total("output_tokens") * PRICE_OUT,
    )


def brief(en):
    data = frozen()
    keys = common(data)
    stats = [totals(data, keys, h) for h in ARMS]
    unit = "calls" if en else "appels"
    vals = [f"{w}/{len(keys)} ({c} {unit})" for w, c, _ in stats]
    text = (
        f"**Internal DeepSeek pilot · {len(tasks)} Python tasks, three attempts each.** H117 {vals[0]}, "
        f"[H154]({URL}) {vals[1]}, adapted mini-swe-agent {vals[2]}. Separate from Harness Hub. "
        if en
        else f"**Pilote interne DeepSeek · {len(tasks)} exercices Python, trois essais chacun.** H117 {vals[0]}, "
        f"[H154]({URL}) {vals[1]}, mini-swe-agent adapté {vals[2]}. Hors classement Harness Hub. "
    )
    return text + (
        f"[Calls, costs and limits]({URL})."
        if en
        else f"[Appels, coûts et limites]({URL})."
    )


def graph(data):
    keys = common(data)
    labels = list(tasks)
    colors = ("#696D81", "#0F7562", "#1E5AA9")
    cols = ["H117", "H154", "mini*"]
    series = [
        [totals(data, [k for k in keys if k[0] == name], h)[1] for h in ARMS]
        for name in labels
    ]
    top = max(10, 10 * ((max(max(row) for row in series) + 9) // 10))
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 810 464" role="img">',
        "<title>DeepSeek V4.1 Flash · Model calls on matched Python trials</title>",
        '<rect width="810" height="464" rx="12" fill="#F6F8FA"/>',
        '<g font-family="system-ui,sans-serif" font-size="12" fill="#182638">',
        '<text x="26" y="33" font-size="19" font-weight="700">DeepSeek V4.1 Flash · Calls per exercise</text>',
        '<text x="26" y="56" fill="#526071">Sum over matched attempts, including failed submissions. Fewer calls do not imply a better score.</text>',
    ]
    for i, h in enumerate(ARMS):
        w, c, d = totals(data, keys, h)
        x = 28 + 262 * i
        lines.extend(
            [
                f'<rect x="{x}" y="81" width="12" height="12" rx="2" fill="{colors[i]}"/>',
                f'<text x="{x + 20}" y="92" font-size="14" font-weight="700">{cols[i]} · {w}/{len(keys)} solved</text>',
                f'<text x="{x + 20}" y="111">{c} calls · USD {d:.4f}</text>',
            ]
        )
    for y in range(0, top + 1, 10):
        cy = 375 - 230 * y / top
        lines.append(
            f'<text x="35" y="{cy + 4}" text-anchor="end" fill="#56657B">{y}</text>'
        )
        lines.append(f'<path d="M44 {cy}H790" fill="none" stroke="#D6DFE7"/>')
    for j, values in enumerate(series):
        x = 82 + 74 * j
        for i, y in enumerate(values):
            h = 230 * y / top
            lines.append(
                f'<rect x="{x - 25 + 17 * i}" y="{375 - h}" width="14" height="{h}" rx="2" fill="{colors[i]}"/>'
            )
        lines.append(
            f'<text x="{x}" y="398" text-anchor="middle">{escape(labels[j])}</text>'
        )
    lines.append(
        '<text x="26" y="438" fill="#526071">* Adapted mini-swe-agent 2.4.6. Internal development panel only. Estimated inference USD, excluding hosting.</text></g></svg>'
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    data = frozen()
    keys = common(data)
    print("matched", len(keys))
    for n in [*tasks, "all"]:
        print(
            n,
            *(
                totals(data, [k for k in keys if n == "all" or k[0] == n], h)
                for h in ARMS
            ),
        )
    for i in (1, 2, 3):
        print(i, *(totals(data, [k for k in keys if k[1] == i], h) for h in ARMS))
    print(brief(True))

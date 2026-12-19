"""Generate the paired comparisons used by the GitHub reports. Run from bench/campaign."""
import csv
from html import escape
from pathlib import Path
from xml.etree import ElementTree

from next24 import compare
from round34 import report as analysis

HERE = Path(__file__).parent


def panel(names, left, right, labels, title):
    if len(set(names)) != len(names) or not names or analysis.paired(left, right, names) != list(names):
        raise ValueError("Both arms must have three verdicts per task")
    height = 172 + 52 * (len(names) + 1)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height}" viewBox="0 0 840 {height}" role="img">',
           f'<title>{escape(title)}</title>',
           '<rect width="100%" height="100%" fill="#f3f6fb" rx="14"/>',
           '<g fill="#13243a" font-family="system-ui,sans-serif" font-size="16">',
           f'<text x="24" y="34" font-size="21" font-weight="700">{escape(title)}</text>',
           '<text x="24" y="61">Qwen4-35B-A3B · FP8 · high · 3 essais par tâche et par version</text>',
           '<text x="24" y="103" font-weight="700">Terminal-Bench 2.1</text>',
           '<text x="755" y="103" text-anchor="end" font-weight="700">Appels au modèle</text>']
    colors = ("#2259a3", "#006557")
    for x, label, color in zip([303, 470], labels, colors, strict=True):
        svg.append(f'<text x="{x}" y="103" font-weight="700" fill="{color}">{escape(label)}</text>')
    for i, t in enumerate([*names, None]):
        y = 141 + i * 52
        svg += [f'<path d="M24 {y-24}H816" stroke="#c8d6e5"/>',
                f'<text x="24" y="{y+6}">{escape(t or "Total")}</text>']
        calls = []
        for x, arm, color in zip([303, 470], [left, right], colors, strict=True):
            rows = analysis.trio(arm, t) if t else [r for task in names for r in analysis.trio(arm, task)]
            n = len(rows)
            count = analysis.wins(rows)
            calls.append(sum(int(r["calls"]) for r in rows))
            svg += [f'<rect x="{x}" y="{y-7}" width="80" height="14" rx="3" fill="#dbe4ed"/>',
                    f'<rect x="{x}" y="{y-7}" width="{80*count/n:.2f}" height="14" rx="3" fill="{color}"/>',
                    f'<text x="{x+89}" y="{y+6}" fill="{color}" font-weight="700">{count}/{n}</text>']
        svg.append(f'<text x="755" y="{y+6}" text-anchor="end">{calls[0]} → {calls[1]}</text>')
    svg += [f'<text x="24" y="{height-18}" font-size="14">Essais locaux · Tâches communes complètes uniquement · Hors classement officiel</text>',
            '</g></svg>']
    result = "\n".join(svg) + "\n"
    ElementTree.fromstring(result)
    return result


def chart34(rows):
    analysis.validate(rows)
    previous = analysis.bucket([dict(r, verdict="interrupted") if r["stop"] == "budget" else r
                                for r in compare.local33()])
    current = analysis.bucket(rows)
    _, groups = compare.inputs()
    names = analysis.paired(previous, current, groups[compare.prices.TB])
    return panel(names, previous, current, ["Bird 33", "Bird 34"], "Résolution des mêmes tâches · séries 33 et 34")


def main():
    with (HERE / "trials.csv").open(newline="", encoding="utf-8") as f:
        (HERE / "paired.svg").write_text(chart34(list(csv.DictReader(f))), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Rebuild the local, descriptive figure from public CSVs with the Python standard library."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def figure():
    tasks = {r["task"] for r in read("coverage.csv") if r["bird_development_group"]
             and r["benchmark"] == "terminal-bench-2.1"}
    trials = [r for r in read("trials.csv") if r["task"] in tasks]
    refs = [r for r in read("qwen-terminal-bench-2.1.csv") if r["task"] in tasks]
    if (len(trials) != len(refs) or len(tasks) != 18 or len(trials) != 18
            or {r["task"] for r in trials} != tasks or len({r["candidate"] for r in trials}) != 1
            or any(r["verdict"] not in {"pass", "fail"} for r in trials)):
        raise ValueError("the 18-task panel is incomplete")
    groups = [("Bird · local", sum(r["verdict"] == "pass" for r in trials), len(trials))]
    for key, name in (("claude-code", "Claude Code"), ("openhands-sdk", "OpenHands SDK"),
                      ("deepseek-harness", "DeepSeek Harness"), ("codex", "Codex"),
                      ("kimi-code", "Kimi Code")):
        groups.append((name, sum(int(r[key]) for r in refs), 3 * len(refs)))
    data = ['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="474" viewBox="0 0 850 474" '
            'role="img" aria-labelledby="title desc"><title id="title">Qwen4 35B · Terminal-Bench 2.1</title>',
            '<desc id="desc">' + ', '.join(f'{name} {k}/{n}' for name, k, n in groups) + '</desc>',
            '<rect width="850" height="474" rx="18" fill="#f6f7fa"/>',
            '<g font-family="system-ui, sans-serif" fill="#14223c">',
            '<text x="30" y="46" font-size="26" font-weight="700">18 tâches de code · Qwen4‑35B‑A3B</text>',
            '<text x="30" y="77" font-size="16">Terminal-Bench 2.1 · Réussites par essai · Effort élevé</text>']
    for i, (name, k, n) in enumerate(groups):
        y = 116 + 46 * i
        color = "#214bcf" if i == 0 else "#557080"
        pct = f"{100 * k / n:.1f}".replace(".", ",")
        data += [f'<text x="30" y="{y+6}" font-size="17">{name}</text>',
                 f'<rect x="215" y="{y-9}" width="424" height="18" rx="4" fill="#dee5ed"/>',
                 f'<rect x="215" y="{y-9}" width="{424*k/n:.2f}" height="18" rx="4" fill="{color}"/>',
                 f'<text x="667" y="{y+6}" font-size="17">{k}/{n}</text>',
                 f'<text x="818" y="{y+6}" font-size="18" text-anchor="end" font-weight="700">{pct} %</text>']
    data += ['<path d="M30 383 H820" stroke="#c4cedc"/>',
             '<text x="30" y="414" font-size="15">Bird · 1 essai par tâche en local. Références · 3 essais par tâche dans Harness Hub 0.1.19.</text>',
             '<text x="30" y="442" font-size="15">Infrastructures et limites différentes. Comparaison exploratoire, sans rang officiel.</text>',
             '</g></svg>']
    return groups, "\n".join(data) + "\n"


if __name__ == "__main__":
    groups, svg = figure()
    (ROOT / "terminal.svg").write_text(svg, encoding="utf-8")
    print(groups)

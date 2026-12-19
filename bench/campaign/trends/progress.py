"""Recompute the fixed-panel figures offline with Python 3.10+."""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
QUALITY = ROOT.parent / "quality"
FOUR = ("cancel-async-tasks", "constraints-scheduling", "sparql-university", "sqlite-db-truncate")
SIX = FOUR + ("regex-log", "log-summary-date-ranges")
TWELVE = SIX + ("raman-fitting", "merge-diff-arc-agi-task", "regex-chess", "overfull-hbox",
                "largest-eigenval", "polyglot-c-py")
VERSIONS = {
    "26": "7c240e28089e7396ba06ced442f7f88a881dfd22f427dc7563b7d0606718df37",
    "27": "4103354230e1e2ceb3a27d883a1cc5644651ba298f8682949c296bfde120944d",
    "32": "b0ee08e9c5512cc4eec416768a1f039185e6b1dd",
    "33": "ee06ffbb417cff99d2733343320ca8416999f2d4",
}
SLIDES = ("slides-briefing", "slides-lighthouse", "slides-repairs", "slides-reuse")
WORD = ("word-briefing", "word-minutes", "word-policy", "word-sourcing")
RENDER = {"nonempty_pages", "page_count", "anchors", "inside_page"}
CONTROLS = [
    ("edits", "guards/controls", 27, 48, ("family", "case", "expected")),
    ("runners", "guards/runners", 28, 18, ("command", "case", "exit", "expected")),
    ("git", "delivery/git", 29, 34, ("case", "runner", "limits")),
    ("scope", "scope/checks", 30, 66, ("case", "runner")),
]


def read(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def json_rows(path):
    return [json.loads(line, parse_float=Decimal) for line in path.read_text(encoding="utf-8").splitlines()]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_keys(rows, tasks):
    want = {(name, str(a)) for name in tasks for a in range(1, 4)}
    actual = {(r["task"], str(r["attempt"])) for r in rows}
    require(len(rows) == len(want) and actual == want, "Trial missing, replaced or duplicated")


@dataclass(frozen=True)
class Point:
    panel: str
    series: str
    protocol: str
    passed: int
    total: int
    usd: Decimal | None = None

    @property
    def rate(self):
        return 100 * self.passed / self.total


def scored(panel, series, protocol, rows, tasks, result, price):
    group = [r for r in rows if r["task"] in tasks]
    verify_keys(group, tasks)
    require(all(r[result] in {"pass", "fail"} for r in group), "Non-graded attempt")
    costs = [Decimal(r[price]) for r in group]
    require(all(c.is_finite() and c > 0 for c in costs), "Missing cost")
    return Point(panel, series, protocol, sum(r[result] == "pass" for r in group), len(group), sum(costs))


def code_panel(series33):
    files = [("26", ROOT / "three26.csv", FOUR), ("27", ROOT / "three27.csv", FOUR),
             ("32", ROOT / "six_tasks/trials.csv", SIX),
             ("33", series33 or ROOT / "twelve/trials.csv", TWELVE)]
    for series, path, names in files:
        rows = read(path)
        # A temporary input can contain just the fixed six tasks during collection.
        if series == "33" and series33 and len(rows) == 18:
            names = SIX
        verify_keys(rows, names)
        early = series in {"26", "27"}
        protocol = "local-task-clock-fp-unknown" if early else "local-task-clock-fp8-reported"
        for r in rows:
            require((r["model"], r["effort"], r["protocol"], r["candidate"]) ==
                    ("Qwen4-35B-A3B", "high", protocol, VERSIONS[series]), "Unexpected code run")
            require(r["verdict"] in {"pass", "fail"}, "Non-graded code attempt")
            if not early:
                require(re.fullmatch("[0-9a-f]{64}", r["snapshot_sha256"]), "Missing snapshot")
        for panel, tasks in (("tb4", FOUR), ("tb6", SIX)):
            if len(names) >= len(tasks):
                yield scored(panel, series, protocol, rows, tasks, "verdict", "usd_with_reserves")


def documents():
    for series in ("base", "20", "21", "22"):
        directory = QUALITY if series == "base" else QUALITY / ("round" + series)
        rows = [r for r in json_rows(directory / "trials.jsonl") if r["candidate"] == "base"]
        checks = [r for r in json_rows(directory / "checks.jsonl") if r["trial"].startswith("base-")]
        by_id = {r["trial"]: r for r in checks}
        verify_keys(rows, SLIDES + WORD)
        require(len(checks) == len(by_id) == len(rows), "Incomplete Office checks")
        protocol = "qwen4-pearl-high-office2"
        passed = 0
        for r in rows:
            family = "slides" if r["task"] in SLIDES else "word"
            require((r["setup"], r["family"]) == (protocol, family), "Unexpected Office setup")
            check = by_id[f'base-{r["task"]}-{r["attempt"]}']
            flags = check["render"]
            require(check["checks"] and all(type(x) is bool for x in check["checks"].values())
                    and all(check["checks"].values()) == (r["outcome"] == "pass"), "Native grade mismatch")
            if check["sha256"] is None:
                require(flags == {"pdf_available": False} and r["outcome"] == "fail", "Invalid missing file")
            else:
                require(set(flags) == RENDER and all(type(x) is bool for x in flags.values()), "PDF rubric changed")
                passed += all(flags.values())
        for panel, tasks in (("pptx", SLIDES), ("docx", WORD), ("native", SLIDES + WORD)):
            yield scored(panel, series, protocol, rows, tasks, "outcome", "cost_usd")
        yield Point("pdf", series, "render-office2", passed, len(rows))


def scripted():
    for panel, prefix, start, count, cols in CONTROLS:
        previous = None
        for n in (start, start + 1):
            rows = read(ROOT / f"{prefix}{n}.csv")
            cases = {tuple(r[k] for k in cols) for r in rows}
            require(len(rows) == len(cases) == count and (previous is None or cases == previous),
                    "Scripted cases changed")
            previous = cases
            if "expected" in cols:
                require(all(r["actual"] and r["expected"] for r in rows), "Missing decision")
                passed = sum(r["actual"] == r["expected"] for r in rows)
            else:
                require(all(r["ok"] in {"0", "1"} for r in rows), "Missing verdict")
                passed = sum(int(r["ok"]) for r in rows)
            yield Point(panel, str(n), "scripted", passed, count)


def table(points):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("panel", "series", "protocol", "passed", "trials", "percent",
                     "change_pp", "usd", "usd_per_trial", "usd_per_pass"))
    last = {}
    for p in points:
        previous = last.get(p.panel)
        change = ""
        if previous and previous.protocol == p.protocol:
            change = f"{p.rate - previous.rate:.2f}"
        cost = ("", "", "")
        if p.usd is not None:
            cost = (f"{p.usd:.9f}", f"{p.usd / p.total:.9f}", f"{p.usd / p.passed:.9f}" if p.passed else "")
        writer.writerow((p.panel, p.series, p.protocol, p.passed, p.total, f"{p.rate:.2f}", change, *cost))
        last[p.panel] = p
    return out.getvalue()


BLUE, TEAL, PLUM = "#1958AB", "#006D62", "#6F4299"
INK, MUTED = "#12233A", "#475D73"
PANELS = [
    ("tb4", "Code · 4 tâches", "Terminal-Bench 2.1  /  12 essais", BLUE),
    ("tb6", "Code · 6 tâches", "Les 4 mêmes et 2 ajouts  /  18 essais", BLUE),
    ("pptx", "PowerPoint", "Fichiers PPTX  /  4 demandes", TEAL),
    ("docx", "Word", "Fichiers DOCX  /  4 demandes", TEAL),
    ("native", "Documents modifiables", "PowerPoint et Word  /  8 demandes", TEAL),
    ("pdf", "Rendu PDF", "4 contrôles sur les mêmes documents", PLUM),
]
PROBES = [
    ("edits", "Édition et validation", "48 cas de modification et de test", BLUE),
    ("runners", "Lecture des tests", "18 sorties de suites de tests", BLUE),
    ("git", "Livraison Git", "34 scénarios avec un dépôt temporaire", TEAL),
    ("scope", "Version livrée", "66 contrôles sur la portée des tests", TEAL),
]


def figure(points, controls=False):
    panels = PROBES if controls else PANELS
    title = "Contrôles sans modèle" if controls else "Qwen4-35B-A3B · résultats locaux"
    subtitle = ("Scénarios de développement à périmètre fixe pour chaque paire de versions."
                if controls else "Pearl Research · Effort élevé · Trois essais par tâche et par version.")
    notes = (("Plusieurs scénarios peuvent porter sur la même erreur connue.",
              "Ces tests vérifient des mécanismes précis. Ils ne mesurent aucun gain sur des tâches inédites.")
             if controls else
             ("Le catalogue annonce FP8 dès la série 32. Pour les séries 26 et 27, la précision reste inconnue.",
              "Le contrôle PDF porte sur le rendu. Les résultats locaux ne donnent aucun rang Harness Hub."))
    desc = [subtitle, *notes]
    drawing = []
    height = 114 + 304 * (len(panels) // 2) + 77

    def label(x, y, value, size, color=INK, bold=False, align="start"):
        drawing.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                       f'fill="{color}" font-weight="{700 if bold else 400}">{escape(value)}</text>')

    def line(x1, y1, x2, y2, color, width=1):
        drawing.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                       f'stroke="{color}" stroke-width="{width}"/>')

    drawing.append('<rect width="100%" height="100%" fill="#F3F6FB"/>')
    label(32, 49, title, 34, bold=True)
    label(32, 83, subtitle, 19, MUTED)
    for i, (panel, name, subtitle, color) in enumerate(panels):
        rows = [p for p in points if p.panel == panel]
        x, y = 24 + i % 2 * 514, 108 + i // 2 * 304
        drawing.append(f'<rect x="{x}" y="{y}" width="494" height="284" rx="14" '
                       'fill="#FFFFFF" stroke="#D8E0EB"/>')
        label(x + 21, y + 37, name, 23, bold=True)
        label(x + 21, y + 64, subtitle, 17, MUTED)
        delta = rows[-1].passed - rows[-2].passed
        change = f"{delta:+d} / {rows[-1].total}" if delta else "stable"
        label(x + 472, y + 37, change.replace("-", "−"), 19, color, True, "end")
        for tick in (0, 50, 100):
            yy = y + 229 - tick
            label(x + 69, yy + 5, f"{tick} %", 15, MUTED, align="end")
            line(x + 80, yy, x + 461, yy, "#D5DFEC")
        prev = None
        for j, p in enumerate(rows):
            xx = x + 112 + j * 318 // (len(rows) - 1)
            yy = round(y + 229 - p.rate, 2)
            if prev is not None and prev[0] == p.protocol:
                line(prev[1], prev[2], xx, yy, color, 3.5)
            prev = p.protocol, xx, yy
            drawing.append(f'<circle cx="{xx}" cy="{yy}" r="7" stroke="white" stroke-width="2" fill="{color}"/>')
            value = f"{p.passed}/{p.total}"
            # White backing keeps counts readable when labels straddle a grid line.
            drawing.append(f'<rect x="{xx - 35}" y="{yy - 32}" width="70" height="20" rx="3" fill="white"/>')
            label(xx, yy - 15, value, 19, color, True, "middle")
            version = "Base" if p.series == "base" else f"#{p.series}"
            label(xx, y + 262, version, 17, MUTED, True, "middle")
            desc.append(f"{name}, {version} {value}.")
    label(32, height - 61, "En haut à droite de chaque cadre, variation du nombre de réussites entre les deux derniers points.", 17, MUTED)
    for i, note in enumerate(notes):
        label(32, height - 36 + i * 24, note, 17, MUTED)
    return "\n".join([
        (f'<svg xmlns="http://www.w3.org/2000/svg" width="1056" height="{height}" viewBox="0 0 1056 {height}" '
        'role="img" aria-labelledby="title details" lang="fr">'),
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="details">{escape(" ".join(desc))}</desc>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">', *drawing, '</g>', '</svg>', ''
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series33", type=Path, help="Override the source with the 18 common or all 36 trials")
    parser.add_argument("--check", action="store_true", help="Compare tracked artifacts without writing them")
    args = parser.parse_args()
    points = [*code_panel(args.series33), *documents(), *scripted()]
    files = {"progress.csv": table(points), "progress.svg": figure(points), "controls.svg": figure(points, True)}
    for name, content in files.items():
        path = HERE / name
        if args.check:
            require(path.read_bytes() == content.encode("utf-8"), f"Regenerate {name}")
        else:
            path.write_bytes(content.encode("utf-8"))
    print(f"{len(points)} points, {len(files)} artifacts")


if __name__ == "__main__":
    main()

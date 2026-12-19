"""Recompute the paired Git delivery chart without importing either revision."""
import csv
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ("direct", "no_commit", "late_test", "late_commit", "last_check", "early", "repair", "recheck")
GROUPS = (
    ("Commit after a repair", ("repair", "recheck")),
    ("First answer too early", ("early",)),
    ("Commit after 7 or 8 checks", ("late_commit", "last_check")),
    ("Test after inspections", ("late_test",)),
    ("Same-size Python edits", ("cache",)),
    ("Direct and no-commit controls", ("direct", "no_commit")),
)


def read(path):
    data = {}
    runners = ["unittest", "pytest -q"]
    expected = set(product(CASES, runners, ["local", "external"])) | set(product(["cache"], runners, ["worker"]))
    with path.open(newline="", encoding="utf-8") as file:
        for r in csv.DictReader(file):
            key = r["case"], r["runner"], r["limits"]
            if key not in expected or key in data:
                raise ValueError(f"Unknown or duplicate case {key}")
            turns, seen, commits, ok = (int(r[k]) for k in ("script_turns", "test_seen", "commits", "ok"))
            needs_commit = r["case"] not in {"cache", "no_commit", "late_test"}
            if (not 0 <= turns <= 14 or (turns == 0) != (r["case"] == "cache")
                    or {seen, commits, ok} - {0, 1} or commits > needs_commit
                    or (ok and (not seen or commits != needs_commit))):
                raise ValueError(f"Inconsistent record {key}")
            data[key] = turns, seen, commits, ok
    if data.keys() != expected:
        raise ValueError("Incomplete panel")
    return data


def chart(old, new):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="416" viewBox="0 0 800 416" role="img" aria-labelledby="title summary">',
             '<title id="title">Bird Harness · Git delivery #29 → #30</title>',
             '<desc id="summary">One square per scenario. Real Git and Python, scripted model. ' +
             ' '.join(f'#{v} passed {sum(r[3] for r in p.values())} of {len(p)}.' for v, p in ((29, old), (30, new))) + '</desc>',
             '<rect width="800" height="416" rx="14" fill="#f3f6fa"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#13243a">',
             '<text x="24" y="35" font-size="21" font-weight="bold">Git delivery · #29 → #30</text>',
             '<text x="24" y="63" font-size="15">Real Git and Python · scripted model responses · no inference</text>']
    for column, panel in enumerate((old, new)):
        x = 340 + 225 * column
        color = ("#627897", "#00776b")[column]
        total = sum(v[3] for v in panel.values())
        parts.append(f'<text x="{x}" y="104" font-size="17" font-weight="bold">#{29+column} · {total}/{len(panel)}</text>')
        for row, (label, cases) in enumerate(GROUPS):
            y = 124 + 46 * row
            if column == 0:
                parts.append(f'<text x="24" y="{y+16}" font-size="16">{label}</text>')
            values = [panel[k][3] for k in sorted(panel) if k[0] in cases]
            for i, ok in enumerate(values):
                fill = color if ok else "#d7dfe9"
                parts.append(f'<rect x="{x+i*18}" y="{y}" width="14" height="20" rx="3" fill="{fill}"/>')
            parts.append(f'<text x="{x+155}" y="{y+16}" font-size="16">{sum(values)}/{len(values)}</text>')
    return '\n'.join(parts + ["</g></svg>", ""])


if __name__ == "__main__":
    panels = [read(HERE / f"git{v}.csv") for v in (29, 30)]
    for v, panel in enumerate(panels, 29):
        print(v, "turns, observed passing tests, commits, successes", list(map(sum, zip(*panel.values()))))
    (HERE / "delivery.svg").write_text(chart(*panels), encoding="utf-8")

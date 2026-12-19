"""Recompute the paired, deterministic guard panel using only the standard library."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = {"edit": 30, "suite": 18}


def load(path):
    results = {}
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["family", "case", "expected", "actual"]:
            raise ValueError("invalid header")
        for row in reader:
            key = row["family"], row["case"]
            options = {"updated", "refused"} if key[0] == "edit" else {"settled", "open"}
            if (None in row or not key[1] or key in results or key[0] not in SIZES
                    or row["expected"] not in options or row["actual"] not in options | {"wrong"}):
                raise ValueError(f"invalid or duplicate case {key}")
            results[key] = row["expected"], row["actual"]
    for family, n in SIZES.items():
        if sum(k[0] == family for k in results) != n:
            raise ValueError(f"incomplete {family} panel")
    return results


def paired(a, b):
    old, new = load(a), load(b)
    if old.keys() != new.keys() or any(old[k][0] != new[k][0] for k in old):
        raise ValueError("different cases or expected outcomes")
    def score(data, family):
        return sum(expected == actual for (kind, _), (expected, actual) in data.items() if kind == family)
    return {f: (score(old, f), score(new, f)) for f in SIZES}


def draw(results):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="270" viewBox="0 0 800 270" role="img" aria-labelledby="title summary">',
           '<title id="title">Bird Harness · #27 → #28</title>',
           '<desc id="summary">Correct decisions in synthetic checks. ' +
           ' '.join(f'{f} {a} to {b} of {SIZES[f]}.' for f, (a, b) in results.items()) + '</desc>',
           '<rect width="800" height="270" rx="14" fill="#f3f6fa"/>',
           '<g fill="#13243a" font-family="DejaVu Sans, sans-serif">',
           '<text x="24" y="35" font-size="21" font-weight="bold">Bird Harness · #27 → #28</text>',
           '<text x="24" y="60" font-size="15">Correct decisions on 48 synthetic checks · No model calls</text>']
    for i, (name, family) in enumerate([("Line selection", "edit"), ("Test verdicts", "suite")]):
        y = 97 + i * 87
        svg.append(f'<text x="24" y="{y+17}" font-size="17" font-weight="bold">{name}</text>')
        for j, count in enumerate(results[family]):
            pos = y + 32*j
            color = ("#627897", "#00776b")[j]
            svg.extend([f'<text x="191" y="{pos+5}" font-size="16">#{27+j}</text>',
                        f'<rect x="241" y="{pos-12}" width="448" height="21" rx="4" fill="#dde4ee"/>',
                        f'<rect x="241" y="{pos-12}" width="{448*count/SIZES[family]:.2f}" height="21" rx="4" fill="{color}"/>',
                        f'<text x="711" y="{pos+5}" font-size="16" font-weight="bold">{count}/{SIZES[family]}</text>'])
    svg.append('</g></svg>')
    return '\n'.join(svg) + '\n'


if __name__ == "__main__":
    results = paired(HERE / "controls27.csv", HERE / "controls28.csv")
    print(results)
    (HERE / "comparison.svg").write_text(draw(results), encoding="utf-8")

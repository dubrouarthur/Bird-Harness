"""Reproduce the 18 paired cases, keeping them separate from task success."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    data = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            cell = row["command"], row["case"]
            if (cell in data or row["exit"] not in {"0", "1"} or not all(cell)
                    or {row["expected"], row["actual"]} - {"settled", "open"}):
                raise ValueError(f"Bad case {cell}")
            data[cell] = (row["exit"], row["expected"], row["actual"])
    if len(data) != 18:
        raise ValueError("Incomplete panel")
    return data


def paired(a, b):
    old, new = read(a), read(b)
    if old.keys() != new.keys() or any(old[k][:2] != new[k][:2] for k in old):
        raise ValueError("Case, exit or expected verdict changed")
    scores = []
    for kind in ("observed", "constructed"):
        keys = [k for k in old if ((k[0] in ("jest", "vitest") and k[1] in ("skip", "fail", "mixed", "pass"))
                                   == (kind == "observed"))]
        if len(keys) != (8 if kind == "observed" else 10):
            raise ValueError("Unexpected group size")
        scores.append((len(keys), *(sum(t[k][1] == t[k][2] for k in keys) for t in (old, new))))
    return scores


def chart(scores):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="215" viewBox="0 0 800 215" role="img" aria-labelledby="title description">',
             '<title id="title">Bird Harness · #28 → #29</title>',
             '<desc id="description">Correct test verdicts on eight recorded and ten constructed examples. ' +
             ' '.join(f'{a} to {b} of {total}.' for total, a, b in scores) + '</desc>',
             '<rect width="800" height="215" rx="14" fill="#f3f6fa"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#13243a">',
             '<text x="24" y="34" font-weight="bold" font-size="21">Correct test verdicts · #28 → #29</text>',
             '<text x="26" y="65" font-size="15">Recorded Jest and Vitest runs</text>',
             '<text x="415" y="65" font-size="15">Constructed examples, including Cargo</text>']
    for col, (total, old, new) in enumerate(scores):
        x = 26 + col * 389
        for row, count in enumerate([old, new]):
            y = 93 + row * 52
            color = ("#627897", "#00776b")[row]
            parts.append(f'<text x="{x}" y="{y+17}" font-size="16">#{28+row}</text>')
            for i in range(total):
                fill = color if i < count else "#d7dfe9"
                parts.append(f'<rect x="{x+50+24*i}" y="{y}" width="19" height="22" rx="3" fill="{fill}"/>')
            parts.append(f'<text x="{x+296}" y="{y+17}" font-size="16" font-weight="bold">{count}/{total}</text>')
    return '\n'.join(parts + ["</g></svg>", ""])


if __name__ == "__main__":
    scores = paired(HERE / "runners28.csv", HERE / "runners29.csv")
    print(scores)
    (HERE / "runners.svg").write_text(chart(scores), encoding="utf-8")

"""Print fractions over grouped projects. Seeds repeat cases, never enlarge the sample."""

import json
from statistics import mean
from .train import ROOT


def read(file):
    return json.loads((ROOT / file).read_text())


def table():
    mixed = read("mixed.json")
    large = read("scale100.json")
    for section in ("local", "git", "mixed"):
        if section == "mixed":
            group = {k: rows for k, rows in mixed.items() if k != "baseline"}
        else:
            group = read("scale_" + section + ".json")
            group["99892"] = {k: r[section] for k, r in large.items()}
        for size, rows in group.items():
            f = [100 * r["correct"] / r["total"] for r in rows.values()]
            print(
                section,
                size,
                round(mean(f), 2),
                round(min(f), 2),
                round(max(f), 2),
                round(mean(r["macro"] for r in rows.values()) * 100, 2),
            )
    print(
        "history",
        mixed["baseline"]["git_history"]["correct"],
        mixed["baseline"]["git_history"]["total"],
    )


if __name__ == "__main__":
    table()

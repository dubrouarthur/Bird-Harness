"""Show the leaders of a frozen Qwen panel. No score input can publish a candidate."""

import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIGEST = "b136f955ae96d22f043b973e27a44b9a4fe39c21f8aee6e0d159a8051f04944f"
MODEL = "Qwen/Qwen4-35B-A3B-FP8"


def leaders():
    path = HERE / "harness-hub-0.1.19.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Reference data changed")
    with path.open(encoding="utf-8", newline="") as src:
        rows = [r for r in csv.DictReader(src) if r["model"] == MODEL and r["effort"] == "high"]
    if len({r["harness"] for r in rows}) != 25 or len(rows) != 25:
        raise ValueError("Incomplete panel")
    return sorted(rows, key=lambda x: -float(x["macro"]))[:3]


def gaps(bird, controls):
    """Only matched-task differences. Refuse missing tasks and invalid counts."""
    b, n = bird
    if len(b) != 4 or n not in (1, 2, 3):
        raise ValueError("Expected the frozen four-task sample")
    rows = []
    for top in leaders():
        name = top["harness"]
        c, m = controls[name]
        if set(b) != set(c) or m != 3:
            raise ValueError("Reference panel mismatch")
        if any(not isinstance(x, int) or not 0 <= x <= size for a, size in ((b, n), (c, m)) for x in a.values()):
            raise ValueError("Invalid pass count")
        diff = sum(b[k] / n - c[k] / m for k in b) / len(b)
        rows.append({"reference": name, "matched_delta_pp": round(100 * diff, 4)})
    return {"scope": "descriptive subset only", "official_rank": None, "rows": rows}


if __name__ == "__main__":
    print(json.dumps({"reference": MODEL, "effort": "high", "top_three": [
        {"harness": r["harness"], "macro_rate": float(r["macro"])} for r in leaders()
    ], "bird_rank": None}, indent=2))

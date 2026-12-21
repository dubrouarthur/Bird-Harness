"""Reference CPU inference, no network or model server."""

import json
from statistics import median
from time import perf_counter
from pathlib import Path
from .policy import infer

if __name__ == "__main__":
    root = Path(__file__).parent
    weights = json.loads((root / "weights.json").read_text())
    examples = [
        row[-1].split() for row in json.loads((root / "actions.json").read_text())
    ]
    times = []
    for _ in range(11):
        t = perf_counter()
        for i in range(800):
            infer(weights, examples[i % len(examples)][:-1])
        times.append(1e6 * (perf_counter() - t) / 800)
    print("median microseconds per inference", round(median(times), 1))

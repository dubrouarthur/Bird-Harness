"""Reproduce the out-of-project action forecast. No policy selection on this set."""

import json
from math import isclose, isfinite
from .router import ROOT, choose, counts_for, fit_table
from router156.mixed import folds
from router156.scale import SEEDS, summarize


def compare(predictions):
    if set(predictions) != set(map(str, SEEDS)):
        raise ValueError("Wrong set of seeds")
    out = {}
    for seed, observations in predictions.items():
        rows = [[], [], []]
        changed = gains = losses = 0
        data = iter(observations)
        for src, demos, held in folds():
            table = fit_table(demos)
            for task, history, truth in held:
                name, p = next(data, (None, None))
                if (
                    name != task
                    or len(p) != 4
                    or not all(isfinite(x) and 0 <= x <= 1 for x in p)
                    or not isclose(sum(p), 1, abs_tol=1e-6)
                ):
                    raise ValueError("Mismatched or missing predictions")
                counts = counts_for(table, history)
                choices = choose(counts, p)
                for col, value in zip(rows, choices, strict=True):
                    col.append((task, truth, value))
                if choices[0] != choices[2]:
                    changed += 1
                    gains += int(choices[2] == truth)
                    losses += int(choices[0] == truth)
        if list(data):
            raise ValueError("Extra predictions")
        out[seed] = dict(
            zip(("table", "network", "hybrid"), map(summarize, rows), strict=True)
        )
        out[seed].update(changed=changed, gains=gains, losses=losses)
    return out


if __name__ == "__main__":
    report = compare(json.loads((ROOT / "predictions.json").read_text()))
    print("seed    table  net hybrid   changed  +  -     macro(table, net, hybrid)")
    for seed, d in report.items():
        methods = [d[x] for x in ("table", "network", "hybrid")]
        print(
            seed,
            *[x["correct"] for x in methods],
            d["changed"],
            d["gains"],
            d["losses"],
            *[x["macro"] for x in methods],
        )

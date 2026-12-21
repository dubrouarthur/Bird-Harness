"""Exploratory leave-one-project-out after diagnosing transfer.

Retain successful Git demonstrations from other projects only. Test all
graded H154/H155 Git traces, including unsuccessful submissions.
"""

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from .scale import evaluate, summarize, SEEDS, SIZES
from .scale100 import SHAPE
from .train import ROOT, load
from .policy import label


def folds():
    src = load("actions.json")
    demos = load("demonstrations.json")
    target = load("transfer.json")
    for t in sorted({e[0] for e in target}):
        other = [e for e in demos if e[0] != t]
        test = [e for e in target if e[0] == t]
        if t in {r[0] for r in src + other}:
            raise ValueError("Project overlap")
        yield src, other, test


def one(args):
    shape, seed = args
    rows = []
    for src, other, test in folds():
        rows.extend(evaluate(src + other, test, shape, seed))
    report = summarize(rows)
    p = sum((a + 1) * b for a, b in zip(shape, shape[1:]))
    print(p, seed, report["correct"], flush=True)
    return str(p), str(seed), report


def baselines():
    from .train import state

    report = {}
    for mode in ("all", "git", "git_history"):
        pred = []
        for src, other, test in folds():
            fit = other if mode != "all" else src + other
            table = defaultdict(Counter)
            detail = defaultdict(Counter)
            for t, h, k in fit:
                table[state(h)][k] += 1
                detail[state(h), label(h[-2]) if len(h) > 1 else -1][k] += 1
            for t, h, k in test:
                row = (
                    detail.get((state(h), label(h[-2]) if len(h) > 1 else -1))
                    if mode == "git_history"
                    else None
                )
                counts = row or table.get(state(h)) or Counter(y for _, _, y in fit)
                pred.append((t, k, counts.most_common(1)[0][0]))
        report[mode] = summarize(pred)
    return report


if __name__ == "__main__":
    out = {"baseline": baselines()}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for p, seed, stats in pool.map(
            one, [(shape, seed) for shape in (*SIZES, SHAPE) for seed in SEEDS]
        ):
            out.setdefault(p, {})[seed] = stats
    (ROOT / "mixed.json").write_text(json.dumps(out, indent=2) + "\n")

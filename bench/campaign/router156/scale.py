"""Predeclared 16-128-64-4 vs 16-12-4. No model selection on the Git set."""

import json
import sys
import numpy as np
from .train import array, load, ROOT, SEED
from .policy import features
from math import tanh

SEEDS = (156, 347, 598, 791, 911)
SIZES = ((16, 12, 4), (16, 128, 64, 4))


def fit(data, shape, seed):
    x, y = array(data)
    rng = np.random.default_rng(seed)
    # Use the original initialization at 12 units. Adjust for the larger fan-in.
    ws = [
        rng.normal(0, 0.24 if shape == SIZES[0] else (2 / (a + b)) ** 0.5, (a, b))
        for a, b in zip(shape, shape[1:])
    ]
    bs = [np.zeros(k) for k in shape[1:]]
    truth = np.eye(4)[y]
    for _ in range(450):
        hidden = [x]
        for w, b in zip(ws[:-1], bs[:-1]):
            hidden.append(np.tanh(hidden[-1] @ w + b))
        z = hidden[-1] @ ws[-1] + bs[-1]
        p = np.exp(z - z.max(1, keepdims=True))
        d = (p / p.sum(1, keepdims=True) - truth) / len(y)
        for j in reversed(range(len(ws))):
            if j:
                u = (d @ ws[j].T) * (1 - hidden[j] ** 2)
            ws[j] -= 0.22 * (hidden[j].T @ d + 0.002 * ws[j])
            bs[j] -= 0.22 * d.sum(0)
            if j:
                d = u
    return [(a.round(9), b.round(9)) for a, b in zip(ws, bs)]


def logits(weights, x):
    for w, b in weights[:-1]:
        x = np.tanh(x @ w + b)
    return x @ weights[-1][0] + weights[-1][1]


def export(weights):
    return [[w.T.tolist(), b.tolist()] for w, b in weights]


def pure(weights, history):
    x = features(history)
    for i, (mat, bias) in enumerate(weights):
        y = [
            offset + sum(a * b for a, b in zip(row, x, strict=True))
            for row, offset in zip(mat, bias, strict=True)
        ]
        x = [tanh(z) for z in y] if i < len(weights) - 1 else y
    return x


def evaluate(training, test, shape, seed):
    if {r[0] for r in training} & {r[0] for r in test}:
        raise ValueError("Overlap")
    weights = fit(training, shape, seed)
    pred = logits(weights, array(test)[0]).argmax(axis=1)
    return [(t, int(y), int(k)) for (t, _, y), k in zip(test, pred, strict=True)]


def summarize(pred):
    projects = sorted({p[0] for p in pred})
    hits = lambda g: sum(y == p for _, y, p in g)
    groups = [[x for x in pred if x[0] == t] for t in projects]
    return {
        "correct": hits(pred),
        "total": len(pred),
        "macro": round(sum(hits(g) / len(g) for g in groups) / len(groups), 6),
        "per_project": {g[0][0]: [hits(g), len(g)] for g in groups},
    }


def run(test_git=False):
    data = load("actions.json")
    test = load("transfer.json") if test_git else None
    splits = sorted({r[0] for r in data})
    out = {}
    for shape in SIZES:
        params = sum((a + 1) * b for a, b in zip(shape, shape[1:]))
        out[str(params)] = {}
        for seed in SEEDS:
            if test_git:
                pred = evaluate(data, test, shape, seed)
            else:
                pred = []
                for t in splits:
                    pred.extend(
                        evaluate(
                            [r for r in data if r[0] != t],
                            [r for r in data if r[0] == t],
                            shape,
                            seed,
                        )
                    )
            stats = summarize(pred)
            out[str(params)][str(seed)] = stats
            print(
                params,
                seed,
                stats["correct"],
                stats["total"],
                stats["macro"],
                flush=True,
            )
    return out


if __name__ == "__main__":
    git = "--git" in sys.argv
    results = run(git)
    name = "scale_git.json" if git else "scale_local.json"
    (ROOT / name).write_text(json.dumps(results, indent=2) + "\n")
    if not git:
        data = load("actions.json")
        w = export(fit(data, SIZES[1], SEED))
        (ROOT / "weights_10k.json").write_text(
            json.dumps(w, separators=(",", ":")) + "\n"
        )

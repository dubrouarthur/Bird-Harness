"""Grouped validation. Run as python -m router156.train with numpy, one BLAS thread."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np

from .policy import features, label, infer, LABELS

ROOT = Path(__file__).parent
SEED = 156
NAMES = ("majority", "rule", "transition", "mlp")


def load(name):
    rows = json.loads((ROOT / name).read_text())
    seen = set()
    events = []
    for task, arm, i, encoded in rows:
        if (task, arm, i) in seen:
            raise ValueError("Repeat")
        seen.add((task, arm, i))
        groups = encoded.split()
        for turn in range(1, len(groups)):
            history = groups[:turn]
            events.append((task, history, label(groups[turn])))
    return events


def array(events):
    return np.asarray([features(hist) for _, hist, _ in events]), np.asarray(
        [k for _, _, k in events]
    )


def fit(events):
    # Entirely fit on the supplied projects. No features from the held-out history.
    x, y = array(events)
    rng = np.random.default_rng(SEED)
    w = rng.normal(0, 0.24, (16, 12))
    b = np.zeros(12)
    v = rng.normal(0, 0.24, (12, 4))
    c = np.zeros(4)
    truth = np.eye(4)[y]
    for _ in range(450):
        h = np.tanh(x @ w + b)
        z = h @ v + c
        p = np.exp(z - z.max(1, keepdims=True))
        d = (p / p.sum(1, keepdims=True) - truth) / len(y)
        u = (d @ v.T) * (1 - h * h)
        w -= 0.22 * (x.T @ u + 0.002 * w)
        b -= 0.22 * u.sum(0)
        v -= 0.22 * (h.T @ d + 0.002 * v)
        c -= 0.22 * d.sum(0)
    return [a.round(9).tolist() for a in (w.T, b, v.T, c)]


def state(history):
    return label(history[-1]), any("w" in g for g in history)


def rule(history):
    # Descriptive baseline only. An exit code is not a verification.
    last, edited = state(history)
    if last == 0:
        return 2 if edited else 1
    if last == 1:
        return 2
    if last == 2:
        return 3 if edited and history[-1] == "x" else 0
    return 2


def predict(train, test):
    if {t for t, _, _ in train} & {t for t, _, _ in test}:
        raise ValueError("Cross-project leakage")
    weights = fit(train)
    mode = Counter(k for _, _, k in train).most_common(1)[0][0]
    freq = defaultdict(Counter)
    for _, hist, k in train:
        freq[state(hist)][k] += 1
    out = []
    for task, hist, k in test:
        dist = infer(weights, hist)
        pred = max(range(4), key=lambda i: dist[LABELS[i]])
        table = freq.get(state(hist))
        transition = table.most_common(1)[0][0] if table else mode
        out.append((task, k, (mode, rule(hist), transition, pred)))
    return out


def scores(preds):
    tasks = sorted({t for t, _, _ in preds})

    def hits(s, i):
        return sum(pred[i] == k for _, k, pred in s)

    groups = [[r for r in preds if r[0] == t] for t in tasks]
    return {
        "events": len(preds),
        "projects": len(tasks),
        "by_model": {
            n: {
                "hits": hits(preds, i),
                "macro": round(
                    sum(hits(g, i) / len(g) for g in groups) / len(groups), 6
                ),
            }
            for i, n in enumerate(NAMES)
        },
        "mlp_confusion": [
            [sum(k == i and pp[-1] == j for _, k, pp in preds) for j in range(4)]
            for i in range(4)
        ],
        "paired_vs_transition": [
            sum(
                (hits(g, 3) > hits(g, 2)) - (hits(g, 3) < hits(g, 2)) == d
                for g in groups
            )
            for d in (1, 0, -1)
        ],
    }


def run():
    local = load("actions.json")
    tasks = sorted({t for t, _, _ in local})
    cv = []
    for held in tasks:
        cv.extend(
            predict(
                [r for r in local if r[0] != held], [r for r in local if r[0] == held]
            )
        )
    w = fit(local)
    result = {"local": scores(cv)}
    if (ROOT / "transfer.json").exists():
        transfer = load("transfer.json")
        result["git"] = scores(predict(local, transfer))
    return w, result


if __name__ == "__main__":
    w, res = run()
    (ROOT / "weights.json").write_text(json.dumps(w, separators=(",", ":")) + "\n")
    (ROOT / "metrics.json").write_text(json.dumps(res, indent=2) + "\n")
    for key, v in res.items():
        print(key, v)

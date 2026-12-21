"""Restricted CPU prediction. Does not see tool arguments, task text or results."""

from math import exp, tanh

LABELS = ("read", "edit", "run", "other")
ALPHABET = frozenset("rwxeufo")


def label(group):
    if group == "-":
        return 3
    if (
        not isinstance(group, str)
        or not 1 <= len(group) <= 12
        or not set(group) <= ALPHABET
    ):
        raise ValueError("Unknown event")
    return {"r": 0, "w": 1, "x": 2, "e": 2, "u": 2}.get(group[0], 3)


def features(history):
    if not history or len(history) > 512:
        raise ValueError("Expected one bounded prefix")
    kinds = [label(g) for g in history]
    prev = kinds[-2] if len(kinds) > 1 else -1
    last = history[-1]
    cut = max((i for i, g in enumerate(history) if "w" in g), default=-1)
    tail = history[cut + 1 :]
    return (
        [float(kinds[-1] == i) for i in range(4)]
        + [float(prev == i) for i in range(4)]
        + [
            float(cut >= 0),
            min(1, len(history) / 12),
            float("r" in last),
            float("e" in last),
            float("f" in last),
            float(len(last) > 1),
            min(1, sum("x" in g for g in tail) / 3),
            float(any("e" in g or "u" in g for g in tail)),
        ]
    )


def infer(weights, history):
    """Pure Python reference, history contains only sanitized request categories."""

    def layer(x, w, b):
        return [
            offset + sum(v * c for v, c in zip(x, row, strict=True))
            for row, offset in zip(w, b, strict=True)
        ]

    w1, b1, w2, b2 = weights
    hidden = [tanh(v) for v in layer(features(history), w1, b1)]
    logits = layer(hidden, w2, b2)
    if len(logits) != len(LABELS):
        raise ValueError("Invalid classifier")
    peak = max(logits)
    scores = [exp(v - peak) for v in logits]
    return dict(zip(LABELS, [v / sum(scores) for v in scores], strict=True))

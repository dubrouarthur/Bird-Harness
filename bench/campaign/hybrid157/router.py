"""Offline next-action predictions from coded, strictly preceding requests only."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from router156.policy import LABELS, features, label
from router156.scale import logits
from router156.scale100 import SHAPE
from router156.train import load, state

ROOT = Path(__file__).parent
# Includes two projects without positive demonstrations. Never derive a path
# from an arbitrary identifier, or consult the evaluation rows at inference.
PROJECTS = frozenset(("alarms", "bridges", "fare", "roster", "ruleset", "savepoints", "transfers", "wallclock"))


def _detail(history):
    return state(history), label(history[-2]) if len(history) > 1 else -1


def fit_table(other):
    """Preserve demonstration order so tied counts match git_history."""
    detail, coarse, prior = defaultdict(Counter), defaultdict(Counter), Counter()
    for _, history, action in other:
        key = _detail(history)
        detail[key][action] += 1
        coarse[key[0]][action] += 1
        prior[action] += 1
    if not prior:
        raise ValueError("No training examples")
    return detail, coarse, prior


def counts_for(table, history) -> Counter:
    detail, coarse, prior = table
    key = _detail(history)
    return detail.get(key) or coarse.get(key[0]) or prior


def choose(counts, probs) -> tuple[int, int, int]:
    """Two neural pseudo-observations, independent of the held-out project."""
    classes = range(len(LABELS))
    return (
        counts.most_common(1)[0][0],
        max(classes, key=probs.__getitem__),
        max(classes, key=lambda k: counts[k] + 2 * float(probs[k])),
    )


def _weights(path):
    shapes = [s for a, b in zip(SHAPE, SHAPE[1:]) for s in ((a, b), (b,))]
    keys = [f"arr_{i}" for i in range(len(shapes))]
    with np.load(path, allow_pickle=False) as archive:
        if sorted(archive.files) != keys:
            raise ValueError("Unexpected weight archive members")
        arrays = [archive[key] for key in keys]
    for x, shape in zip(arrays, shapes, strict=True):
        if x.shape != shape or x.dtype != np.dtype("<f4") or not np.isfinite(x).all():
            raise ValueError("Invalid FP32 layer")
    return list(zip(arrays[::2], arrays[1::2], strict=True))


def _probabilities(weights, history):
    z = logits(weights, np.asarray(features(history), dtype=np.float32))
    p = np.exp(z - z.max())
    if not np.isfinite(p).all():
        raise ValueError("Invalid scores")
    return p / p.sum()


def make_router(exclude=None):
    """Select the matched fold for evaluation, or all demonstrations for new projects."""
    if exclude is not None and (type(exclude) is not str or exclude not in PROJECTS):
        raise ValueError("Unknown held-out project")
    path = "cpu157.npz" if exclude is None else f"omit_{exclude}.npz"
    weights = _weights(ROOT / path)
    table = fit_table(row for row in load("demonstrations.json") if row[0] != exclude)

    def route(history: tuple[str, ...]) -> tuple[str, str, str]:
        if not isinstance(history, tuple):
            raise ValueError("Expected a tuple of coded request groups")
        probs = _probabilities(weights, history)
        predictions = choose(counts_for(table, history), probs)
        return tuple(LABELS[i] for i in predictions)

    return route

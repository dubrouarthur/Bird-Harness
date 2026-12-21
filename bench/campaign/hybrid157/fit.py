"""Generate out-of-project predictions once. No external services or agent trajectories."""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from router156.mixed import folds
from router156.train import load, array
from router156.scale import fit, logits, SEEDS
from router156.scale100 import SHAPE

ROOT = Path(__file__).parent


def export(path, w):
    np.savez(path, *[a.astype("<f4") for pair in w for a in pair])


def candidate(seed):
    rows = []
    for src, extra, held in folds():
        t = held[0][0]
        if {x[0] for x in held} != {t} or any(x[0] == t for x in src + extra):
            raise ValueError("project overlap")
        w = fit(src + extra, SHAPE, seed)
        if seed == SEEDS[0]:
            export(ROOT / ("omit_" + t + ".npz"), w)
        z = logits(w, array(held)[0])
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        for (project, h, k), probs in zip(held, p, strict=True):
            rows.append([project, probs.round(8).tolist()])
    print("finished", seed, len(rows), flush=True)
    return str(seed), rows


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        out = dict(pool.map(candidate, SEEDS))
    (ROOT / "predictions.json").write_text(
        json.dumps(out, separators=(",", ":")) + "\n"
    )
    export(
        ROOT / "cpu157.npz",
        fit(load("actions.json") + load("demonstrations.json"), SHAPE, SEEDS[0]),
    )

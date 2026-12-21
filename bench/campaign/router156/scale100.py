"""CPU-only larger model. Identical grouped split, loss, seeds and training steps."""

from . import scale as s
from .train import load, ROOT, SEED
import numpy as np
import json
from concurrent.futures import ProcessPoolExecutor

SHAPE = (16, 384, 240, 4)


def one(seed):
    train = load("actions.json")
    projects = sorted({r[0] for r in train})
    validation = []
    for t in projects:
        validation.extend(
            s.evaluate(
                [r for r in train if r[0] != t],
                [r for r in train if r[0] == t],
                SHAPE,
                seed,
            )
        )
    external = s.evaluate(train, load("transfer.json"), SHAPE, seed)
    cv, git = s.summarize(validation), s.summarize(external)
    print(seed, cv["correct"], git["correct"], flush=True)
    return str(seed), {"local": cv, "git": git}


def main():
    with ProcessPoolExecutor(max_workers=3) as pool:
        out = dict(pool.map(one, s.SEEDS))
    (ROOT / "scale100.json").write_text(json.dumps(out, indent=2) + "\n")
    weights = s.fit(load("actions.json"), SHAPE, SEED)
    arrays = [a.astype("<f4") for pair in weights for a in pair]
    assert sum(x.size for x in arrays) == 99892
    np.savez(ROOT / "weights_100k.npz", *arrays)


if __name__ == "__main__":
    main()

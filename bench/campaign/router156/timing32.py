"""Steady state, batch one, same NumPy FP32 path for all three networks."""

from pathlib import Path
import json
import numpy as np
from .scale import logits
from .policy import features
from .latency import measure

ROOT = Path(__file__).parent


def networks():
    for file in ("weights.json", "weights_10k.json"):
        w = json.loads((ROOT / file).read_text())
        if file == "weights.json":
            w = [w[:2], w[2:]]
        yield [
            (
                np.ascontiguousarray(np.asarray(a, dtype=np.float32).T),
                np.asarray(b, dtype=np.float32),
            )
            for a, b in w
        ]
    with np.load(ROOT / "weights_100k.npz", allow_pickle=False) as box:
        yield [(box[f"arr_{i}"], box[f"arr_{i + 1}"]) for i in (0, 2, 4)]


def predict(model, h):
    return int(logits(model, np.asarray(features(h), dtype=np.float32)).argmax())


if __name__ == "__main__":
    histories = [
        r[-1].split()[:-1] for r in json.loads((ROOT / "actions.json").read_text())
    ]
    for net in networks():
        print(
            sum(a.nbytes + b.nbytes for a, b in net),
            measure(lambda h: predict(net, h), histories),
        )

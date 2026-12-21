"""Time one prediction on CPU with feature extraction and preloaded weights."""

from pathlib import Path
import json, time, statistics
import numpy as np
from .policy import features
from .scale import logits, pure

ROOT = Path(__file__).parent


def measure(fn, examples):
    times = []
    for _ in range(11):
        started = time.perf_counter()
        for j in range(500):
            fn(examples[j % len(examples)])
        times.append((time.perf_counter() - started) * 1e6 / 500)
    return round(statistics.median(times), 2)


def run():
    histories = [
        r[-1].split()[:-1] for r in json.loads((ROOT / "actions.json").read_text())
    ]
    compact = json.loads((ROOT / "weights.json").read_text())
    for k, w in [
        (256, [compact[:2], compact[2:]]),
        (10692, json.loads((ROOT / "weights_10k.json").read_text())),
    ]:
        net = [(np.array(layer).T, np.array(bias)) for layer, bias in w]

        def array_eval(h):
            return logits(net, np.asarray(features(h))).argmax()

        def pure_eval(h):
            values = pure(w, h)
            return values.index(max(values))

        assert all(array_eval(h) == pure_eval(h) for h in histories)
        print(
            k,
            "NumPy µs",
            measure(array_eval, histories),
            "Python µs",
            measure(pure_eval, histories),
        )


if __name__ == "__main__":
    run()

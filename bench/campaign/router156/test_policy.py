import json
from pathlib import Path
from math import isclose

import pytest

from .policy import features, infer, LABELS

HERE = Path(__file__).parent


def test_feature_shape_rejects_raw_text():
    assert len(features(["xr", "w", "e"])) == 16
    for invalid in ([], ["x", "read a file"], ["secret"], [""], ["g"], ["x"] * 513):
        with pytest.raises(ValueError):
            features(invalid)


def test_network_shape_and_probabilities():
    network = json.loads((HERE / "weights.json").read_text())
    w, b, v, c = network
    assert len(w) == len(b) == 12 and all(len(row) == 16 for row in w)
    assert len(v) == len(c) == 4 and all(len(row) == 12 for row in v)
    for profile in ("actions", "transfer"):
        for name, arm, attempt, codes in json.loads(
            (HERE / (profile + ".json")).read_text()
        ):
            groups = codes.split()
            for i in range(1, len(groups)):
                scores = infer(network, groups[:i])
                assert tuple(scores) == LABELS and isclose(sum(scores.values()), 1)
                assert all(0 <= x <= 1 for x in scores.values())


def test_no_project_leakage():
    pytest.importorskip("numpy")
    from .train import load, predict

    train = load("actions.json")
    transfer = load("transfer.json")
    assert len({e[0] for e in train}) == 10
    assert not {e[0] for e in transfer}.intersection(e[0] for e in train)
    with pytest.raises(ValueError):
        predict(train, [train[0]])
    # First step never uses unobserved events, score or stop reason.
    assert all(len(history) > 0 for _, history, _ in train + transfer)


def test_metrics_reproduce():
    pytest.importorskip("numpy")
    import numpy as np
    from .train import run

    weights, results = run()
    assert results == json.loads((HERE / "metrics.json").read_text())
    expected = json.loads((HERE / "weights.json").read_text())
    for left, right in zip(weights, expected, strict=True):
        np.testing.assert_allclose(left, right, atol=1e-8)


def test_large_network_against_grouped_predictions():
    np = pytest.importorskip("numpy")
    from .train import load, array, SEED
    from .scale import SIZES, logits, pure, fit, export, summarize, run

    weights = json.loads((HERE / "weights_10k.json").read_text())
    assert sum(len(r) for layer, bias in weights for r in [*layer, bias]) == 10692
    network = fit(load("actions.json"), SIZES[1], SEED)
    for (left, b), (right, d) in zip(weights, export(network), strict=True):
        np.testing.assert_allclose(left, right, atol=1e-8)
        np.testing.assert_allclose(b, d, atol=1e-8)
    target = load("transfer.json")
    arr = logits(network, array(target)[0])
    observed = [pure(weights, h) for _, h, _ in target]
    np.testing.assert_allclose(observed, arr, atol=1e-8)
    summary = summarize(
        [(t, y, int(z.argmax())) for (t, _, y), z in zip(target, arr, strict=True)]
    )
    assert (
        json.loads((HERE / "scale_git.json").read_text())["10692"][str(SEED)] == summary
    )
    assert run(True) == json.loads((HERE / "scale_git.json").read_text())


def test_full_fp32_snapshots_match_published_seed():
    np = pytest.importorskip("numpy")
    from .timing32 import networks, predict
    from .train import load
    from .scale import summarize

    git = load("transfer.json")
    for w, params in zip(networks(), (256, 10692, 99892), strict=True):
        assert sum(a.nbytes + b.nbytes for a, b in w) == 4 * params
        assert all(np.isfinite(a).all() and np.isfinite(b).all() for a, b in w)
        preds = [(t, y, predict(w, x)) for t, x, y in git]
        if params == 99892:
            expected = json.loads((HERE / "scale100.json").read_text())["156"]["git"]
        else:
            expected = json.loads((HERE / "scale_git.json").read_text())[str(params)][
                "156"
            ]
        assert summarize(preds) == expected


def test_mixed_holds_out_the_complete_project():
    pytest.importorskip("numpy")
    from .mixed import folds, baselines
    from .train import load

    test_count = 0
    for original, extra, held in folds():
        assert not {r[0] for r in original + extra}.intersection(r[0] for r in held)
        assert len({r[0] for r in held}) == 1
        test_count += len(held)
    assert test_count == len(load("transfer.json")) == 286
    assert baselines() == json.loads((HERE / "mixed.json").read_text())["baseline"]

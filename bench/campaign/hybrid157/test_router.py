"""Check the frozen router against project-disjoint predictions, without retraining."""

from collections import Counter
from io import BytesIO
import json

import pytest

np = pytest.importorskip("numpy")

from router156.mixed import folds
from router156.policy import LABELS
from router156.scale import SEEDS, summarize
from router156.train import ROOT as DATA, load

from . import router


def test_held_out_predictions_and_aggregate():
    frozen = json.loads((router.ROOT / "predictions.json").read_text())
    expected = iter(frozen[str(SEEDS[0])])
    rows = [[], [], []]
    for local, demos, held in folds():
        name = held[0][0]
        assert {r[0] for r in held} == {name}
        assert not any(r[0] == name for r in local + demos)
        route = router.make_router(name)
        table = router.fit_table(demos)
        weights = router._weights(router.ROOT / f"omit_{name}.npz")
        for project, history, actual in held:
            reference, probs = next(expected)
            assert project == reference
            p = router._probabilities(weights, history)
            assert p.dtype == np.float32 and abs(p.sum() - 1) < 1e-6
            np.testing.assert_allclose(p, probs, atol=1e-6, rtol=0)
            predicted = route(tuple(history))
            counts = router.counts_for(table, history)
            assert predicted == tuple(LABELS[i] for i in router.choose(counts, probs))
            for group, value in zip(rows, predicted, strict=True):
                group.append((project, actual, LABELS.index(value)))
    assert next(expected, None) is None
    summary = [summarize(group) for group in rows]
    prior = json.loads((DATA / "mixed.json").read_text())
    assert summary[0] == prior["baseline"]["git_history"]
    assert summary[1] == prior["99892"][str(SEEDS[0])]
    assert [r["correct"] for r in summary] == [213, 174, 213]
    assert [r["total"] for r in summary] == [286] * 3


def test_no_evaluation_rows_used_and_exact_fold(monkeypatch):
    demos = load("demonstrations.json")
    fit, weights = router.fit_table, router._weights
    for fold in [None, *sorted(router.PROJECTS)]:
        def source(name):
            assert name == "demonstrations.json"
            return demos

        def train(rows):
            rows = list(rows)
            assert rows == [r for r in demos if r[0] != fold]
            return fit(rows)

        def check(path):
            assert path.name == ("cpu157.npz" if fold is None else f"omit_{fold}.npz")
            return weights(path)

        monkeypatch.setattr(router, "load", source)
        monkeypatch.setattr(router, "fit_table", train)
        monkeypatch.setattr(router, "_weights", check)
        assert len(router.make_router(fold)(("x", "rr"))) == 3


def test_insertion_order_backoff_and_hybrid():
    table = router.fit_table([
        ("a", ["x", "r"], 2), ("a", ["x", "r"], 0),
        ("b", ["r", "r"], 1), ("b", ["r", "r"], 1),
    ])
    detail = router.counts_for(table, ("x", "r"))
    assert detail == Counter({0: 1, 2: 1})
    assert router.counts_for(table, ("o", "r")) == Counter({0: 1, 2: 1, 1: 2})
    assert router.counts_for(table, ("w",)) == Counter({0: 1, 2: 1, 1: 2})
    assert router.choose(detail, [0.3, 0.1, 0.1, 0.5]) == (2, 3, 0)
    assert router.choose(Counter({0: 1}), [0.1, 0.7, 0.1, 0.1]) == (0, 1, 1)


def test_reject_invalid_names_and_raw_history():
    for name in ("", "Transfers", "alarms.npz", "../alarms", "alarms ", False, []):
        with pytest.raises(ValueError):
            router.make_router(name)
    route = router.make_router()
    for invalid in ((), "w", ("read lib.py",), ("-", "unknown"), ("r",) * 513):
        with pytest.raises(ValueError):
            route(invalid)


@pytest.mark.parametrize("bad", ["object", "shape", "dtype", "infinite", "missing", "extra"])
def test_refuse_invalid_weight_archives(bad):
    arrays = [x for pair in router._weights(router.ROOT / "cpu157.npz") for x in pair]
    if bad == "object":
        arrays[0] = np.asarray([None], dtype=object)
    elif bad == "shape":
        arrays[0] = arrays[0].T
    elif bad == "dtype":
        arrays[-1] = arrays[-1].astype(np.float64)
    elif bad == "infinite":
        arrays[2][0, 0] = np.inf
    elif bad == "missing":
        arrays.pop()
    else:
        arrays.append(arrays[-1])
    archive = BytesIO()
    np.savez(archive, *arrays)
    archive.seek(0)
    with pytest.raises(ValueError):
        router._weights(archive)

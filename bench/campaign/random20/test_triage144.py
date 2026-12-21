"""Coverage and admission tests. No provider access or remote execution."""

import io
import json

import pytest
from random20 import admission144, triage144


def test_action_comparison_respects_the_two_denominators():
    traces = dict(triage144.public())
    assert traces["deepseek-harness"] == {
        "graded": 6,
        "passed": 6,
        "retested": 6,
        "both": 6,
        "n_go": 95,
        "failed": 25,
        "ok_footer": 53,
    }
    assert traces["openhands-sdk"] == {
        "graded": 6,
        "passed": 5,
        "retested": 6,
        "both": 5,
        "n_go": 76,
        "failed": 32,
        "ok_footer": 38,
    }
    assert traces["slot18-solved"]["retested"] == 26
    assert traces["slot18-unsolved"]["retested"] == 2
    bird = dict(triage144.bird())
    assert sum(r["observed"] for r in bird.values()) == 53
    assert sum(r["graded"] for r in bird.values()) == 59
    assert sum(r["mixed"] for r in bird.values()) == 7
    assert bird[139]["later_green"] == [12, 18]
    assert bird[139]["solved_mixed"] == 1


WINDOW = dict.fromkeys(("job_until", "inference_until", "sandbox_until"), 1001)
WINDOW.update(setup_s=60, agent_s=600, grader_s=180, cleanup_s=60)


@pytest.mark.parametrize("key", WINDOW)
@pytest.mark.parametrize("bad", [0, None, True, 1.0, -1, "1001"])
def test_window_fails_closed(key, bad):
    assert not admission144.fits({**WINDOW, key: bad}, now=100)
    assert not admission144.fits({k: v for k, v in WINDOW.items() if k != key}, now=100)


@pytest.mark.parametrize("first", ["job_until", "inference_until", "sandbox_until"])
def test_new_slot_gets_the_full_duration_or_is_deferred(first):
    assert admission144.fits(WINDOW, now=100)
    assert not admission144.fits({**WINDOW, first: 1000}, now=100)
    assert not admission144.fits(WINDOW, now=101)


def test_guard_logs_no_untrusted_fields(monkeypatch, capsys):
    monkeypatch.setattr(admission144.time, "time", lambda: 100)
    payload = json.dumps(WINDOW)
    assert admission144.check(io.StringIO(payload)) == 0
    for rejected in [
        payload[:-1] + ', "setup_s": 1}',
        "bad",
        payload + "x" * 1500,
        json.dumps({**WINDOW, "unexpected": "sentinel"}),
        "[]",
    ]:
        assert admission144.check(io.StringIO(rejected)) == 75
    out, err = capsys.readouterr()
    assert not out and err.splitlines() == ["defer before provisioning"] * 5

"""Partial text must never count as a successful answer solely because retries ran out."""

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("cut", ["length", "max_tokens"])
@pytest.mark.parametrize("pieces", [1, 2, 3])
def test_text_continuation(cut, pieces, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []

    def send(payload, timeout):
        i = len(calls)
        calls.append(i)
        assert i < 3
        message = {"content": ("First piece.", "Second piece.", "Third piece.")[i]}
        return {"choices": [{"message": message, "finish_reason": cut if i < pieces else "stop"}]}

    out = cli.session("Describe a mock code review.", model="fixture", effort="high", prefix=[], transport=send)
    assert len(calls) == min(pieces + 1, 3)
    assert "First piece." in out["answer"]
    assert "Second piece." in out["answer"]
    assert ("Third piece." in out["answer"]) == (pieces >= 2)
    if pieces < 3:
        assert out["stop"] == "answer"
        assert not out["outstanding"]
    else:
        assert out["stop"] == "budget"
        assert "incomplete" in out["outstanding"].lower()
        assert "incomplete" in out["answer"].lower()

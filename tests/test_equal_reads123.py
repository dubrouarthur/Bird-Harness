"""Equivalent bounded and implicit reads may share a single model-visible body."""
import json

import pytest

from birds import standalone as cli


TEXT = "".join(f"value_{n:03} = 'synthetic data for row {n:03}'\n" for n in range(1, 121))
OPEN = {"path": "sample.py"}
RANGE = {**OPEN, "start": 1, "to_line": 120}


def simulate(tmp_path, monkeypatch, reads, *, content=TEXT, cache=(0, 0), between=None, readonly=False):
    monkeypatch.chdir(tmp_path)
    for name in ("sample.py", "other.py"):
        (tmp_path / name).write_text(content)
    requests = []

    def transport(payload, timeout):
        index = len(requests)
        requests.append(payload)
        if index == 1 and between:
            between(tmp_path)
        if index < len(reads):
            call = {"id": f"read{index}", "type": "function",
                    "function": {"name": "project_read", "arguments": json.dumps(reads[index])}}
            choice = {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
        else:
            choice = {"message": {"content": "Inspected."}, "finish_reason": "stop"}
        usage = {"prompt_tokens": 4000, "completion_tokens": 40}
        if index < len(cache) and cache[index] is not None:
            usage["cached_tokens"] = cache[index]
        return {"choices": [choice], "usage": usage}

    trace = tmp_path.parent / f"{tmp_path.name}.json"
    out = cli.session("Inspect the files.", model="fixture", effort="high", prefix=[], transport=transport,
                      trajectory=trace, read_only=readonly)
    assert out["stop"] == "answer" and out["calls"] == len(reads)
    assert out["provider_requests"] == len(requests)
    if not between:
        assert len(requests) == len(reads) + 1
    observed = [s["observation"]["results"][0]["content"] for s in json.loads(trace.read_text())["steps"]
                if "observation" in s]
    visible = [[m["content"] for m in r["messages"] if m["role"] == "tool"] for r in requests]
    return visible, observed


@pytest.mark.parametrize("reads", [[RANGE, OPEN], [OPEN, RANGE], [OPEN, {**RANGE, "to_line": 900}]])
@pytest.mark.parametrize("readonly", [True, False])
def test_identical_page_only_shortens_the_model_copy(tmp_path, monkeypatch, reads, readonly):
    views, receipts = simulate(tmp_path, monkeypatch, reads, readonly=readonly)
    assert receipts[0] == receipts[1] and "value_120" in receipts[0]
    assert views[1][0] == views[2][1] and "value_120" in views[2][1]
    assert len(views[2][0]) < 160 and "value_001" not in views[2][0]


@pytest.mark.parametrize("cache", [(1, 0), (0, 100), (0, None), (None, 0), (0, False)])
def test_cache_unknown_or_active_keeps_both(tmp_path, monkeypatch, cache):
    views, _ = simulate(tmp_path, monkeypatch, [RANGE, OPEN], cache=cache)
    assert views[-1][0] == views[-1][1] and "value_001" in views[-1][0]


def test_another_revision_with_identical_text_keeps_both(tmp_path, monkeypatch):
    views, _ = simulate(tmp_path, monkeypatch, [OPEN, RANGE],
                        between=lambda folder: (folder / "other.py").write_text("changed\n"))
    assert views[-1][0] == views[-1][1] and "value_120" in views[-1][0]


@pytest.mark.parametrize("second", [{"path": "other.py"}, {"path": "./sample.py"}, {**OPEN, "start": 3}])
def test_other_path_or_range_keeps_both(tmp_path, monkeypatch, second):
    views, _ = simulate(tmp_path, monkeypatch, [RANGE, second])
    assert "value_001" in views[-1][0] and "value_120" in views[-1][1]


@pytest.mark.parametrize("text,marker", [
    (TEXT + "api_key=syntheticCredential\n", "[REDACTED]"),
    (TEXT * 3, "Next page: project_read"),
    ("x" * 15000 + "\n" + TEXT, "[line clipped"),
    (TEXT + "Warning: inspect this\n", "Warning:"),
])
def test_redacted_partial_or_diagnostic_pages_never_collapse(tmp_path, monkeypatch, text, marker):
    views, _ = simulate(tmp_path, monkeypatch, [OPEN, {**RANGE, "to_line": 500}], content=text)
    assert views[-1][0] == views[-1][1] and marker in views[-1][0]
    assert "syntheticCredential" not in repr(views)


def test_changed_body_despite_same_revision_token(tmp_path, monkeypatch):
    rpc = cli.Project.rpc

    def unchanged_head(self, name, args):
        return {**rpc(self, name, args), "head": "fixed"}

    monkeypatch.setattr(cli.Project, "rpc", unchanged_head)
    views, _ = simulate(tmp_path, monkeypatch, [OPEN, RANGE],
                        between=lambda folder: (folder / "sample.py").write_text(TEXT.replace("data", "text")))
    assert "synthetic data" in views[-1][0] and "synthetic text" in views[-1][1]


def test_cache_change_restores_the_original_pair(tmp_path, monkeypatch):
    views, _ = simulate(tmp_path, monkeypatch, [OPEN, RANGE, {"path": "other.py"}], cache=(0, 0, 15))
    assert "value_001" not in views[2][0]
    assert views[3][0] == views[3][1] == views[1][0]


def test_intervening_read_preserves_both(tmp_path, monkeypatch):
    views, _ = simulate(tmp_path, monkeypatch, [OPEN, {"path": "other.py"}, RANGE], cache=(0, 0, 0))
    assert views[-1][0] == views[-1][2] and "value_120" in views[-1][0]

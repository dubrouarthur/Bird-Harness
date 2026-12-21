"""Scripted standalone sessions. No worker, provider, or shell is started."""

import pytest

from birds import standalone

TEST = "pytest -q"
PREFIX = ["docker", "exec", "-i", "a" * 64]


def session(
    monkeypatch, task, actions, *, conversation=None, head="initial", fail=False
):
    commands, prompts = [], []
    turns = iter(actions)

    def rpc(self, kind, args):
        nonlocal head
        if kind == "head":
            return {"head": head}
        if kind == "project_write":
            head = "edited"
            return {"head": head, "output": "Saved."}
        assert kind == "project_run"
        cmd = args["command"]
        commands.append(cmd)
        failed = fail and cmd == TEST
        return {
            "head": head,
            "exit": int(failed),
            "timed_out": False,
            "output": "1 failed in 0.02s"
            if failed
            else "1 passed in 0.02s"
            if cmd == TEST
            else "",
        }

    def send(payload, timeout):
        prompts.append(payload["messages"][-1].get("content", ""))
        assert len(prompts) <= len(actions) + 4
        action = next(turns, None)
        if action is None:
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        if action == "edit":
            tool, args = "project_write", {"path": "f", "content": "edited"}
        else:
            tool, args = "project_run", {"command": action}
        call = {
            "id": f"t{len(prompts)}",
            "type": "function",
            "function": {"name": tool, "arguments": args},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(standalone.Project, "rpc", rpc)
    out = standalone.session(
        task,
        transport=send,
        model="fixture",
        effort="default",
        prefix=PREFIX,
        conversation=conversation,
    )
    assert out["stop"] == "answer"
    return commands, out["outstanding"], prompts


@pytest.mark.parametrize(
    "task",
    [
        "Run tests exactly once before editing. Create f. Do not run any commands after editing.",
        "Run pytest once. Create f.",
        "Run pytest then edit f. Don't repeat it.",
        "Run pytest then edit f. Don’t rerun it.",
        "Create f. A single execution is permitted.",
        "Edit f. No more shell calls.",
        "Edit f. Avoid further checks.",
        "Edit f. Never rerun pytest.",
        "Exécute les tests une seule fois avant de créer f.",
        "Crée f. Ne relance pas les tests.",
        "Crée f. N’exécute plus de commandes.",
        "Crée f sans lancer d’autres commandes.",
        "Crée f. Aucune commande après modification.",
        "Crée f. Une seule exécution de pytest.",
    ],
)
def test_restrictions_keep_stale_evidence_without_replay(monkeypatch, task):
    calls, gap, prompts = session(monkeypatch, task, [TEST, "edit"])
    assert calls == [TEST]
    assert "earlier revision" in gap
    assert sum("No command was repeated" in p for p in prompts) == 1


@pytest.mark.parametrize(
    "task",
    [
        "Print the directory then create f. Do not run any tests.",
        "Affiche le répertoire puis crée f. Ne lance aucun test.",
        "Print the directory then create f.",
    ],
)
@pytest.mark.parametrize("fail", [False, True])
def test_previous_session_is_evidence_only(monkeypatch, task, fail):
    state = {"worker": tuple(PREFIX), "model": "fixture"}
    calls, _, _ = session(
        monkeypatch, "Run pytest.", [TEST], conversation=state, fail=fail
    )
    assert calls == [TEST]
    row = next(iter(state["check_evidence"].values()))
    calls, gap, prompts = session(
        monkeypatch, task, ["pwd", "edit"], conversation=state
    )
    assert calls == ["pwd"]
    assert row is next(iter(state["check_evidence"].values()))
    assert "earlier revision" in gap and ("failed" in gap) == fail
    assert sum("No command was repeated" in p for p in prompts) == 1
    calls, gap, _ = session(
        monkeypatch, "Run pytest.", [TEST], conversation=state, head="edited"
    )
    assert calls == [TEST] and not gap


def test_restricted_last_command_fallback(monkeypatch):
    calls, _, prompts = session(
        monkeypatch, "Create f. No commands after editing.", ["grep -q x f", "edit"]
    )
    assert calls == ["grep -q x f"]
    assert sum("No command was repeated" in p for p in prompts) == 1


def test_current_pass_still_counts_when_repetition_forbidden(monkeypatch):
    calls, gap, prompts = session(
        monkeypatch, "Create f. Run pytest once.", ["edit", TEST]
    )
    assert calls == [TEST] and not gap
    assert all("No command was repeated" not in p for p in prompts)


def test_unrestricted_turn_keeps_current_replay_and_new_evidence(monkeypatch):
    state = {"worker": tuple(PREFIX), "model": "fixture"}
    session(monkeypatch, "Run pytest.", [TEST], conversation=state)
    calls, gap, _ = session(
        monkeypatch, "Implement f and run pytest.", [TEST, "edit"], conversation=state
    )
    assert calls == [TEST, TEST]
    assert not gap
    assert next(iter(state["check_evidence"].values()))["head"] == "edited"

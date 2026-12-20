"""Recognize complete Git delivery instructions without taking action on examples."""

import pytest

from birds import standalone as runner


@pytest.mark.parametrize("task", [
    "You must commit your changes.",
    "Fix this bug. You must commit your changes.",
    "You must commit your changes locally. Do not push.",
    "You are required to commit your work.",
    "Fix the parser! You must commit all changes before finishing.",
    "You must make a Git commit.",
    "Tu dois committer tes modifications.",
    "Corrige le calcul. Vous devez créer un commit.",
    "Vous devez commiter vos changements localement. Ne poussez pas.",
])
def test_explicit_delivery(task):
    assert runner.commit_requested(task)


@pytest.mark.parametrize("task", [
    "You should commit your changes.",
    "You must commit to reviewing it.",
    "You must not commit your changes.",
    "If the tests pass, you must commit your changes.",
    "Only if I approve. You must commit your changes.",
    "You must commit your changes when I say so.",
    "You must commit your changes. Wait for my approval.",
    "You must commit your changes. Unless I tell you otherwise.",
    "Don't commit anything. You must commit your changes.",
    "You must not commit. You must commit your changes.",
    "You must commit your changes. Do not commit.",
    "Read-only. You must commit your changes.",
    "Explain this. You must commit your changes.",
    "You must commit your changes?",
    '"You must commit your changes."',
    "They wrote. You must commit your changes.",
    "Read this sentence. You must commit your changes.",
    "No Git operations. You must commit your changes.",
    "Fix it if possible. You must commit your changes.",
    "Fix this text. You must commit your changes.",
    "Ne fais rien. Vous devez créer un commit.",
    "Corrige cette phrase. Tu dois committer tes modifications.",
    "Corrige le bug si possible. Tu dois committer tes modifications.",
    "Example. You must commit your changes.",
    "The docs say:\n> You must commit your changes.",
    "Translate 'Fix it. You must commit your changes.'",
    "Print the text. `You must commit your changes.`",
    "Tu ne dois pas committer tes modifications.",
    "Ne crée pas de commit. Vous devez créer un commit.",
    "Tu ne dois pas committer. Tu dois committer tes changements.",
    "Si les tests passent. Tu dois committer tes changements.",
    "Vous devez créer un commit après ma validation.",
    "Tu dois committer tes modifications. Attends mon accord.",
    "Traduis cette consigne. Vous devez faire un commit.",
    "Exemple. Vous devez créer un commit.",
    "« Corrige le calcul. Vous devez créer un commit. »",
])
def test_conditional_incidental_or_conflicting(task):
    assert not runner.commit_requested(task)


@pytest.mark.parametrize("initial", ["clean", "dirty", "unknown"])
@pytest.mark.parametrize("external", [False, True])
def test_empty_claim_cannot_satisfy_commit(monkeypatch, initial, external):
    calls = []

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r0"}
        assert kind == "git_receipt"
        return {"head": "r0", "oid": "a" * 40, "status": initial, "branch": "main", "changed": False}

    def send(payload, timeout):
        calls.append({t["function"]["name"] for t in payload["tools"]})
        assert len(calls) <= 3
        return {"choices": [{"message": {"content": "All done."}, "finish_reason": "stop"}]}

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    result = runner.session("Fix this bug. You must commit your changes.", model="fixture",
                            prefix=[], effort="high", transport=send, external_limits=external)
    assert ("todo_write" in calls[0]) == (initial == "clean")
    assert result["answer"] == result["outstanding"]
    expected = "No new committed change" if initial == "clean" else "No clean starting revision"
    assert expected in result["answer"]


@pytest.mark.parametrize("task", [
    "You must commit your changes if I approve.",
    "Fix this bug. You must commit your changes. Not yet.",
    "Quote this. You must commit your changes.",
    "Vous devez créer un commit si je confirme.",
    "Ne le fais pas. Tu dois committer tes modifications.",
])
def test_ambiguous_request_never_probes_git(monkeypatch, task):
    def rpc(self, kind, args):
        assert kind == "head"
        return {"head": "r0"}

    def send(payload, timeout):
        assert "todo_write" not in {t["function"]["name"] for t in payload["tools"]}
        return {"choices": [{"message": {"content": "Waiting."}, "finish_reason": "stop"}]}

    monkeypatch.setattr(runner.Project, "rpc", rpc)
    result = runner.session(task, model="fixture", prefix=[], effort="high", transport=send, external_limits=True)
    assert result["answer"] == "Waiting."

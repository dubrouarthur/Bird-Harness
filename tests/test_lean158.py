"""A short external Git guide changes no tool permission or completion check."""

import pytest

from birds import standalone as bird


def prompt(
    monkeypatch, *, external=True, task="Change lib.py and commit.", status="clean"
):
    sent = []

    def rpc(self, operation, args):
        if operation == "git_receipt":
            return dict(
                head="r0", status=status, oid="a" * 40, branch="main", changed=False
            )
        assert operation == "head"
        return dict(head="r0")

    def send(payload, timeout):
        sent.append(payload)
        return {
            "choices": [{"finish_reason": "stop", "message": {"content": "Blocked."}}]
        }

    monkeypatch.setattr(bird.Project, "rpc", rpc)
    result = bird.session(
        task,
        model="fixture",
        effort="default",
        prefix=["isolated"],
        external_limits=external,
        transport=send,
    )
    row = sent[0]
    return row["messages"][0]["content"], row["tools"], result


def test_minimal_guide_preserves_scope_git_and_evidence(monkeypatch):
    guide, tools, result = prompt(monkeypatch)
    assert guide.startswith(bird.GUIDE)
    assert len(guide) - len(bird.GUIDE) < 730
    for part in (
        "Deliver a local commit.",
        "Verify the branch before editing",
        "Test an edge case",
        "Review the diff and index",
        "intended files only",
        "Check HEAD and status",
        "Never include unrelated changes",
        "push, rewrite history",
        "Tool batches:",
    ):
        assert part in guide
    assert "One read may be replaced" not in guide
    assert result["outstanding"]
    assert {t["function"]["name"] for t in tools} >= {
        "project_read",
        "project_edit",
        "project_run",
        "project_write",
        "todo_write",
    }
    cmd = next(t["function"] for t in tools if t["function"]["name"] == "project_run")
    assert (
        "Send alone" in cmd["description"] and "Send each other action alone" in guide
    )


@pytest.mark.parametrize(
    "kw", [{"external": False}, {"task": "Inspect lib.py."}, {"status": "dirty"}]
)
def test_no_new_permission_or_instruction(monkeypatch, kw):
    guide, _, _ = prompt(monkeypatch, **kw)
    assert "Deliver a local commit." not in guide

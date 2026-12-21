"""Protect still-visible numbered ranges, without granting stale edits."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli

NAME = "sample.py"


def change(n, before="same", after="updated"):
    return {"edits": [{"old": before, "new": after, "line": n}]}


def script(tmp_path, monkeypatch, steps, *, before=None, task=None):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        subprocess.run(["git", *args], check=True, capture_output=True, timeout=8)

    git("init", "-b", "main", "-q")
    Path(NAME).write_text("".join(f"same = {i}\n" for i in range(1, 151)))
    git("add", "--", NAME)
    git(
        "-c",
        "user.name=Demo",
        "-c",
        "user.email=demo@example.invalid",
        "commit",
        "-qm",
        "init",
    )
    snapshots = []

    def send(payload, timeout):
        snapshots.append(
            [m["content"] for m in payload["messages"] if m["role"] == "tool"]
        )
        i = len(snapshots) - 1
        if before:
            before(i)
        if i >= len(steps):
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        args = steps[i]
        name = "project_edit" if "edits" in args else "project_read"
        call = {
            "id": f"id_{i}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps({"path": NAME, **args})},
        }
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    cli.session(
        task or "Fix x on a new branch from main and commit the changes.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=["env"],
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    return snapshots[len(steps)]


def page(n):
    return {"start": n, "to_line": n + 2}


def test_selective_retention_across_successive_edits(tmp_path, monkeypatch):
    first, second, third, *receipts = script(
        tmp_path, monkeypatch, [page(2), page(57), page(90), change(3), change(58)]
    )
    assert "superseded" in first and "superseded" in second
    assert "91: same = 91" in third
    assert all("Saved" in r for r in receipts)
    assert Path(NAME).read_text().count("updated") == 2


def test_repeated_exact_changes_can_use_an_untouched_page(tmp_path, monkeypatch):
    replies = script(
        tmp_path,
        monkeypatch,
        [page(2), page(55), page(90), change(2), change(56), change(90)],
    )
    assert all("superseded" in r for r in replies[:3])
    assert all("Saved" in r for r in replies[3:])
    assert Path(NAME).read_text().count("updated") == 3


@pytest.mark.parametrize(
    "kind",
    [
        "unread",
        "overlap",
        "changed",
        "multiline",
        "wrong",
        "batch",
        "unbounded",
        "sparse",
        "other",
        "alias",
        "not_repo",
    ],
)
def test_proof_cannot_float_to_a_different_line(tmp_path, monkeypatch, kind):
    def before(i):
        if i == 3 and kind == "changed":
            with Path(NAME).open("a") as out:
                out.write("same = 151\n")

    view = {"unbounded": {}, "sparse": {"find": "same = 90"}, "other": page(4)}.get(
        kind, page(90)
    )
    first = change(2, after="updated\nmore" if kind == "multiline" else "updated")
    target = change({"overlap": 4, "unread": 101}.get(kind, 91), after="prohibited")
    if kind == "wrong":
        target["edits"][0]["old"] = "same = 100"
    if kind == "batch":
        target["edits"].append({"line": 135, "old": "same", "new": "bad"})
    if kind == "alias":
        target["path"] = "./sample.py"
    task = "Fix it and commit your changes." if kind == "not_repo" else None
    r = script(
        tmp_path, monkeypatch, [page(2), view, first, target], before=before, task=task
    )
    assert "Saved" in r[-2]
    assert "changed since" in r[-1]
    assert "prohibited" not in Path(NAME).read_text()
    if kind in ("unbounded", "sparse", "multiline", "not_repo"):
        assert "superseded" in r[1]

"""Diagnostics only. Invalid tool calls never change a Git checkout."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work


def decode(args, *, body=None, twice=False, diagnostics=True):
    call = dict(
        type="function", id="a", function=dict(name="project_commit", arguments=args)
    )
    calls = [call, dict(call, id="b")] if twice else [call]
    data = {
        "choices": [
            dict(
                finish_reason="tool_calls", message=dict(content=body, tool_calls=calls)
            )
        ]
    }
    return cli.decode_response(
        data, native=True, diagnostics=diagnostics, repo_tools=True, commit_tool=True
    )[2]


@pytest.mark.parametrize(
    "args,reason",
    [
        ({"message": "PRIVATE", "path": "x"}, "fields"),
        ({"message": "PRIVATE", "paths": ["x"], "extra": False}, "fields"),
        ({"message": "PRIVATE", "paths": "x"}, "count"),
        ({"message": "PRIVATE", "paths": []}, "count"),
        ({"message": "PRIVATE", "paths": ["f" + str(i) for i in range(17)]}, "count"),
        ({"message": "PRIVATE", "paths": ["x", "x"]}, "duplicate"),
        ({"message": "PRIVATE", "paths": ["../x"]}, "path"),
        ({"message": "PRIVATE", "paths": [None]}, "path"),
        ({"message": "PRIVATE", "paths": [["x"]]}, "path"),
        ({"message": "PRIVATE", "paths": ["a" * 161]}, "path"),
        ({"message": "PRIVATE", "paths": [".private"]}, "path"),
        ({"message": "Fix $find PRIVATE", "paths": ["x"]}, "title"),
        ({"message": "PRIVATE\n", "paths": ["x"]}, "title"),
        ({"message": "PRIVATE" * 15, "paths": ["x"]}, "title"),
        ({"message": ["PRIVATE"], "paths": ["x"]}, "title"),
    ],
)
def test_specific_but_private(args, reason):
    info = decode(args)
    assert "validated_calls" not in info and info["incomplete_tool_batch"]
    issue = info["batch_issue"]
    assert issue["kind"] == "commit" and issue["commit_problem"] == reason
    assert issue["single_commit"] is True
    assert "PRIVATE" not in json.dumps(info)
    for lang in ("fr", "en"):
        hint = work._native_retry(issue, lang)
        assert "project_commit" in hint and "PRIVATE" not in hint
        assert hint != work._native_retry({"kind": "commit"}, lang)
    assert not decode(args, twice=True)["batch_issue"].get("single_commit")
    assert not decode(args, body="PRIVATE")["batch_issue"].get("single_commit")
    assert "batch_issue" not in decode(args, diagnostics=False)


@pytest.mark.parametrize("repair", [True, False])
def test_real_commit_after_rejected_proposals(tmp_path, monkeypatch, repair):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_") or k in ("EMAIL", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("calc.py").write_text("n=1\n")
    git("add", "calc.py")
    git(
        "-c",
        "user.name=Local",
        "-c",
        "user.email=t@example.invalid",
        "commit",
        "-qm",
        "base",
    )
    base = git("rev-parse", "HEAD")
    turns = [
        ("project_run", dict(command="git switch -c revision")),
        ("project_edit", dict(path="calc.py", edits=[dict(old="n=1", new="n=2")])),
        ("project_run", dict(command="git diff --stat")),
        ("project_commit", dict(paths=["calc.py"], message="Invalid $title")),
        ("project_commit", dict(paths=["calc.py", "calc.py"], message="Edit value")),
        (
            "project_commit",
            dict(paths=["calc.py"], message="Edit value" if repair else "Still $bad"),
        ),
    ]
    seen = []

    def send(payload, timeout):
        seen.append(payload)
        assert len(seen) <= 10
        if not turns:
            return dict(
                choices=[dict(message=dict(content="Review."), finish_reason="stop")]
            )
        name, args = turns.pop(0)
        if name == "project_commit":
            assert git("rev-parse", "HEAD") == base and not git(
                "diff", "--cached", "--name-only"
            )
        call = dict(
            id=f"x{len(seen)}",
            type="function",
            function=dict(name=name, arguments=args),
        )
        return dict(
            choices=[dict(message=dict(tool_calls=[call]), finish_reason="tool_calls")]
        )

    cli.session(
        "Fix calc on a new branch from main and commit your changes.",
        model="fixture",
        effort="high",
        prefix=["env"],
        transport=send,
        external_limits=True,
    )
    assert not turns
    assert git("rev-parse", "main") == base
    assert git("rev-list", "--count", base + "..HEAD") == str(int(repair))
    assert not git("diff", "--cached", "--name-only")
    assert Path("calc.py").read_text() == "n=2\n"
    if repair:
        assert not git("status", "--porcelain")
    else:
        assert len(seen) == 6 and git("status", "--porcelain") == "M calc.py"

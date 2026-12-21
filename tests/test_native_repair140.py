"""Fixed-vocabulary hints for rejected repository calls, and native read binding."""

import hashlib
import json
from copy import deepcopy

import pytest

from birds import standalone as cli
from birds.canvas import work, work_evidence

MARK = "SYNTHETIC_OMITTED"


def call(name, args):
    return {
        "type": "function",
        "id": MARK,
        "function": {"name": name, "arguments": args},
    }


def response(calls):
    calls = [{**c, "id": f"{MARK}{i}"} for i, c in enumerate(calls)]
    return {
        "choices": [
            {
                "message": {"content": "", "tool_calls": calls},
                "finish_reason": "tool_calls",
            }
        ]
    }


@pytest.mark.parametrize("extra", (False, True))
@pytest.mark.parametrize("encoded", (False, True))
@pytest.mark.parametrize(
    "action,fields,problem,word",
    [
        ("project_read", {"offset": 2}, "offset", "offset"),
        ("project_read", {"start": 6, "to_line": 4}, "range", "ascending"),
        ("project_read", {"action": MARK}, "fields", "unsupported"),
        ("project_read", {"path": ""}, "path", "nonempty"),
        ("project_edit", {"old_text": MARK, "new_text": MARK}, "shape", "top level"),
        ("project_edit", {"edits": []}, "array", "array"),
        (
            "project_edit",
            {"edits": [{"old": MARK, "new": "ok", "replace_all": True}]},
            "keys",
            "extra fields",
        ),
        ("project_edit", {"edits": [{"old": "", "new": MARK}]}, "old", "nonblank"),
        ("project_edit", {"edits": [{"old": MARK}]}, "new", "deletion"),
        ("project_edit", {"edits": [{"old": MARK, "new": MARK}]}, "same", "unchanged"),
        (
            "project_edit",
            {"edits": [{"old": MARK, "new": "", "line": 0}]},
            "line",
            "positive",
        ),
    ],
)
def test_one_fixed_reason_without_replay(extra, encoded, action, fields, problem, word):
    args = {"path": MARK, **fields}
    calls = [call(action, json.dumps(args) if encoded else args)]
    if extra:
        calls.insert(0, call("project_read", {"path": MARK}))
    body = response(calls)
    before = deepcopy(body)
    text, reason, meta = cli.decode_response(
        body, diagnostics=True, native=True, repo_tools=True, commit_tool=True
    )
    assert not text and reason == "tool_calls" and body == before
    assert "validated_calls" not in meta and MARK not in str(meta)
    issue = meta["batch_issue"]
    assert issue["position"] == len(calls) and issue["problem"] == problem
    hint = work._native_retry(issue, "en")
    assert MARK not in hint and word in hint
    assert MARK not in work._native_retry({**issue, "problem": MARK}, "en")


def test_only_give_advice_after_two_commands_are_refused():
    commands = [call("project_run", {"command": c}) for c in ("pwd", "ls")]
    _, _, meta = cli.decode_response(
        response(commands),
        diagnostics=True,
        native=True,
        repo_tools=True,
        commit_tool=True,
    )
    assert "validated_calls" not in meta
    hint = work._native_retry(meta["batch_issue"], "en")
    assert "Multiple project_run" in hint and "pwd" not in hint
    _, _, meta = cli.decode_response(
        response(commands),
        read_only=True,
        native=True,
        diagnostics=True,
        repo_tools=True,
    )
    assert "validated_calls" not in meta and "problem" not in meta["batch_issue"]


@pytest.mark.parametrize("group", (1, 2, 3))
def test_controller_matches_each_validated_native_read(monkeypatch, group):
    ids = []
    ref = hashlib.sha256(b"main").hexdigest()

    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "r"}
        if kind == "git_receipt":
            return dict(
                head="r",
                oid="a" * 40,
                ref=ref,
                branch="main",
                branches={ref: "a" * 40},
                status="clean",
                changed=False,
            )
        assert kind == "project_read"
        return {
            "head": "r",
            "output": "Total lines: 4\n"
            + "\n".join(f"{n}: " + args["path"] + "a" * 120 for n in range(1, 5)),
        }

    original = work._history_view

    def capture(rows, *args, **kwargs):
        if rows[-1]["role"] == "tool" and len(rows) > group:
            head = rows[-group - 1]
            tools = head.get("tool_calls", [])
            if len(tools) == group:
                observed = rows[-group:]
                assert work_evidence._read_group_paths(tools, observed)
                for parent, result in zip(tools, observed, strict=True):
                    assert parent["id"] == result["tool_call_id"] and parent[
                        "id"
                    ].startswith("bird_")
                    assert parent["function"]["arguments"]["path"] in result["content"]
                    ids.append(parent["id"])
        return original(rows, *args, **kwargs)

    def send(payload, timeout):
        if ids:
            return {
                "choices": [
                    {"message": {"content": "Observed."}, "finish_reason": "stop"}
                ]
            }
        return response(
            [call("project_read", {"path": f"file{i}.py"}) for i in range(group)]
        )

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    monkeypatch.setattr(work, "_history_view", capture)
    cli.session(
        "Fix this bug, create a new branch from main and commit your changes.",
        model="fixture",
        effort="high",
        prefix=["env"],
        transport=send,
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    assert len(set(ids)) == group and MARK not in ids

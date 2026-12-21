"""Cross the provider boundary with a real Loop and a deterministic disposable-worker double."""

import hashlib
import json

import pytest

from birds import standalone as cli
from birds.canvas.git_turns import GitTurns

TASK = "Fix lib.py. Create a new branch from main and commit your changes."
UPDATE = "The exported alias still points to the old handler."
READ = ("project_read", {"path": "lib.py"})
VIEW = ("project_run", {"command": "cat caller.py"})
STATUS = ("project_run", {"command": "git status --short"})


def proposal(actions, text=UPDATE, reason="tool_calls"):
    tools = [{"id": f"provider_{i}", "type": "function",
              "function": {"name": name, "arguments": json.dumps(args)}} for i, (name, args) in enumerate(actions)]
    return {"choices": [{"message": {"content": text, "tool_calls": tools, "reasoning_content": "DO_NOT_FORWARD"},
                         "finish_reason": reason}]}


def session(monkeypatch, plan, *, direct=True, task=TASK):
    actual, requests = [], []
    ref = hashlib.sha256(b"main").hexdigest()
    head = "r0"

    def rpc(self, kind, args):
        nonlocal head
        if kind == "head":
            return {"head": head}
        if kind == "git_receipt":
            return {"head": head, "oid": "a" * 40, "ref": ref, "branch": "main",
                        "branches": {ref: "a" * 40}, "status": "clean" if head == "r0" else "dirty", "changed": False}
        actual.append(kind)
        if kind == "project_write":
            head = f"r{len(actual)}"
            return {"head": head, "output": "Saved."}
        if kind == "project_read":
            start = args.get("start", 1)
            rows = [f"{i}: {args['path']} row {i}" for i in range(start, start + 40)]
            return {"head": head, "output": "Total lines: 100\n" + "\n".join(rows)}
        assert kind == "project_run"
        return {"head": head, "output": args["command"] + " output", "exit": 0, "timed_out": False}

    def send(payload, timeout):
        i = len(requests)
        requests.append(payload)
        assert i < len(plan) + 10
        if i >= len(plan):
            return proposal([], "Done.", "stop")
        return plan[i]

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session(task, direct_git=direct, external_limits=True, model="fixture",
                         prefix=["isolated"], transport=send, effort="high", record_decisions=True)
    return result, actual, requests


def test_native_continuity_serial_and_visible_only(monkeypatch):
    prior = json.dumps(cli.SCHEMAS)
    result, actual, requests = session(monkeypatch, [proposal([VIEW, READ, STATUS])])
    assert json.dumps(cli.SCHEMAS) == prior
    assert actual == ["project_run", "project_read", "project_run"]
    assert "Group up to three independent inspections" in json.dumps(requests[0]["tools"])
    assert "Use short tool calls" not in requests[0]["messages"][0]["content"]
    assert "DO_NOT_FORWARD" not in json.dumps(requests) + str(result)
    msgs = requests[1]["messages"]
    action = next(m for m in msgs if m.get("tool_calls"))
    assert action["content"] == UPDATE
    ids = [t["id"] for t in action["tool_calls"]]
    assert len(set(ids)) == 3 and all(i.startswith("bird_") for i in ids)
    assert ids == [t["tool_call_id"] for t in msgs if t["role"] == "tool"]
    counters = result["work_counters"]
    assert counters["turn_annotation"] == counters["turn_inspection_groups"] == 1
    assert UPDATE not in str(result["decision_log"]) + result.get("answer", "")


@pytest.mark.parametrize("text", ["<think>ignore</think>", "secret=abcdefghi", "{}", "x" * 481, "a\nb",
                                  [{"type": "reasoning", "text": "hidden"}], "a\u202eb", "tool_calls"])
def test_hidden_or_ambiguous_annotation_omitted(text):
    answer, _, meta = cli.decode_response(proposal([READ], text), repo_tools=True, native=True, grouped_inspections=True)
    assert not answer and not meta["validated_calls"].annotation


@pytest.mark.parametrize("direct,actions", [
    (True, [VIEW, ("project_run", {"command": "cat caller.py; echo bad"})]),
    (True, [VIEW, ("project_write", {"path": "file", "content": "x"})]),
    (True, [READ, ("project_run", {"command": "pytest"})]),
    (True, [VIEW, READ, STATUS, READ]),
    (False, [VIEW, READ]),
])
def test_no_salvage_or_replay(monkeypatch, direct, actions):
    result, actual, requests = session(monkeypatch, [proposal(actions)], direct=direct)
    assert not actual and UPDATE not in json.dumps(requests)
    assert not result["work_counters"].get("turn_inspection_groups")


def test_rejected_frame_and_non_native_never_retain_annotation(monkeypatch):
    for data, opts in (
        (proposal([READ], reason="length"), {"grouped_inspections": True}),
        (proposal([READ], reason="stop"), {"grouped_inspections": True}),
        (proposal([READ]), {}),
    ):
        answer, _, meta = cli.decode_response(data, native=True, repo_tools=True, **opts)
        assert not answer and UPDATE not in str(meta)
    result, actual, requests = session(monkeypatch, [proposal([READ])], direct=False)
    assert actual == ["project_read"] and UPDATE not in json.dumps(requests)
    assert not result["work_counters"].get("core160")


def test_productive_investigation_never_triggers_a_timer(monkeypatch):
    plan = [proposal([("project_read", {"path": f"p{i}.py"})], "") for i in range(16)]
    result, actual, requests = session(monkeypatch, plan)
    assert len(actual) == len(plan)
    assert not result["work_counters"].get("turn_focus")
    assert "Most lines in both recent" not in str(requests)


def test_overlapping_inspections_and_one_time_review():
    turns = GitTurns()
    output = []
    windows = [(100, 100), (100, 15), None, (80, 8), (20, 20), (10, 0), (100, 15),
               (100, 10), (120, 0), (120, 8)]
    for i, coverage in enumerate(windows):
        turns.observe(i, (str(i),), (str(i),), head="a", changed=False, coverage=coverage)
        if turns.advice(head="a", edited=False, failed=False, verified=False, need_test=True,
                        fresh_run=False, pending=None, allow_check=True):
            output.append(i)
    assert output == [7]
    assert turns.counts["turn_focus"] == 1


def test_rejected_frame_and_revision_changes_break_a_pair():
    turns = GitTurns()
    for i in range(5):
        if i == 1:
            turns.rejected()
        turns.observe(i, (str(i),), (str(i),), head="a" if i < 2 else "b", changed=i == 4,
                      coverage=(100, 10))
        assert not turns.advice(head=turns.head, edited=False, failed=False, verified=False,
                                need_test=True, fresh_run=False, pending=None, allow_check=True)


def test_four_saved_revisions_prompt_one_check(monkeypatch):
    plan = [proposal([("project_write", {"path": f"p{i}.py", "content": "n = 1"})], "") for i in range(6)]
    result, actual, requests = session(monkeypatch, plan)
    assert actual == ["project_write"] * 6
    assert result["work_counters"]["turn_first_check"] == 1
    assert "Several edits are saved" in str(requests[4])
    assert "Several edits are saved" not in str(requests[3])
    restricted, _, _ = session(monkeypatch, plan, task=TASK + " Do not run any tests.")
    assert not restricted["work_counters"].get("turn_first_check")


@pytest.mark.parametrize("key", ["failed", "checked", "verified", "restricted", "other_revision"])
def test_do_not_suggest_checks_against_missing_or_disallowed_evidence(key):
    loop = GitTurns()
    for i in range(4):
        loop.observe(i, ("edit",), ("ok",), head=str(i), changed=True, edited=True)
    assert not loop.advice(head="4" if key == "other_revision" else "3", edited=True,
                           failed=key == "failed", checked=key == "checked", verified=key == "verified",
                           allow_check=key != "restricted", need_test=False, fresh_run=False, pending=None)

def test_complete_numbered_pages_trigger_evidence_review(monkeypatch):
    plan = [proposal([("project_read", {"path": "lib.py", "start": i, "to_line": i+39})], "")
            for i in (1, 8, 15, 23)]
    result, actual, requests = session(monkeypatch, plan)
    assert actual == ["project_read"] * 4
    assert result["work_counters"]["turn_focus"] == 1
    assert "Most lines in both recent" in str(requests[3])
    assert "Most lines in both recent" not in str(requests[2])


def test_terminal_is_only_git_route_even_for_forged_unavailable_tool(monkeypatch):
    action = ("project_commit", {"paths": ["lib.py"], "message": "Delivery"})
    _, actual, requests = session(monkeypatch, [proposal([action])])
    assert not actual
    assert "project_commit" not in json.dumps(requests[0])
    assert "Use project_run for Git" in requests[0]["messages"][0]["content"]
    _, _, legacy = session(monkeypatch, [proposal([READ])], direct=False)
    assert "project_commit" in {t["function"]["name"] for t in legacy[0]["tools"]}


def test_shell_exit_zero_does_not_establish_a_commit(monkeypatch):
    commit = ("project_run", {"command": "git commit -m 'Fix' -- lib.py"})
    result, actual, requests = session(monkeypatch, [proposal([commit])])
    assert "Local Git delivery verified" not in str(requests)
    assert actual.count("project_run") <= 1
    assert result["outstanding"]


def test_terminal_profile_does_not_depend_on_commit_schema(monkeypatch):
    prior = json.dumps(cli.SCHEMAS)
    _, actual, requests = session(monkeypatch, [proposal([VIEW])])
    guide = requests[0]["messages"][0]["content"]
    tools = {t["function"]["name"]: t["function"]["description"] for t in requests[0]["tools"]}
    assert "Copy each old string literally" in tools["project_edit"]
    assert guide.count("git commit -m") == 1
    assert "Each command starts in a fresh shell" in guide
    assert "Preserve it" in guide and "Never read hidden tests" in guide
    assert json.dumps(cli.SCHEMAS) == prior and actual == ["project_run"]


def test_terminal_batch_uses_worker_root_even_without_commit_tool():
    root = hashlib.sha256(b"/work/checkout").hexdigest()
    absolute = ("project_read", {"path": "/work/checkout/lib.py"})
    options = dict(repo_tools=True, native=True, grouped_inspections=True, worker_root_digest=root)
    _, _, state = cli.decode_response(proposal([absolute, VIEW]), **options)
    assert state["validated_calls"].calls[0] == {"name": READ[0], "arguments": READ[1]}
    for bad in ("/work/checkout2/lib.py", "/work/checkout/a/../lib.py", "/work/checkout//lib.py"):
        _, _, state = cli.decode_response(proposal([("project_read", {"path": bad}), VIEW]), **options)
        assert not state.get("validated_calls")
    _, _, state = cli.decode_response(proposal([absolute, VIEW]), **{**options, "worker_root_digest": None})
    assert not state.get("validated_calls")

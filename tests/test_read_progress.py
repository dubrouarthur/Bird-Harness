"""Control tests for the evidence and read-only policies, without a provider."""

import json
import re
import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness import guard


def state():
    return {"head": "tip", "made": []}


def add(log, project, gen, name="code.py", value="function()", good=True):
    log.observe(gen, project, "project_read", {"path": name}, "Total lines: 1\n1: "+value, eligible=good)


def test_one_batch_one_decision_no_content_in_advice():
    log, project = rules.ReadProgress(), state()
    for gen in range(1, 4):
        for name in ("source.py", "test.py", "setup.py"):
            add(log, project, gen, name, "PRIVATE_VALUE")
        assert bool(log.advice(gen, project, "en")) == (gen == 3)
    assert "PRIVATE_VALUE" not in repr(vars(log))
    assert "source.py" not in log.advice(3, project, "fr")
    assert not log.advice(4, project, "en")
    assert not log.advice(3, {"head": "changed"}, "en")


@pytest.mark.parametrize("condition", ["revision", "gap", "error", "changed", "different", "other", "empty"])
def test_any_real_change_breaks_repeat(condition):
    log, project = rules.ReadProgress(), state()
    add(log, project, 1)
    if condition == "revision":
        project["head"] = "tip2"
    if condition == "other":
        log.observe(2, project, "project_edit", {}, "", eligible=False)
    add(log, project, 2, name="test.py" if condition == "different" else "code.py",
        value="updated" if condition == "changed" else "function()", good=condition != "error")
    n = 5 if condition == "gap" else 3
    add(log, project, n, value="x" if condition == "empty" else "function()")
    assert not log.advice(n, project, "en")


def test_error_precedes_new_work():
    log, project = rules.ReadProgress(), state()
    project["check_evidence"] = {"cmd": {"head": "tip", "status": "failed"}}
    for i in range(3):
        add(log, project, i)
    assert "outstanding check" in log.advice(2, project, "en")
    assert not rules.current_test(project, "tip")


def test_saved_output_stays_complete(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for n in ("a", "z"):
        (tmp_path / n).write_text("".join(f"roll_{i} = {i} # synthetic fixture\n" for i in range(360)))
    (tmp_path / "test.py").write_text("roll_UNSEEN = 'needle'\n")
    p = cli.Project([], [])
    text = p.execute("project_run", {"command": "grep -n roll a test.py z"})
    body = guard.wrap_untrusted(text, "en")
    before = p.pages.items.copy()
    view = cli._search_sample(body, p.pages)
    assert "Omitted search paths" in view and "Partial search sample" in view
    assert len(view) < len(body) // 2 and "needle" in view
    assert "3/3 paths" in view
    assert "needle" not in body
    assert view.startswith(guard.wrap_untrusted("", "en"))
    req = json.loads(re.search(r"via project_output (\{[^}]+\})", view)[1])
    assert "needle" in p.execute("project_output", req)
    assert p.pages.items == before
    for invalid in (body.replace("exit 0", "exit 1"), body + "extra", body.replace("a:1:", "b:1:")):
        assert cli._search_sample(invalid, p.pages) == invalid
    assert cli._search_sample(body, cli._OutputPages()) == body


def call(name, args):
    return {"type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


@pytest.mark.parametrize("other", ["project_write", "project_edit", "project_run", "todo_write", "project_output"])
def test_reject_whole_unavailable_batch(other):
    calls = [call("project_read", {"path": "a"}), call(other, {"command": "true"})]
    res = {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}
    assert cli.decode_response(res, read_only=True, diagnostics=True)[2]["batch_issue"]["position"] == 2


def test_read_only_contract_is_enforced(monkeypatch):
    seen, requests = [], []

    def rpc(self, kind, args):
        seen.append(kind)
        if kind == "head":
            return {"head": "before"}
        assert kind == "project_read"
        return {"head": "before", "output": "Total lines: 1\n1: amber"}

    def send(payload, timeout):
        requests.append(payload)
        if len(requests) == 1:
            calls = [call("project_run", {"command": "true"})]
        elif len(requests) == 2:
            calls = [call("project_read", {"path": "x"})]
        else:
            return {"choices": [{"message": {"content": "amber"}, "finish_reason": "stop"}]}
        return {"choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]}

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    result = cli.session("What is in x?", model="fixture", effort="high", prefix=[], transport=send, read_only=True)
    assert result["answer"] == "amber"
    assert seen == ["head", "project_read"]
    assert all([t["function"]["name"] for t in p.get("tools", [])] == ["project_read"] for p in requests)


def test_quiet_files_get_space_and_non_grep_is_not_summarized():
    rows = ["vendor.js:%d:abc" % i for i in range(1, 200)]
    rows += ["lib/a.py:3:return 1", "lib/b.py:2:from abc import ABC"]
    sample = cli._search_index("\n".join(rows))
    assert sample.index("lib/a.py") < sample.index("vendor.js")
    assert sample.count("vendor.js") == 3
    assert "3/3 paths" in sample
    for extra in ("bad row", "../file:1:word", "a//b:9:word", "1:0:bad"):
        assert not cli._search_index("\n".join(rows+[extra]))
    assert not cli._search_index("\n".join(f"{j}.py:1:row" for j in range(161)))


@pytest.mark.parametrize("only_read", [True, False])
def test_control_loop_in_current_turn(tmp_path, monkeypatch, only_read):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x").write_text("amber\n")
    requests = []

    def send(payload, timeout):
        requests.append(payload["messages"])
        if len(requests) <= 5:
            read = call("project_read", {"path": "x", "start": 1})
            return {"choices": [{"message": {"tool_calls": [read]}, "finish_reason": "tool_calls"}]}
        return {"choices": [{"message": {"content": "amber"}, "finish_reason": "stop"}]}

    result = cli.session("Which colour in x?", model="fixture", effort="high", prefix=[],
                         transport=send, external_limits=True, read_only=only_read)
    assert result["answer"] == "amber" and len(requests) == 6
    notes = [str(m["content"]) for m in requests[3] if m["role"] == "user"]
    if only_read:
        assert "Read-only." in notes[-1]
        for request in requests:
            for m in request:
                for wrong in ("edit a file", "run another command", "a change to the project", "requested change"):
                    assert wrong not in str(m.get("content"))
    else:
        assert "Repeated inspection with no new lines" in notes[-1]
        assert "Repeated inspection" not in str(requests[4])


def test_clean_status_never_substitutes_for_the_verifier():
    state = {"head":"v", "last_run":{"head":"v","command":"git status --short","complete":True,"ok":True,"exit":0}}
    assert rules.status_ready(state, "v")
    assert not rules.current_test(state, "v")
    assert not rules.status_ready(state, "other")
    for patch in ({"unverified":True}, {"exit":False}, {"exit":1}, {"command":"git status; true"},
                  {"directory":"other"}, {"complete":False}, {"changed_during_run":True}):
        assert not rules.status_ready({**state,"last_run":{**state["last_run"],**patch}}, "v")
    state["check_evidence"]={"command":{"head":"v","status":"failed"}}
    assert not rules.status_ready(state, "v")

def test_first_search_nudge_is_scoped_and_contains_no_file_content():
    log, project = rules.ReadProgress(), state()
    args = {"command":"rg sample"}
    project["last_run"] = dict(command=args["command"], head="tip", ok=True, complete=True, exit=0)
    def scan(n):
        log.observe(n, project, "project_run", args, "exit 0\nx:1:PRIVATE_VALUE", eligible=True)
    scan(1)
    assert "direct lookup" in log.advice(1, project, "en")
    assert "PRIVATE_VALUE" not in repr(vars(log))
    assert "absence" in log.advice(1, project, "fr")
    assert not log.advice(1, {"head":"next"}, "en")
    assert not log.advice(2, project, "en")
    scan(2)
    assert not log.advice(2, project, "en")
    scan(3)
    assert "Repeated inspection" in log.advice(3, project, "en")


@pytest.mark.parametrize("patch", [{"unverified":True},{"error":"error"},{"head":"old"},
    {"complete":False},{"exit":False},{"command":"cat x"},{"ok":False},{"timed_out":True},
    {"changed_during_run":True},{"background":True}])
def test_bad_receipt_never_supports_a_search_nudge(patch):
    log, project = rules.ReadProgress(), state()
    project["last_run"] = dict(command="grep term x", head="tip", ok=True, complete=True, exit=0)
    project["last_run"].update(patch)
    log.observe(1, project, "project_run", {"command":"grep term x"}, "exit 0\nx:1:match", eligible=True)
    assert not log.advice(1, project, "en")


def test_alternating_repeat_thresholds_do_not_rearm_when_the_window_rolls():
    log, project = rules.ReadProgress(), state()
    observed = []
    for gen in range(1, 23):
        add(log, project, gen, name="a.py" if gen % 2 else "b.py")
        note = log.advice(gen, project, "en")
        assert log.advice(gen, project, "en") == note  # refitting a prompt is not a new observation
        if note:
            observed.append(gen)
    assert observed == [4, 6]
    for gen in (23, 24, 25):
        add(log, project, gen, name="new.py")
        assert bool(log.advice(gen, project, "en")) == (gen == 25)


def _slice(log, project, gen, *, coverage=(10, 2), good=True, footer=""):
    start = 2 * gen
    rows = "\n".join(f"{n}: private_line_{n}" for n in range(start, start + 10))
    log.observe(gen, project, "project_read", {"path": "private.py", "start": start, "to_line": start + 9},
                "Total lines: 100\n" + rows + footer, eligible=good, coverage=coverage)


def test_partial_overlap_is_distinct_from_exact_repetition_and_first_search():
    log, project = rules.ReadProgress(), state()
    _slice(log, project, 1, coverage=(10, 10))
    for gen in range(2, 15):
        _slice(log, project, gen)
        note = log.advice(gen, project, "en")
        if gen == 4:
            assert "Only 6 of 30 source lines" in note and "verify" in note
            assert "6 lignes sur 30" in log.advice(gen, project, "fr")
            assert not log.advice(gen, {"head": "next"}, "en")
            assert "private" not in repr(vars(log)) + note
        else:
            assert not note
    assert log.first_search is None and project == state()


@pytest.mark.parametrize("break_at_three", [
    "error", "gap", "revision", "unmeasured", "small", "fresh", "exact", "page", "edit", "check", "overflow",
])
def test_partial_overlap_requires_consecutive_measured_reads_without_a_change_or_check(break_at_three):
    log, project = rules.ReadProgress(), state()
    _slice(log, project, 1, coverage=(10, 10))
    _slice(log, project, 2)
    if break_at_three == "revision":
        project["head"] = "next"
    if break_at_three == "edit":
        project["made"] = ["tip"]
    if break_at_three == "check":
        project["check_evidence"] = {"cmd": {"head": "tip", "status": "failed"}}
    if break_at_three == "overflow":
        project["check_overflow"] = True
    if break_at_three != "gap":
        counts = {"unmeasured": None, "small": (9, 1), "fresh": (10, 3), "exact": (10, 0)}
        _slice(log, project, 3, coverage=counts.get(break_at_three, (10, 2)), good=break_at_three != "error",
               footer="\nNext page: project_read start=16" if break_at_three == "page" else "")
    _slice(log, project, 4)
    assert not log.advice(4, project, "en")


def _batch(log, mem, project, gen, ranges, *, size=None, fault=None):
    batch = rules.ReadBatch(len(ranges) if size is None else size)
    for i, (path, start, end) in enumerate(ranges):
        args = {"path": path, "start": start, "to_line": end}
        rows = "\n".join(f"{n}: private_line_{n}" for n in range(start, end + 1))
        body = "Total lines: 999\n" + rows
        if i == 1 and fault == "page":
            body += "\nNext page: project_read start=100"
        if i == 1 and fault == "malformed":
            body += "\nunknown footer"
        coverage = rules.native_window(mem, args, body, batch=batch)
        log.observe(gen, project, "project_read", args, body, eligible=not (i == 1 and fault == "error"),
                    coverage=coverage, batch=batch)
        if i + 1 < batch.size:
            assert "read rounds" not in log.advice(gen, project, "en")
    return batch


def test_distinct_path_and_row_union_for_three_coincident_ranges():
    log, mem, project = rules.ReadProgress(), {}, state()
    for gen in range(1, 5):
        a = 1 + (gen - 1) * 2
        # The second path aliases the first. The third is a separate
        # file with identical text. Exactly four of twenty rows are new.
        batch = _batch(log, mem, project, gen, [
            ("private.py", a, a + 8), ("./private.py", a + 1, a + 9), ("other.py", a, a + 9)
        ])
        assert len(batch.rows) == 20
        assert sum(batch.rows.values()) == (20 if gen == 1 else 4)
        assert "private" not in repr(vars(batch)) + repr(vars(log))
        note = log.advice(gen, project, "en")
        if gen < 4:
            assert not note
    assert "Only 12 of 60 source lines were new across the last three read rounds" in note
    assert "séries de lectures" in log.advice(4, project, "fr")
    assert not log.advice(5, project, "en")


def test_sibling_overlap_cannot_dilute_novelty():
    log, mem, project = rules.ReadProgress(), {}, state()
    for gen in range(1, 6):
        a = 1 + (gen - 1) * 3
        # Three fresh rows / ten distinct. Counting both ranges in full
        # would give three / eighteen, a false signal of low novelty.
        _batch(log, mem, project, gen, [("x.py", a, a + 8), ("x.py", a + 1, a + 9)])
        assert not log.advice(gen, project, "en")


@pytest.mark.parametrize("reason", [
    "missing", "page", "malformed", "error", "revision", "edit", "check", "large", "overflow",
])
def test_one_unusable_batch_cannot_complete_a_series(reason):
    log, mem, project = rules.ReadProgress(), {}, state()
    for gen in range(1, 5):
        ranges = [("a.py", gen, gen + 9), ("b.py", gen, gen + 9)]
        if gen == 4:
            if reason == "revision":
                project["head"] = "tip2"
            if reason == "edit":
                project["made"] = ["tip"]
            if reason == "check":
                project["check_evidence"] = {"cmd": {"head": "tip", "status": "ok"}}
            if reason == "overflow":
                project["check_overflow"] = True
        if reason == "large":
            ranges = [("a.py", gen, gen + 194), ("b.py", gen, gen + 194)]
        _batch(log, mem, project, gen, ranges, size=3 if reason == "missing" and gen == 4 else 2,
               fault=reason if gen == 4 else None)
        assert "read rounds" not in log.advice(gen, project, "en")

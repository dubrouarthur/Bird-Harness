"""Shared black-box contract. No model, workspace, network or live documents."""
from types import SimpleNamespace as Obj

import pytest

from birds.harness.controller import controller, invoke, tool_batch
from birds.harness.toolresult import ToolResult


def step(name, info, decision="allow"):
    return Obj(tool=name, decision=decision, error=None, flags=[], generation=4, info=info)


@pytest.mark.parametrize("name,meta,status", [
    ("project_run", {"work": {"kind": "run", "exit": 2, "ok": False}}, "error"),
    ("project_run", {"work": {"kind": "run", "exit": 0, "ok": False}}, "error"),
    ("run_command", {"widget": {"type": "terminal", "exit_code": 127}}, "error"),
    ("run_python", {"widget": {"type": "terminal", "exit_code": 0, "timed_out": True}}, "incomplete"),
    ("project_run", {"work": {"kind": "run", "exit": 1},
                     "widget": {"type": "terminal", "exit_code": 0}}, "error"),
    ("project_run", {"exit_code": 3, "widget": {"type": "terminal", "exit_code": 0}}, "error"),
    ("check_page", {"pagecheck": {"status": "unverified"}}, "incomplete"),
    ("check_page", {"pagecheck": {"status": "issues"}}, "error"),
    ("check_page", {"pagecheck": {"status": "verified", "timed_out": True}}, "incomplete"),
    ("make_word", {"document": {"checked": False}}, "incomplete"),
    ("make_word", {"document": {"pdf_missing": True}}, "incomplete"),
    ("make_excel", {"workbook": {"defects": 1}}, "error"),
    ("make_deck", {"deck": {"checked": True, "defects": 3}}, "error"),
    ("make_deck", {"deck": {"rendered": False, "checked": False}}, "incomplete"),
    ("edit_office_file", {"office": {"refused": 2}}, "incomplete"),
    ("run_office_script", {"office": {"refused": 1}}, "incomplete"),
])
def test_bad_proof_never_authorizes_finish(name, meta, status):
    counts = {}
    turn = controller(counts)
    a, b = turn.begin([{"name": name}, {"name": "finish"}], 4)
    turn.observe(a, step(name, meta), receipt=meta)
    turn.observe(b, step("finish", {}))
    assert turn.commit()
    assert counts.get(status, 0) > 0 and turn.failed and not turn.state.finished


@pytest.mark.parametrize("tool,info", [
    ("project_run", {"work": {"kind": "run", "ok": True, "exit": 0}}),
    ("run_command", {"widget": {"type": "terminal", "exit_code": 0, "stdout": "exit 1"}}),
    ("read_file", {"document": {"checked": False}}),
    ("untrusted", {"widget": {"type": "terminal", "exit_code": 1}}),
    ("make_deck", {"deck": {"defects": 0, "rendered": True, "checked": True}}),
    ("make_word", {"document": {"checked": True}}),
    ("make_excel", {"workbook": {"defects": 0}}),
    ("check_page", {"pagecheck": {"status": "verified"}}),
    ("edit_office_file", {"office": {"refused": 0}}),
])
def test_no_false_alarms(tool, info):
    counts = {}
    turn = controller(counts)
    a, = turn.begin([{"name": tool}], 4)
    turn.observe(a, step(tool, info), receipt=info)
    assert turn.commit() and not turn.failed
    assert counts == {"returned": 1, "actions": 1}


@pytest.mark.parametrize("report,status", [
    ({"engine_failure": "private value"}, "error"),
    ({"office_delivery_issues": {"make_word": "private value"}}, "incomplete"),
    ({"atelier_incomplete": True}, "incomplete"),
    ({"office_delivery_issues": {}}, "returned"),
])
def test_workflow_outcome(report, status):
    result = Obj(report=report, stop_reason="answer")
    assert invoke(None, "office", lambda: result) is result
    assert report["controller"].get(status) == 1
    assert "private value" not in repr(report["controller"])


@pytest.mark.parametrize("decision,feedback", [("allow", True), ("confirmed", True), ("pause", False)])
def test_review_feedback_preserves_typed_result_and_never_retries(decision, feedback):
    source = {"name": "make_deck", "arguments": {}}
    info = {"deck": {"file": "private.pptx", "defects": 1}}
    original = ToolResult("wrote file", ["data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="])
    assert len(original.images) == 1
    calls = []

    def guarded(*args):
        calls.append(1)
        return step("make_deck", info, decision), original

    run = Obj()
    batch = tool_batch(Obj(_guarded_call=guarded), run, [source], 4)
    sent, result = batch.execute(source, None, None, None, None, None)
    batch.close()
    assert isinstance(result, ToolResult) and result.images == original.images
    assert ("H166" in result) is feedback and "private.pptx" not in result
    assert sent.info is info and calls == [1]
    assert "private.pptx" not in repr(run._h166_counts)


@pytest.mark.parametrize("release,expected", [("166.0", "returned"), ("166.1", "error")])
def test_release_switches_real_action_decisions(release, expected):
    from birds.harness.releases import select
    runtime = select(release)
    item = {"name": "project_run", "arguments": {}}
    info = {"work": {"kind": "run", "exit": 17, "ok": False}}
    agent = Obj(_guarded_call=lambda *args: (step("project_run", info), "test"))
    batch = runtime.batch(agent, Obj(), [item], 4)
    batch.execute(item, None, None, None, None, None)
    batch.close()
    assert batch.counts == {"actions": 1, expected: 1}


def test_release_is_pinned_before_workspace_or_client_input(monkeypatch):
    from birds.harness.releases import ACTIVE, select
    monkeypatch.setenv("BIRD_HARNESS_RELEASE", "not.a.plugin")
    with pytest.raises(ValueError):
        select("not.a.plugin")
    assert controller({}).extended is ACTIVE.extended


@pytest.mark.parametrize("request_text,change", [
    ("Dans le terminal du projet, exécute python3 test_local.py.", True),
    ("Run the tests in a terminal", True),
    ("Teste les clics dans un navigateur", False),
    ("Ne lance pas de commande au terminal.", False),
    ("Do not run a shell command.", False),
    ("Ajoute un terminal à la page", False),
])
def test_browser_is_deprioritized_for_one_decision_only(request_text, change):
    c = controller({})
    tools = [{"function": {"name": name}} for name in ("project_run", "check_page", "project_read")]
    page = {"head": "A", "ok": False, "checked": True}
    c.after_browser(4, "A", page, request_text)
    assert c.next_tools(tools, 4, "A", {}) == ([tools[0], tools[2]] if change else tools)
    assert len(tools) == 3
    assert c.next_tools(tools, 4, "B", {}) is tools
    assert c.next_tools(tools, 4, "A", {"head": "A", "ok": False}) is tools
    assert c.next_tools(tools[1:], 4, "A", {}) == tools[1:]
    c.after_browser(5, "A", page, request_text)
    assert c.next_tools(tools, 5, "A", {}) is tools


def test_browser_pass_and_incomplete_infrastructure_do_not_mask_tools():
    turn = controller({})
    tools = [{"function": {"name": name}} for name in ("project_run", "check_page")]
    for page in ({"head": "A", "ok": True, "checked": True}, {"head": "A", "checked": False},
                 {"head": "B", "ok": False, "checked": True}):
        turn.after_browser(3, "A", page, "Run the command in the terminal")
        assert turn.next_tools(tools, 3, "A", {}) is tools


def test_generator_waits_for_receipt_and_commit_no_reentry_or_write_replay():
    from birds.harness import controller as api

    @api.driven
    def exercise():
        calls = []
        cycle = api.current()
        turn = controller({})
        cycle.bind(turn)
        item = {"name": "project_run"}
        queue = [item]
        stages = cycle.schedule(lambda: queue, None)
        assert next(stages) == "actions"
        turn.begin(queue, 4)
        queue.pop()
        with pytest.raises(api.Unsettled):
            api.request(calls.append, "early")
        turn.observe(item, step("project_run", {}), receipt={"exit": 1})
        with pytest.raises(api.Unsettled):
            api.request(calls.append, "uncommitted")
        assert turn.commit()
        assert next(stages) == "model"

        def transport():
            with pytest.raises(api.Unsettled):
                api.request(calls.append, "nested")
            calls.append("one")
            return Obj(report={})

        result = api.request(transport)
        assert calls == ["one"]
        return result

    assert exercise().report["model_cycle"] == {"release": "166.2", "requests": 1}
    with pytest.raises(RuntimeError):
        api.current()


def test_cancel_before_dispatch_and_between_steps():
    from threading import Event

    from birds.harness import controller as api
    cancel = Event()
    cycle = api.ACTIVE.cycle()
    stages = cycle.schedule(lambda: [], cancel)
    assert next(stages) == "model"
    cancel.set()
    with pytest.raises(api.Stopped):
        cycle.request(lambda: pytest.fail("late inference"))
    assert next(stages) == "stopped" and cycle.calls == 0


def test_independent_worker_is_cancelled_and_does_not_log_private_data():
    from threading import Event

    from birds.harness import controller as api
    cancel = Event()
    cancel.set()
    with pytest.raises(api.Stopped):
        api.request(lambda **kw: pytest.fail("late parallel worker"), cancel=cancel)
    assert api.request(lambda prompt: prompt, "result") == "result"


def test_release_isolation_and_transport_failures_are_not_retried():
    from birds.harness import controller as api

    @api.driven
    def nested():
        api.request(lambda: True)
        return Obj(report={})

    @api.driven
    def outer():
        def fail():
            raise TimeoutError
        with pytest.raises(TimeoutError):
            api.request(fail)
        assert nested().report["model_cycle"]["requests"] == 1
        return Obj(report={})

    assert outer().report["model_cycle"]["requests"] == 1


def test_file_validation_and_conservative_delivery():
    from birds.harness.controller import delivery
    assert [delivery.file_issue(size, 10) for size in (None, 0, 10, 11)] == [
        "missing", "empty", None, "too_large"]
    assert delivery.disposition("missing", allowed=True) == "repair"
    assert delivery.disposition("missing", allowed=True, reminded=True) == "report"
    assert delivery.disposition("unknown", allowed=True) == "report"
    assert delivery.disposition("present") == "deliver"
    assert delivery.review_issue({"defects": 1, "checked": False}) == "defects"
    assert delivery.review_issue({"rendered": False}) == "unchecked"
    assert delivery.review_issue({"checked": True}) is None
    opts = dict(answered=True, attempted=False, unsafe=False, room=True, question=False)
    assert delivery.missing_formats(["xlsx"], **opts)
    for k in opts:
        assert not delivery.missing_formats(["xlsx"], **{**opts, k: not opts[k]})

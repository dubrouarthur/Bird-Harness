"""Contract tests for the shared H166 browser policy. No provider or browser required."""

import json
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from birds.harness.h166 import browser, project_review


@dataclass(frozen=True)
class Report:
    outcomes: tuple
    ran = True
    reason = ""
    phone_only = ()

    @property
    def played(self):
        return [r for r in self.outcomes if not r.timed]


def row(passed=False, *, timed=False, never=False):
    return SimpleNamespace(passed=passed, ran=not timed, timed=timed, not_started=never,
                           vacuous=False, unplayable=False)


def case(n):
    return {"name": str(n), "steps": [{"do": "click", "target": "#test" + str(n)}],
            "expect": {"text": "confirmed" + str(n)}}


def observe(state, batch, rows, *, head="git", web_input="html"):
    trial = browser.BrowserTurn(state, head=head, web_input=web_input, entry="index.html",
                                saved=state.get("page_checks", []), requested=batch, inspecting=False)
    report = trial.align(Report(tuple(rows)), lambda c: row(timed=True))
    trial.observe(report, render_ok=True, omitted=trial.missing, capacity=6)
    page = {"head": head, "checked": True, "ok": False, "problems": ["sample"]}
    trial.finish(page, report, render_ok=True, omitted=trial.missing, gaps=True,
                 outage=False, failures=1, verified=False)
    state["last_page"] = page
    return trial, report


def test_unknown_action_different_diagnostics_then_resume():
    state = {}
    one, two, three = [case(i) for i in range(3)]
    a, _ = observe(state, [one, two, three], [row(timed=True), row(), row(True)])
    assert len(a.blocked) == 1
    for target in [4, 5]:
        renamed = dict(one, name="alias", expect={"text": "changed"})
        a, report = observe(state, [renamed, case(target), three], [row(target == 5), row(True)])
        assert len(report.outcomes) == 3 and report.outcomes[0].timed and a.skip == {0}
    page = json.loads(json.dumps(state["last_page"]))
    assert "#test" not in json.dumps(page["unresolved"])
    assert browser.browser_retry_stop(page, "git", {"checks": [case(6)]})
    browser.bind_inputs(page, "documentation", "html")
    assert browser.browser_retry_stop(page, "documentation", {})
    assert not browser.browser_retry_stop(page, "source_edit", {})
    assert not browser.bind_inputs(page, "source_edit", "changed")
    assert browser.page_gate(page, "documentation", unproven=False, prior_error="", repair="") is None
    assert browser.page_gate(page, "source_edit", unproven=False, prior_error="", repair="") == ("check", "")


@pytest.mark.parametrize("never", [True, False])
def test_one_confirmed_unstarted_deferral_only(never):
    state = {}
    for i in range(3):
        observe(state, [case(i), case(9)], [row(timed=True, never=never), row(True)])
    assert len(state["last_page"]["unresolved"]["suites"]) == (2 if never else 3)
    observe(state, [case(5), case(9)], [row(timed=True, never=never), row(True)])
    assert browser.browser_retry_stop(state["last_page"], "git", {})


def test_missing_row_preserves_denominator_and_blocks_replay():
    state = {}
    a, report = observe(state, [case(0), case(1)], [row(True)])
    assert len(report.outcomes) == 2 and report.outcomes[1].timed
    assert browser.action_id(case(1), "index.html") in a.blocked
    b = browser.BrowserTurn(state, head="git", web_input="html", entry="index.html",
                            requested=[case(1), case(0)], saved=[], inspecting=False)
    assert b.redundant and b.skip == {0}


def test_only_progress_can_reset_a_streak():
    history = {"web_input": "html", "suites": ["a", "b"], "partial": True}
    for pending, expected in [({"a"}, 1), ({"a", "c"}, 3), ({"a", "b", "c"}, 3)]:
        page = {"head": "git", "ok": False}
        browser.record_browser(page, history, "html", [case(0)], [], old_pending={"a", "b"}, pending=pending,
                               measured=True, gaps=True, unplayable=False)
        assert len(page["unresolved"]["suites"]) == expected


def test_host_shell_evidence_is_separate_and_read_only():
    live = {"has_terminal": True}
    state = {"last_page": {"head": "git", "ok": True}}
    assert "project_run" in project_review.terminal_hint(live, state, "Vérifie au terminal")
    assert not project_review.terminal_hint(live, state, "Vérifie au terminal")
    state["last_run"] = {"head": "git"}
    assert not project_review.terminal_hint({"has_terminal": True}, state, "Run the command line")
    names = ["safe.js", "wrong;path.js", "../file.js", "src/check.mjs", "unchanged.js"]
    files = {"index.html": "", **dict.fromkeys(names, "")}
    changes = dict.fromkeys(names[:-1], "edit")
    assert project_review.syntax_check("index.html", files, names, changes) == (
        "node --check ./safe.js && node --check ./src/check.mjs"
    )

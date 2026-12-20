from pathlib import Path
import copy
import subprocess

import pytest

from birds import standalone as cli
from birds.canvas import work, work_evidence as rules


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_search_hit_has_a_different_meaning_for_a_commit(lang):
    project = {"head": "tip", "made": []}
    log = rules.ReadProgress()
    project["last_run"] = dict(command="rg sample", head="tip", ok=True, complete=True, exit=0)
    log.observe(1, project, "project_run", {"command": "rg sample"},
                "exit 0\nx:1:PRIVATE_VALUE", eligible=True)
    direct = log.advice(1, project, lang)
    note = log.advice(1, project, lang, commit_requested=True)
    assert note != direct and "commit" in note and "PRIVATE_VALUE" not in note
    assert "answer now" not in note and "réponds maintenant" not in note
    assert not log.advice(2, project, lang, commit_requested=True)
    assert not log.advice(1, {"head": "next"}, lang, commit_requested=True)


@pytest.mark.parametrize("case", ["changed", "fresh", "clean", "failed", "cancel", "stale", "branch",
                                  "staged", "mixed", "orphan", "unknown", "no-request"])
def test_read_only_git_reminder_after_observed_test(tmp_path, monkeypatch, case):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    def git(*args):
        return subprocess.check_output(["git", *args], timeout=10).decode().strip()

    git("init", "-q", "-b", "main")
    Path("price.py").write_text("value=1\n")
    git("add", "price.py")
    git("-c", "user.name=Local", "-c", "user.email=local@example.invalid", "commit", "-qm", "Initial")
    oid = git("rev-parse", "HEAD")
    active = []
    rpc = cli.Project.rpc

    def track(project, name, args):
        if not active:
            active.append(project)
        return rpc(project, name, args)

    monkeypatch.setattr(cli.Project, "rpc", track)
    seen = []
    original = work.Loop.run

    def inspect(self, *args, **kwargs):
        live = self.live
        seen.append(1)
        if case == "no-request":
            assert "review_pending" not in live
            return original(self, *args, **kwargs)
        if case != "clean":
            Path("price.py").write_text("value=2\n")
        if case == "staged":
            git("add", "price.py")
        if case == "branch":
            git("switch", "-q", "-c", "other")
        if case == "mixed":
            Path("outside.txt").touch()
        if case == "orphan":
            git("switch", "-q", "--detach")
        head = active[0].rpc("head", {})["head"]
        assert head
        before = (git("status", "--porcelain"), git("rev-parse", "HEAD"))
        check = {"head": head, "confirmed_summary": True, "status": "ok"}
        if case == "failed":
            check["status"] = "failed"
        p = {"head": head, "made": [head], "check_evidence": {"test": check},
             "last_run": {"head": head, "complete": True, "ok": True, "exit": 0}}
        m = {"git_notice": True, "git_review_head": head, "steer_seen": case == "cancel"}
        if case == "stale":
            Path("price.py").write_text("value=3\n")
        if case == "fresh":
            m["inspection_prompts"] = 1
        previous = copy.deepcopy(m)
        pending = live["review_pending"] if case != "unknown" else lambda _: None
        def ask():
            return rules.missing_delivery(p, m, live["git_check"], pending)
        assert bool(ask()) == (case in {"changed", "fresh"})
        assert m == previous
        m["delivery_review"] = 1
        assert not ask()
        assert "shell_scope" not in live and "same_shell_index" not in live
        assert before == (git("status", "--porcelain"), git("rev-parse", "HEAD"))
        assert git("rev-parse", "HEAD") == oid
        raise StopInspection

    class StopInspection(Exception):
        pass
    monkeypatch.setattr(work.Loop, "run", inspect)
    def send(payload, timeout):
        raise StopInspection
    task = "Inspect the files." if case == "no-request" else "Fix the calculation and commit your changes."
    with pytest.raises(StopInspection):
        cli.session(task, transport=send, model="fixture", effort="high", prefix=[], external_limits=True)
    assert seen == [1]

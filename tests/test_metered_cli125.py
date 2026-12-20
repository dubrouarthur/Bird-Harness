"""Parity of the disposable CLI route without inheriting launcher credentials."""
import hashlib
import json
import os

import pytest

from birds import standalone as cli
from birds.canvas import work
from birds.harness import guard


def isolated_env(monkeypatch):
    for name in list(os.environ):
        if name == "EMAIL" or name.startswith(("GIT_", "HF_TOKEN")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("BIRD_API_KEY", "meter-fixture")


@pytest.mark.parametrize("route", ["normal", "dirty", "missing", "detached", "different", "readonly",
                                   "not_metered", "imported", "override", "no_commit", "no_name", "malformed"])
def test_metered_entry_requires_attached_named_clean_base(tmp_path, monkeypatch, route):
    isolated_env(monkeypatch)
    if route == "override":
        monkeypatch.setenv("GIT_CONFIG_COUNT", "0")
    oid = "a" * 40 if route != "malformed" else "invalid"
    branch = {"detached": "", "different": "other"}.get(route, "main")
    ref = hashlib.sha256(branch.encode()).hexdigest()
    branches = {ref: oid, hashlib.sha256(b"main").hexdigest(): oid} if route != "missing" else {}
    first, active = [], {}
    def rpc(self, kind, args):
        if kind == "head":
            return {"head": "base"}
        assert kind == "git_receipt"
        return dict(head="base", status="dirty" if route == "dirty" else "clean", oid=oid,
                    branch=branch, ref=ref, branches=branches, changed=False)

    def send(payload, timeout):
        first.append({t["function"]["name"] for t in payload.get("tools", [])})
        assert len(first) < 10
        return {"choices": [{"message": {"content": "No action."}, "finish_reason": "stop"}]}

    init = work.Loop.__init__
    def start(self, *args, **kwargs):
        active.update(kwargs["live"])
        return init(self, *args, **kwargs)

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    monkeypatch.setattr(work.Loop, "__init__", start)
    monkeypatch.setattr(cli, "_post_completion", lambda client, url, payload, timeout: send(payload, timeout))
    task = "Fix demo on a new branch from main, run go test ./... and commit your changes."
    if route == "no_commit":
        task = "Inspect the repository."
    if route == "no_name":
        task = task.replace(" from main", "")
    taskfile, trace = tmp_path / "task", tmp_path / "trace.json"
    taskfile.write_text(task)
    if route == "imported":
        cli.session(task, model="fixture", effort="high", prefix=[], transport=send,
                    external_limits=True, trajectory=trace, _route=True)
    else:
        options = ["--task-file", str(taskfile), "--trajectory", str(trace),
                   "--base-url", "https://meter.invalid/v1", "--isolated"]
        if route != "not_metered":
            options.append("--external-limits")
        if route == "readonly":
            options.append("--read-only")
        assert cli.main(options) in (0, 1)
    assert ("project_commit" in first[0]) == (route == "normal")
    for key in ("take_go_summary", "retain_repository_context", "unsubmitted"):
        assert bool(active.get(key)) == (route == "normal")
    assert "meter-fixture" not in json.dumps(json.loads(trace.read_text()))


@pytest.mark.parametrize("override", ["GIT_CONFIG", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "EMAIL"])
def test_inline_rechecks_environment_before_staging(monkeypatch, override):
    isolated_env(monkeypatch)
    project = object.__new__(cli.Project)
    project.prefix = []
    project._inline_commit = cli._METERED_CLI
    assert project._local_commit_enabled()
    monkeypatch.setenv(override, "synthetic-override")
    monkeypatch.setattr(cli.subprocess, "run", lambda *a, **k: pytest.fail("worker started"))
    with pytest.raises(guard.ToolError, match="unavailable"):
        project.rpc("project_commit", {})


def test_cli_worker_still_scrubs_environment(monkeypatch):
    isolated_env(monkeypatch)
    monkeypatch.setenv("ROUTE_SENTINEL", "host-only")
    def run(argv, **kwargs):
        assert not {"ROUTE_SENTINEL", "BIRD_API_KEY"} & kwargs["env"].keys()
        assert argv[0] == cli.sys.executable
        return cli.SimpleNamespace(stdout='{"head":"base"}')
    monkeypatch.setattr(cli.subprocess, "run", run)
    project = cli.Project([], [])
    project._inline_commit = cli._METERED_CLI
    project.rpc("head", {})

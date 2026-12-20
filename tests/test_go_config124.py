"""Selection overrides in a sandbox cannot certify an unqualified full suite."""
import os

import pytest

from birds import standalone as cli


@pytest.mark.parametrize("source,accepted", [
    ("clean", True), ("off", True), ("environment", False), ("explicit", False),
    ("default", False), ("xdg", False), ("unreadable", False),
])
def test_worker_go_configuration_only_revokes_host_proof(tmp_path, monkeypatch, source, accepted):
    for key in ("GOENV", "GOFLAGS", "XDG_CONFIG_HOME"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    secret = "TestPrivateSelection"
    flag = "-run=^" + secret + "$"
    if source == "environment":
        monkeypatch.setenv("GOFLAGS", flag)
        monkeypatch.setenv("GOENV", "off")
    elif source != "clean":
        base = tmp_path / (".config" if source != "xdg" else "conf")
        settings = base / "go" / "env"
        settings.parent.mkdir(parents=True)
        if source == "unreadable":
            settings.mkdir()
        else:
            settings.write_text("GOFLAGS=" + flag + "\n")
        if source == "explicit":
            private = tmp_path / "custom.env"
            settings.rename(private)
            monkeypatch.setenv("GOENV", str(private))
        elif source == "off":
            monkeypatch.setenv("GOENV", "off")
        elif source == "xdg":
            monkeypatch.setenv("XDG_CONFIG_HOME", str(base))
    executable = tmp_path / "go"
    executable.write_text("#!/bin/sh\ncat <<'EOF'\n=== RUN   TestFixture\n--- PASS: TestFixture (0.00s)\n"
                          "PASS\nok  local.invalid/demo 0.003s\nEOF\n")
    executable.chmod(0o700)
    repo = tmp_path / "project"
    repo.mkdir()
    monkeypatch.chdir(repo)
    host = cli.Project(["env"], [])
    host.submit_ref = lambda *_: None
    shown = host.execute("project_run", {"command": "go test -count=1 -v ./..."})
    last = host.state["last_run"]
    assert last["exit"] == 0 and "--- PASS: [REDACTED]" in shown
    assert host.take_go_summary(last, shown, "Run go test ./...") is accepted
    assert secret not in repr(host.records) + repr(host.state) + shown

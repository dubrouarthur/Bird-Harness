"""Restoring an evicted read does not grant another shell command."""

import pytest
from test_overlapping_reads import read, simulate
from test_restored_reads import EDIT

from birds import standalone


@pytest.mark.parametrize("recover", [True, False])
def test_restored_read_keeps_the_shell_budget(monkeypatch, recover):
    native = standalone.Project._perform
    executed = []

    def step(self, name, args):
        if name != "project_run":
            return native(self, name, args)
        command = args["command"]
        assert command.startswith("echo inspect-")
        executed.append(command)
        self.state["last_run"] = dict(command=command, head=self.state["head"],
                                      ok=True, complete=True, exit=0, directory="")
        return "exit 0\nok"

    monkeypatch.setattr(standalone.Project, "_perform", step)
    inspections = [("project_run", {"command": f"echo inspect-{n}"}) for n in range(10)]
    page = read(51, 60)
    plan = [page, EDIT, *inspections[:6], *([page] if recover else []), *inspections[6:]]
    report, _ = simulate(monkeypatch, plan)
    assert report.get("read_restorations", 0) == int(recover)
    assert executed == [f"echo inspect-{n}" for n in range(8)]
    assert report["runs_refused"] == 2

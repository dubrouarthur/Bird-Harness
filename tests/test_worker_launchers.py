"""Local scratch repositories, synthetic actions and real worker/launcher processes."""
import os
import shutil
import sys
from pathlib import Path

import pytest

from birds import standalone
from birds.harness import guard


@pytest.mark.parametrize("runner", ["pytest", "npm"])
@pytest.mark.parametrize("passing", [True, False])
def test_local_worker_in_the_full_loop(monkeypatch, tmp_path, runner, passing):
    if not shutil.which("env") or not Path("/bin/sh").is_file():
        pytest.skip("This worker needs a POSIX shell")
    if runner == "npm" and not all(shutil.which(exe) for exe in ("npm", "node")):
        pytest.skip("Node and npm unavailable")
    root = tmp_path / "demo"
    root.mkdir()
    monkeypatch.chdir(root)
    expected = 3 if passing else 4
    if runner == "pytest":
        (root / "test_demo.py").write_text(f"def test_total(): assert 1 + 2 == {expected}\n")
        cmd, task = "PYTHONPATH=. python3 -m pytest -q", "Run pytest."
    else:
        (root / "package.json").write_text('{"scripts":{"test":"node --test"}}')
        (root / "test.js").write_text(
            "const t = require('node:test'); const assert = require('node:assert/strict');"
            f" t('total', () => assert.equal(1+2, {expected}));"
        )
        cmd, task = "npm test", "Run npm test."
    # A local subprocess with no inherited credentials or npm update checks.
    prefix = ["env", "-i", f"HOME={tmp_path}", f"TMPDIR={tmp_path}", "NPM_CONFIG_OFFLINE=true",
              "NPM_CONFIG_UPDATE_NOTIFIER=false", "LANG=C.UTF-8",
              f"PATH={Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"]
    sends, outputs = [], []

    def send(payload, timeout):
        sends.append(1)
        assert len(sends) <= 5
        if len(sends) == 1:
            call = {"id": "request", "type": "function",
                    "function": {"name": "project_run", "arguments": {"command": cmd}}}
            return {"choices": [{"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}]}
        outputs.extend(m["content"] for m in payload["messages"] if m.get("role") == "tool")
        return {"choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]}

    result = standalone.session(task, model="fixture", transport=send, effort="default",
                                prefix=prefix, external_limits=True)
    assert result["stop"] == "answer"
    exit_line = "exit 0\n" if passing else "exit 1\n"
    assert any(line.startswith(guard.wrap_untrusted(exit_line, "en")) for line in outputs)
    if passing:
        assert len(sends) == 2 and result["answer"] == "Done." and not result["outstanding"]
    else:
        assert "failed" in result["outstanding"] and result["answer"] != "Done."

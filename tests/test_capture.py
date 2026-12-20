"""Linux worker pipe and bounded capture regressions. No network or model."""
import io
import json
import os
import subprocess
import sys

import pytest

from birds import standalone as runner
from birds.canvas import work, work_evidence


def collect(monkeypatch, stream, *, pages=True, code=0):
    class Command:
        stdout = stream
        returncode = code

        def poll(self):
            return code

        def wait(self, timeout=None):
            return code

    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: Command())
    worker = {}
    exec(runner.WORKER.split("def main(name,a):")[0], worker)  # noqa: S102 - constant worker, stubbed Popen
    return worker["run"]({"command": "pytest -q", "_page_capture": pages})


def test_open_pipe_after_exit_cannot_verify_or_trigger_replay(monkeypatch):
    # Simulate the write end inherited by a descendant, without spawning it.
    read_fd, held_fd = os.pipe()
    with os.fdopen(read_fd, "rb") as stream, os.fdopen(held_fd, "wb", buffering=0) as writer:
        writer.write(b"1 passed in 0.01s\npartial-value")
        got = collect(monkeypatch, stream)
        assert stream.closed
    assert got["capture_incomplete"] is True and got["exit"] == 0 and not got["timed_out"]
    assert "partial-value" not in repr(got) and "1 passed" not in repr(got)
    assert "page_capture" not in got
    monkeypatch.setattr(runner.Project, "rpc", lambda *args: {"head": "a", **got})
    project = runner.Project([], [])
    args = {"command": "pytest -q"}
    text = project.execute("project_run", args)
    state = project.state
    receipt = state["last_run"]
    assert "incomplete" in text and "exit 0" in text
    assert receipt["exit"] == 0 and receipt["unverified"] and not receipt["complete"]
    assert not work_evidence.replayable(receipt)
    work_evidence.observe(state, args, receipt, text)
    assert "unconfirmed" in work_evidence.summary(state, "a", "en")
    assert not work_evidence.retry(state, "b", subdirectories=True)
    loop = work.Loop(None, {"project_run": object()}, work.WorkPolicy(), project=state, head=lambda: "b")
    action = loop._gate({"gates": 0}, "")
    assert not action or action[0] != "rerun"


def test_read_error_suppresses_every_fragment_and_diagnostic(monkeypatch):
    class Broken(io.BytesIO):
        def read(self, size=-1):
            value = super().read(size)
            if value:
                return value
            raise OSError("private exception details")

    stream = Broken(b"fragment\n" * 2500)
    got = collect(monkeypatch, stream, code=7)
    assert stream.closed and got["capture_incomplete"] and got["exit"] == 7
    assert "page_capture" not in got and "fragment" not in repr(got) and "private" not in repr(got)


@pytest.mark.parametrize("size", [12000, 12001, 131072, 131073])
def test_full_text_only_inside_byte_window_and_with_host_consent(monkeypatch, size):
    raw = ("é" * (size // 2)).encode() + b"x" * (size % 2)
    result = collect(monkeypatch, io.BytesIO(raw), code=1)
    if 12000 < size <= 131072:
        assert result["page_capture"].encode() == raw
    else:
        assert "page_capture" not in result
    assert ("bytes omitted" in result["output"]) == (size > 12000)
    assert result["exit"] == 1 and not result.get("capture_incomplete")
    for flag in (False, 1, "true", None):
        legacy = collect(monkeypatch, io.BytesIO(raw), pages=flag, code=1)
        assert "page_capture" not in legacy and legacy["output"] == result["output"]


@pytest.mark.parametrize("middle", [
    b"\x00", b"\xff", b"\x08", b"-----BEGIN OPENSSH " b"PRIVATE KEY-----", b"-----BEGIN " b"PRIVATE KEY-----",
])
def test_binary_or_sensitive_middle_never_gets_a_page(monkeypatch, middle):
    raw = b"x" * 8182 + middle + b"\n" + b"y" * 10000
    result = collect(monkeypatch, io.BytesIO(raw))
    assert "page_capture" not in result
    if b"PRIVATE KEY" in middle:
        assert "redacted" in result["output"] and "yyyy" not in result["output"]


def run_worker(tmp_path, command):
    args = {"command": command, "timeout_s": 1, "_page_capture": True}
    proc = subprocess.run([sys.executable, "-IB", "-c", runner.WORKER], cwd=tmp_path,
                          input=json.dumps(["project_run", args]), capture_output=True,
                          text=True, timeout=6, check=True)
    return json.loads(proc.stdout)


def test_pipe_eof_does_not_cancel_process_deadline(tmp_path):
    result = run_worker(tmp_path, "exec 1>&- 2>&-; sleep 5")
    assert result["timed_out"] and result["exit"] != 0 and "page_capture" not in result


def test_live_pipe_timeout_cannot_page_an_interrupted_command(tmp_path):
    result = run_worker(tmp_path, "printf '%15000s' x; sleep 5")
    assert result["timed_out"] and result["exit"] != 0 and "page_capture" not in result


def test_real_merged_stream_preserves_order_and_exit(tmp_path):
    result = run_worker(tmp_path, "printf '%13000s' x; printf 'last line\\n' >&2; exit 7")
    assert result["exit"] == 7 and not result["timed_out"] and not result.get("capture_incomplete")
    assert result["page_capture"] == " " * 12999 + "xlast line\n"
    assert result["output"].endswith("xlast line\n") and "bytes omitted" in result["output"]

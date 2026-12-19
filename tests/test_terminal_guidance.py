"""New and resumed CLI sessions. Synthetic files, PTY and local transport doubles only."""
import base64
import errno
import json
import os
import select
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import Mock, call

import httpx
import pytest

import birds
from birds import standalone, terminal, terminal_session

TOKEN = "fixture-local-key-do-not-show"
EXPORT = "bird-output-sample"
WORKER = "b" * 64


def refuse(*args, **kwargs):
    pytest.fail("unexpected Docker or network activity")


@pytest.fixture
def local(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setenv("BIRD_API_KEY", TOKEN)
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr(terminal_session, "interactive", lambda: True)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(standalone, "_post_completion", refuse)
    monkeypatch.setattr(terminal, "_docker", refuse)
    root = tmp_path / EXPORT
    (root / "src").mkdir(parents=True)
    (root / "src/report.py").write_text("print(1)")
    (root / "read me.txt").write_text("version one")
    return root


def report(capsys):
    shown = capsys.readouterr()
    assert TOKEN not in shown.out + shown.err
    assert "\033" not in shown.out + shown.err
    return shown.out + shown.err


def ask(monkeypatch, *lines):
    monkeypatch.setattr("builtins.input", Mock(side_effect=lines))


def export(text="result"):
    return json.dumps([[["src/report.py", base64.b64encode(text.encode()).decode()]], 0]).encode()


@pytest.mark.parametrize("route", ["shell", "browse", "prompt"])
def test_resume_uploads_only_approved_files_preserving_project_paths(route, local, monkeypatch, capsys):
    argv = {"shell": ["resume", EXPORT], "browse": ["resume"], "prompt": []}[route]
    commands = {"shell": [], "browse": ["/resume 1"], "prompt": ["/resume", "/resume 1"]}[route]
    ask(monkeypatch, *commands, "/status", "/files", "/remove 1", "/paste", "Fix it.", "", "Then test.", "/send",
        "/files", "/status", "/help", "/continue", "/quit")
    docker = Mock(side_effect=[b"ready", b"image", WORKER.encode(), b"1", export(), b""])
    session = Mock(return_value={"answer": "Done.", "outstanding": "", "stop": "answer"})
    monkeypatch.setattr(terminal, "_docker", docker)
    monkeypatch.setattr(standalone, "session", session)
    assert terminal.main(argv) == 0
    session.assert_called_once()
    request = session.call_args.args[0]
    assert request.startswith("Fix it.\n\nThen test.") and "src/report.py" in request
    assert EXPORT not in request and "read me.txt" not in request and "version one" not in request
    assert TOKEN not in str(session.call_args)
    assert json.loads(docker.call_args_list[3].kwargs["stdin"]) == [
        ["src/report.py", base64.b64encode(b"print(1)").decode()]]
    assert docker.call_args == call("rm", "-f", WORKER) and TOKEN not in str(docker.call_args_list)
    assert (local / "read me.txt").read_text() == "version one"
    assert (local / "src/report.py").read_text() == "print(1)"
    assert len(list(local.parent.iterdir())) == 2
    output = report(capsys)
    assert "No chat" in output and "Sandbox time left" in output and "No unfinished turn" in output


@pytest.mark.parametrize("bad", ["absolute", "parent", "link", "child_link", "hardlink", "binary", "secret",
                                  "private_name", "credential", "oversize", "many", "empty", "wrong"])
def test_resume_is_local_and_rejects_unsafe_or_incomplete_imports(local, monkeypatch, bad, capsys):
    name = EXPORT
    file = local / "src/report.py"
    if bad == "absolute":
        name = str(local)
    elif bad == "parent":
        name = "../" + EXPORT
    elif bad == "link":
        Path("bird-output-link").symlink_to(local)
        name = "bird-output-link"
    elif bad == "child_link":
        (local / "link").symlink_to(file)
    elif bad == "hardlink":
        os.link(file, local / "copy")
    elif bad == "binary":
        file.write_bytes(b"partial\x00")
    elif bad == "secret":
        file.write_text("api_key=synthetic-secret-material")
    elif bad == "private_name":
        (local / ("example-" + TOKEN)).touch()
    elif bad == "credential":
        file.write_text(TOKEN)
    elif bad == "many":
        for i in range(terminal.MAX_INPUTS):
            (local / f"note-{i}.txt").touch()
    elif bad == "oversize":
        file.write_bytes(b"s" * (terminal.MAX_INPUT_BYTES + 1))
    elif bad == "empty":
        name = "bird-output-empty"
        Path(name).mkdir()
    elif bad == "wrong":
        name = "bird-output-does-not-exist"
    ask(monkeypatch)
    assert terminal.main(["resume", name]) == 1
    text = report(capsys)
    assert "Cannot reopen" in text and "synthetic-secret" not in text and "report.py" not in text


def test_changed_export_requires_new_approval(local, monkeypatch, capsys):
    changed = local / "src/report.py"
    source = iter(["Inspect it", "/clear", "/quit"])

    def read(_):
        changed.write_text("different content")
        return next(source)

    monkeypatch.setattr("builtins.input", read)
    assert terminal.main(["resume", EXPORT]) == 0
    assert "Attachment refused" in report(capsys)


def test_resume_cannot_send_an_unselected_task_or_mix_sources(local, monkeypatch, capsys):
    ask(monkeypatch, "No selection", "/resume 9", "Invalid", "/resume 1", "/add missing.txt", "/quit")
    assert terminal.main(["resume"]) == 0
    text = report(capsys)
    assert "Choose /resume" in text and "Cannot reopen" in text and "before attaching" in text
    assert "missing.txt" not in text


def test_paste_cancel_and_help_do_not_send_or_echo(local, monkeypatch, capsys):
    ask(monkeypatch, "/paste", "/quit", "my private draft", "/cancel", "/paste", TOKEN, "/send", "/help files",
        "/help model", "/help resume", "/help paste", "/examples", "/status", "/remove 999", "/exit")
    assert terminal.main([]) == 0
    text = report(capsys)
    assert "my private draft" not in text and "Draft discarded" in text
    assert "Remove possible keys" in text and "512 KiB" in text


@pytest.mark.parametrize("retry", [True, False])
def test_provider_disconnect_preserves_files_and_never_implicitly_retries(local, monkeypatch, capsys, retry):
    ask(monkeypatch, "Fix the issue", "/status", "/files", "/help", *(["/continue"] if retry else []), "/quit")
    docker = Mock(side_effect=[b"ready", b"image", WORKER.encode(), export("before"),
                               *([export("after")] if retry else []), b""])
    session = Mock(side_effect=[httpx.ReadTimeout(TOKEN), {"answer": "Done", "stop": "answer", "outstanding": ""}])
    monkeypatch.setattr(terminal, "_docker", docker)
    monkeypatch.setattr(standalone, "session", session)
    assert terminal.main([]) == int(not retry)
    assert session.call_count == 1+int(retry)
    if retry:
        first, follow_up = session.call_args_list
        assert first.kwargs["prefix"] == follow_up.kwargs["prefix"]
        assert first.kwargs["conversation"] is follow_up.kwargs["conversation"]
        assert "Continue the unfinished task" in follow_up.args[0]
    text = report(capsys)
    assert "No automatic retry" in text and "billed" in text and "/continue" in text
    assert docker.call_args == call("rm", "-f", WORKER)
    stored = {(p/"src/report.py").read_text() for p in local.parent.glob("bird-output-*") if p != local}
    assert stored == ({"before", "after"} if retry else {"before"})


def test_active_diff_masks_prompted_key(local, monkeypatch, capsys):
    ask(monkeypatch, "/diff --patch", "/quit")
    monkeypatch.delenv("BIRD_API_KEY")
    monkeypatch.setattr(terminal, "_diff", lambda *args: print("example " + TOKEN))
    assert not terminal_session._next(local, TOKEN, True, model="test", turn=2,
                                      started=time.monotonic(), incomplete=False)
    assert "example [redacted]" in report(capsys)


@pytest.mark.parametrize("route", [[], ["resume"], ["resume", EXPORT]])
def test_redirected_output_blocks_listing_and_reopening(route, local, monkeypatch, capsys):
    monkeypatch.setattr(terminal_session, "interactive", lambda: False)
    monkeypatch.setattr("builtins.input", refuse)
    assert terminal.main(route) == 1
    text = report(capsys)
    assert "require a terminal" in text and EXPORT not in text and "report.py" not in text


@pytest.mark.parametrize("patch", [True, False])
def test_direct_diff_masks_keys_in_paths_and_content(local, monkeypatch, capsys, patch):
    key = "arbitrary-7654321"
    monkeypatch.setenv("HF_TOKEN", key)
    (local / (key + ".txt")).write_text("ordinary line\n")
    (local / "read me.txt").write_text("example " + key + "\n")
    Path("read me.txt").write_text("old line " + TOKEN + "\n")
    assert terminal.main(["diff", EXPORT] + (["--patch"] if patch else [])) == 1
    text = report(capsys)
    assert key not in text and "[redacted].txt" in text
    if patch:
        assert "content omitted" in text and "ordinary line" in text


@pytest.mark.parametrize("request_text", [TOKEN, "api_key = 'synthetic-secret-material'", "password: sample-pass",
                                         "Authorization: Basic operator", "Basic dXNlcjpwYXNz", "Basic Xzphaaaa",
                                         '{"Authorization": "Basic xyz"}', "Basic YTpi",
                                         "Authorization: Bearer something-long", "secret = '123'"])
def test_every_task_entry_refuses_secret_before_docker(local, monkeypatch, capsys, request_text):
    task = local.parent / "task.txt"
    task.write_text("Review the project\n" + request_text)
    for mode in ([], ["start"]):
        assert terminal.main([*mode, "--", request_text]) == 1
        assert terminal.main([*mode, "--task-file", str(task)]) == 1
    ask(monkeypatch, "/paste", "Review the project", request_text, "/send", "/quit")
    assert terminal.main([]) == 0
    ask(monkeypatch, "/paste", "Review the project", request_text, "/send", "/quit")
    assert terminal_session._next(local, "transient", True, model="test", turn=2,
                                  started=time.monotonic(), incomplete=False) == ""
    text = report(capsys)
    assert request_text not in text and text.count("Remove possible keys") == 6


@pytest.mark.parametrize("task", ["Add basic validation", "Write basic documentation.", "Create basic examples",
                                  "Make basic HTML"])
def test_ordinary_task_is_not_mistaken_for_http_basic_auth(local, monkeypatch, capsys, task):
    ask(monkeypatch, task)
    assert terminal_session._next(None, TOKEN, True, model="test", turn=2,
                                  started=time.monotonic(), incomplete=False) == task
    assert "Remove possible keys" not in report(capsys)


@pytest.mark.parametrize("kind", ["file", "parent", "hard"])
def test_task_file_rejects_all_links_even_for_innocuous_text(local, monkeypatch, capsys, kind):
    target = local / "task.txt"
    target.write_text("Review the project")
    path = local.parent / "link"
    if kind == "parent":
        path.symlink_to(local, target_is_directory=True)
        path /= "task.txt"
    elif kind == "file":
        path.symlink_to(target)
    else:
        os.link(target, path)
    assert terminal.main(["start", "--task-file", str(path)]) == 1
    assert "permissions and links" in report(capsys)


def test_task_file_rejects_dotenv_even_without_recognizable_patterns(local, capsys):
    task = local.parent / ".env"
    task.write_text("SERVICE_CONFIG=synthetic-fixture")
    assert terminal.main(["--task-file", str(task)]) == 1
    assert "without secrets" in report(capsys)


@pytest.mark.parametrize("failure", [httpx.ReadTimeout(TOKEN), ValueError(TOKEN)])
def test_legacy_start_exports_before_cleanup_on_interruption(local, monkeypatch, capsys, failure):
    docker = Mock(side_effect=[WORKER.encode(), export("work in progress"), b""])
    client = Mock(side_effect=failure)
    monkeypatch.setattr(terminal, "_docker", docker)
    monkeypatch.setattr(standalone, "main", client)
    assert terminal.main(["start", "Write a project report"]) == 1
    assert client.call_count == 1 and docker.call_args == call("rm", "-f", WORKER)
    assert "Task incomplete" in report(capsys)
    stored = [(p / "src/report.py").read_text() for p in local.parent.glob("bird-output-*") if p != local]
    assert stored == ["work in progress"]


@pytest.mark.parametrize("chat", [True, False])
@pytest.mark.parametrize("failure", [httpx.ReadTimeout(TOKEN), ValueError(TOKEN)])
def test_interrupted_or_invalid_reply_is_exported_once_before_cleanup(local, monkeypatch, capsys, chat, failure):
    ask(monkeypatch, "Review the project", "/quit")
    docker = Mock(side_effect=[b"ready", b"image", WORKER.encode(), export("work in progress"), b""])
    session = Mock(side_effect=failure)
    monkeypatch.setattr(terminal, "_docker", docker)
    monkeypatch.setattr(standalone, "session", session)
    task = local.parent / "instructions.txt"
    task.write_text("Review the project")
    assert terminal.main([] if chat else ["--task-file", str(task)]) == 1
    assert session.call_count == 1 and session.call_args.args[0] == "Review the project"
    assert docker.call_args == call("rm", "-f", WORKER)
    assert "No automatic retry" in report(capsys)
    stored = [(p / "src/report.py").read_text() for p in local.parent.glob("bird-output-*") if p != local]
    assert stored == ["work in progress"]


@pytest.mark.parametrize("width", [16, 20, 32, 48])
def test_narrow_selection_preserves_distinct_suffixes(local, monkeypatch, capsys, width):
    monkeypatch.setenv("COLUMNS", str(width))
    for suffix in ("left", "right"):
        (local / ("long" * 11 + "-" + suffix + ".py")).write_text("print(1)")
    ask(monkeypatch, "/files", "/quit")
    assert terminal.main(["resume", EXPORT]) == 0
    text = "".join(report(capsys).split())
    for suffix in ("left", "right"):
        assert text.count("long" * 11 + "-" + suffix + ".py") == 2


@pytest.mark.parametrize("width,switch", [(32, "NO_COLOR"), (48, "--no-color"), (72, "dumb")])
@pytest.mark.skipif(sys.platform not in ("linux", "darwin"), reason="POSIX PTY and safe directory reads")
def test_real_pty_offline_navigation(local, width, switch):
    import fcntl
    import pty
    import termios

    # Load the package in isolated mode, including any independently staged UI overlay.
    program = """import sys
sys.path.insert(0,sys.argv[1])
import birds
birds.__path__.insert(0,sys.argv[2])
from birds import terminal

def forbidden(*args, **kwargs):
    raise AssertionError("Unexpected launch")
terminal._docker = terminal.standalone._post_completion = forbidden
sys.exit(terminal.main(sys.argv[3:]))
"""
    cmd = [sys.executable, "-IB", "-c", program, str(Path(birds.__file__).resolve().parents[1]),
           str(Path(terminal.__file__).resolve().parent)]
    env = {"HOME": str(local.parent), "PATH": os.defpath, "LANG": "C.UTF-8", "TERM": "xterm-256color"}
    if switch == "NO_COLOR":
        env["NO_COLOR"] = "1"
    elif switch == "dumb":
        env["TERM"] = "dumb"
    else:
        cmd.append(switch)
    master, slave = pty.openpty()
    try:
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, width, 0, 0))
        with subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, env=env) as child:
            os.close(slave)
            slave = None
            try:
                pending = iter([b"/help", b"/resume", b"/resume 1", b"/files", b"/remove 1", b"/status",
                                b"/paste\ndraft\n/cancel\nqueued line", b"/paste\npassword='x'\n/send\nqueued line",
                                b"password='x'\nqueued line", b"/quit"])
                data, cursor = bytearray(), 0
                end = time.monotonic()+15
                while time.monotonic() < end:
                    if not select.select([master], [], [], 0.2)[0]:
                        continue
                    try:
                        chunk = os.read(master, 8192)
                    except OSError as error:
                        if error.errno == errno.EIO:
                            break
                        raise
                    if not chunk:
                        break
                    data.extend(chunk)
                    if "› ".encode() in data[cursor:]:
                        os.write(master, next(pending) + b"\n")
                        cursor = len(data)
                assert next(pending, None) is None
                assert child.wait(timeout=1) == 0, data.decode(errors="replace")
            finally:
                if child.poll() is None:
                    child.kill()
    finally:
        if slave is not None:
            os.close(slave)
        os.close(master)
    text = data.decode()
    assert "Draft discarded" in text
    assert text.count("Remove possible keys") == 2
    assert "Bird" in text and "src/report.py" in text and "1 file selected" in text
    assert TOKEN not in text and "\033" not in text and "version one" not in text
    assert max(map(len, text.splitlines())) <= width

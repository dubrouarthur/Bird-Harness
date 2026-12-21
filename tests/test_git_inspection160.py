"""Proposal classification only. No shell command in these tests is run."""

import copy

import pytest

from birds.harness.git_inspection import inspection_batch


def run(command, **extra):
    return {"name": "project_run", "arguments": {"command": command, **extra}}


def read(path, **extra):
    return {"name": "project_read", "arguments": {"path": path, **extra}}


@pytest.mark.parametrize("command", [
    "git status", "git status --short", "git diff --stat", "git diff --check",
    "pwd", "ls", "ls src", "cat pkg/my-file.py", "head -n 40 README.md",
    "tail -n 1 go.mod", "sed -n '10,20p' src/lib.go", 'sed -n "1p" main.py',
    "sed -n 7,7p src/__init__.py", "rg -n FooBar src", "grep -n _parse3 src/main.py",
    "rg -n 'class Parser' src/lib.py", 'grep -n "def parse" src/lib.py',
])
def test_literal_inspections_in_either_position(command):
    group = [read("tests/test_case.py", start=1, to_line=80), run(command)]
    before = copy.deepcopy(group)
    assert inspection_batch(group) is True
    assert inspection_batch(group[::-1]) is True
    assert group == before


def test_two_or_three_distinct_queries():
    assert inspection_batch([run("git status"), run("ls")])
    assert inspection_batch([run("pwd"), run("ls"), read("app.py", find="class App")])
    assert inspection_batch([read("app.py", start=1, to_line=20), read("app.py", start=21)])
    assert not inspection_batch([run("pwd"), run("ls"), run("pwd")])


@pytest.mark.parametrize("path", [
    "", "-", "-n", "--help", "src/-exec", "src/.git/config", ".git", ".env",
    "/", "/etc/passwd", "./foo", "../foo", "a/../b", "src//lib", "src/./lib",
    "name..ext", "file/", "foo bar", "foo\n", "foo\t", "path:1", "src/*",
    "~user/f", "$HOME/key", "file\\name", "a" * 161, "code/Ｓ.py",
    "config/credentials.json", "client.pem", "service.key", "nested/id_rsa",
    "tokens.json", "private-key", "secret.txt", "a/API_KEY.txt", "auth.json",
    "prompt.txt", "evaluator/run.py",
])
def test_both_tools_reject_unsafe_paths(path):
    assert not inspection_batch([run("pwd"), read(path)])
    assert not inspection_batch([run("pwd"), run("cat " + path)])


@pytest.mark.parametrize("command", [
    "", " ls", "pwd ", "ls -la", "ls --color", "ll", "dir", "src/ls", "/bin/ls",
    "env ls", "PATH=src ls", "command cat f", "cat", "cat -", "cat -- f",
    "cat a b", "cat f; pwd", "cat f\npwd", "ls\r", "cat\tf", "ls && pwd",
    "pwd || true", "cat a | head", "pwd >f", "cat <f", "cat f 2>&1", "ls &",
    "cat $(pwd)", "cat `pwd`", "cat *", "cat a?", "cat {a,b}", "cat f#comment",
    "git diff", "git status -s", "git status --short -u", "git diff --stat --output=f",
    "git -c alias.s=status s", "git s", "git add f", "git commit -m msg",
    "head -n -3 a", "tail -f a", "tail -n 0 a", "head -n +3 a", "sed -i 1d file",
    "sed -n '1,4w out' file", "sed -n '1e touch x' file", "sed -n '3,1p' file",
    "sed -n '1p;2p' file", "grep -n --help f", "grep -n foo bar f", "rg -n .* f",
    "rg -n --pre=cmd f", "rg -n foo -", "rg -n 'private_key' f", "rg -n 'foo f",
    'grep -n "$(pwd)" f', 'grep -n "a\nb" f', "rg -n foo", "pytest", "go test ./...",
    "python -c pass", "bash -c ls", "sudo ls", "touch file", "echo prompt", None, 1, [],
])
def test_no_unsafe_suffix_or_prefix(command):
    bad = run(command)
    assert inspection_batch([run("pwd"), bad]) is False
    assert inspection_batch([bad, read("file"), run("ls")]) is False


@pytest.mark.parametrize("bad", [
    None, [], {}, {"name": "project_run"}, {"name": "project_read", "arguments": None},
    dict(run("ls"), extra=True), run("ls", directory="src"), run("ls", background=True),
    run("ls", timeout_s=30), run("ls", view="summary"), read("a", full=True),
    read("a", start=True), read("a", start=3, to_line=1), read("a", start="1"),
    read("a", find=""), read("a", find="$(id)"), read("a", find="a" * 129),
    {"name": "project_write", "arguments": {"path": "a", "content": "text"}},
    {"name": "project_edit", "arguments": {}}, {"name": "project_commit", "arguments": {}},
    {"name": "todo_write", "arguments": {}}, {"name": "user_prompt", "arguments": {}},
])
def test_only_exact_tool_shapes(bad):
    assert inspection_batch([run("pwd"), bad, read("a")]) is False


@pytest.mark.parametrize("group", [
    None, {}, [], [run("pwd")], (run("ls"), run("pwd")),
    [run("pwd"), run("ls"), run("git status"), read("a")],
])
def test_reject_invalid_group(group):
    assert inspection_batch(group) is False

"""Exercise only local synthetic sources and receipts. No model, dataset or network."""

import json

import pytest

from birds import standalone
from birds.canvas.work_evidence import source_window

CMD = "sed -n '21,23p' demo.py"
BODY = "alpha = 31\nbeta = 22\ngamma = 3\n"


def measure(mem, command=CMD, output=BODY, *, cwd="", overrides=None, **args):
    request = dict(command=command, directory=cwd, **args)
    last = dict(request, complete=True, ok=True, exit=0, head="r0")
    last.update(overrides or {})
    return source_window({"head": "r0", "last_run": last}, mem, "r0", request, "exit 0\n" + output)


def test_returned_rows_not_requested_span():
    mem = {}
    assert measure(mem, "sed -n '21,90p' ./demo.py") == (3, 3)
    assert measure(mem, "sed -n 22,23p demo.py", "beta = 22\ngamma = 3\n") == (2, 0)
    assert measure(mem, "sed -n 22,24p demo.py", "beta = 22\ngamma = 3\nextra\n") == (3, 1)
    assert measure(mem, "sed -n 23p demo.py", "gamma = 4\n") == (1, 1)
    assert measure(mem, "sed -n 24p demo.py", "gamma = 4\n") == (1, 1)
    assert measure(mem, "grep -n gamma demo.py", "23:gamma = 4\n") == (1, 0)
    assert measure(mem, "grep -n gamma demo.py", "28:gamma = 4\n") == (1, 1)
    assert measure(mem, "grep gamma demo.py", "gamma = 4\n") == (1, 0)
    assert measure(mem, "grep -n gamma other.py", "23:gamma = 4\n") == (1, 1)
    assert measure(mem, "rg -n gamma demo.py", "23:gamma = 4\n") == (1, 0)
    assert "gamma" not in json.dumps(mem) and "demo.py" not in json.dumps(mem)


def test_relative_cwd_and_unrelated_paths():
    state = {}
    assert measure(state, "cat demo.py", cwd="pkg") == (3, 3)
    assert measure(state, "cd ./pkg && sed -n '1,3p' ./demo.py") == (3, 0)
    assert measure(state, "head -n 3 pkg/demo.py") == (3, 0)
    assert measure(state, "head -3 pkg/demo.py") == (3, 0)
    assert measure(state, "head pkg/demo.py", cwd="elsewhere") == (3, 3)
    assert measure(state, "cat /pkg/demo.py") == (3, 3)
    assert measure(state, "cat demo.py") == (3, 3)


@pytest.mark.parametrize(
    "item",
    [
        {"exit": 1},
        {"exit": False},
        {"complete": False},
        {"ok": False},
        {"head": "r1"},
        {"timed_out": True},
        {"background": True},
        {"changed_during_run": True},
        {"unverified": True},
        {"directory": "elsewhere"},
        {"command": "head demo.py"},
        {"suite_issue": True},
        {"error": "issue"},
    ],
)
def test_requires_successful_unchanged_receipt(item):
    state = {}
    assert measure(state, overrides=item) is None and not state


@pytest.mark.parametrize(
    "cmd",
    [
        "git add -- demo.py",
        "cat demo.py | tail",
        "sed -i expr demo.py",
        "sed -n '/foo/p' demo.py",
        "cat file1 file2",
        "cat ../demo.py",
        "cd foo && cd bar && cat demo.py",
        "grep -n FOO dir/*",
        "pytest",
        "sed -n 1p demo.py; echo hi",
        "cat $SOURCE",
        "cat demo.py && true",
        "head -c 80 demo.py",
        "cat demo.py > output",
        "cat demo.py # hi",
        "cat 'demo.py",
        "cd /tmp && pytest",
        "cat demo.py\ntrue",
    ],
)
def test_unsupported_commands_preserve_original_behavior(cmd):
    state = {}
    assert measure(state, cmd) is None and not state


@pytest.mark.parametrize(
    "data",
    [
        "",
        "\n  \n",
        "aaa\n[... 9 bytes omitted ...]\n",
        "[truncated output with a possible private key redacted]",
        "[diagnostic excerpt]\ntext",
        "123\0abc",
        "�",
        "x" * 14001,
    ],
)
def test_no_information_from_incomplete_output(data):
    state = {}
    assert measure(state, output=data) is None and not state


def test_no_partial_update_on_bad_numbered_receipt():
    state = {}
    assert measure(state, "grep -n gamma demo.py", "1:line\nnot numbered") is None
    assert not state
    assert measure(state, background=True) is None and not state


def test_real_shell_reading_synthetic_sources(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "demo.py").write_text("".join(f"sample_{n} = {n}\n" for n in range(1, 121)))
    project = standalone.Project([], [])
    mem = {}

    def check(command, expected):
        head = project.state["head"]
        args = {"command": command}
        result = project.execute("project_run", args)
        assert source_window(project.state, mem, head, args, result) == expected

    check("cat demo.py", (120, 120))
    check("sed -n '10,91p' ./demo.py", (82, 0))
    check("grep -nE 'sample_1(1|2) =' demo.py", (2, 0))
    check("grep 'sample_26 =' demo.py", (1, 0))
    check("head -n 21 demo.py", (21, 0))


def test_window_coverage_and_memory():
    lines = [f"sample_{i} = {i}" for i in range(1, 121)]
    state = {}

    def check(a, b):
        return measure(state, f"sed -n '{a},{b}p' demo.py", "\n".join(lines[a - 1 : b]))

    assert check(1, 120) == (120, 120)
    assert [check(n, n + 10) for n in range(2, 97)] == [(11, 0)] * 95
    for i in range(100):
        assert measure(state, f"cat file{i}.py", "\n".join(lines)) == (120, 120)
    assert len(state["source_window_rows"]) <= 16384


@pytest.mark.parametrize("command", ["rg --files lib", "grep --help a.py", "rg --version a.py", "rg xyz .",
                                     "rg --stats pkg/", "cat /", "grep '' demo.py", "rg t foo/.", "cat ."])
def test_help_and_directory_listings_not_literal_source(command):
    assert measure({}, command) is None


def test_repeated_unnumbered_search_and_explicit_option_separator():
    assert measure({}, "rg -- -x demo.py", "match\n" * 25) == (25, 1)
    assert measure({}, "grep -- -x demo.py", "match\n" * 25) == (25, 1)
    assert measure({}, "cat demo.py", "match\n" * 25) == (25, 25)


@pytest.mark.parametrize("native_first", [True, False])
def test_native_and_shell_reuse_coverage_in_either_order(native_first):
    from birds.canvas.work_evidence import repeated_read

    memo = {}
    def native():
        return repeated_read(memo, {"path": "./demo.py", "start": 21},
                             "Total lines: 23\n21: alpha = 31\n22: beta = 22\n23: gamma = 3")
    if native_first:
        assert not native()
        assert measure(memo) == (3, 0)
    else:
        assert measure(memo) == (3, 3)
        assert native()
    assert measure(memo, output=BODY.replace("beta = 22", "beta = 23")) == (3, 1)
    assert "demo.py" not in repr(memo) and "beta" not in repr(memo)

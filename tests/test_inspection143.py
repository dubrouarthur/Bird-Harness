"""Fresh numbered source inspections versus equivalent rereads in the real CLI."""

import shutil
import string
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def rows(letter):
    return [
        f"def calculate_{letter}(quantity, price):",
        f"    subtotal_{letter} = quantity * price",
        f"    return subtotal_{letter}",
    ]


def view(reader, i, *, aliases=0):
    first, letter = 1 + 3 * i, string.ascii_lowercase[i]
    path = "./" * aliases + "pricing.py"
    if reader == "awk":
        return f"awk 'NR >= {first} && NR <= {first + 2}' {path}", rows(letter)
    if reader == "sed":
        return f"sed -n '{first},{first + 2}p' {path}", rows(letter)
    command = f"{reader} -n -A2 'calculate_{letter}' {path}"
    return command, [
        f"{first + n}{'-' if n else ':'}{row}" for n, row in enumerate(rows(letter))
    ]


def session(monkeypatch, tmp_path, reader, *, repeat=False, external=True):
    """Only the model is scripted. Run the actual shell, permissions and work loop."""
    if not shutil.which(reader):
        pytest.skip(f"{reader} is not available")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("RIPGREP_CONFIG_PATH", raising=False)
    letters = string.ascii_lowercase[:12]
    Path("pricing.py").write_text(
        "".join(row + "\n" for c in letters for row in rows(c))
    )
    plan = [
        view(reader, 0 if repeat else i, aliases=i if repeat else 0)
        for i in range(len(letters))
    ]
    runs, requests = [], []
    original = cli.Project.rpc

    def rpc(self, name, args):
        outcome = original(self, name, args)
        if name == "project_run":
            runs.append(
                (args["command"], outcome["exit"], outcome["output"].splitlines())
            )
        return outcome

    def send(payload, timeout):
        i = len(requests)
        requests.append(i)
        if i >= len(plan):
            assert i < 18
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        fn = {"name": "project_run", "arguments": {"command": plan[i][0]}}
        call = {"id": f"id{i}", "type": "function", "function": fn}
        return {
            "choices": [
                {"message": {"tool_calls": [call]}, "finish_reason": "tool_calls"}
            ]
        }

    monkeypatch.setattr(cli.Project, "rpc", rpc)
    report = cli.session(
        "Inspect the pricing implementation.",
        model="fixture",
        effort="high",
        prefix=[],
        transport=send,
        external_limits=external,
        max_steps=40,
    )
    assert len(requests) >= len(plan)
    assert runs == [(cmd, 0, output) for cmd, output in plan[: len(runs)]]
    return len(runs), report["work_counters"]["runs_refused"]


@pytest.mark.parametrize("reader", ["sed", "grep", "rg", "awk"])
def test_disjoint_source_views_reach_the_last_function(monkeypatch, tmp_path, reader):
    assert session(monkeypatch, tmp_path, reader) == (12, 0)


@pytest.mark.parametrize("reader", ["sed", "grep", "rg", "awk"])
def test_identical_source_under_aliases_still_hits_idle(monkeypatch, tmp_path, reader):
    assert session(monkeypatch, tmp_path, reader, repeat=True) == (9, 3)


@pytest.mark.parametrize("reader", ["grep", "rg", "awk"])
def test_user_limits_are_unchanged(monkeypatch, tmp_path, reader):
    assert session(monkeypatch, tmp_path, reader, external=False) == (8, 4)


def observe(memory, command, lines, /, **flags):
    run = {
        "head": "current",
        "complete": True,
        "ok": True,
        "exit": 0,
        "command": command,
        **flags,
    }
    project = {"head": "current", "last_run": run}
    return rules.terminal_source(
        project,
        memory,
        "current",
        {"command": command},
        "exit 0\n" + "\n".join(lines) + "\n",
    )


@pytest.mark.parametrize("reader", ["grep", "rg", "awk"])
def test_same_numbered_lines_from_different_tools_are_not_fresh(reader):
    mem = {}
    assert observe(mem, *view(reader, 4))
    assert not observe(mem, *view("sed", 4, aliases=1))
    assert observe(mem, *view("sed", 5))
    assert not observe(mem, *view(reader, 5))
    assert "subtotal_" not in repr(mem) and "pricing.py" not in repr(mem)


@pytest.mark.parametrize("reader", ["grep", "rg", "awk"])
@pytest.mark.parametrize(
    "flags",
    [
        {"complete": False},
        {"ok": False},
        {"exit": 1},
        {"exit": False},
        {"timed_out": True},
        {"background": True},
        {"unverified": True},
        {"capture_incomplete": True},
        {"head": "stale"},
        {"changed_during_run": True},
        {"directory": "other"},
        {"command": "cat other.py"},
    ],
)
def test_unreliable_receipts_are_not_progress(reader, flags):
    cmd, output = view(reader, 4)
    assert not observe({}, cmd, output, **flags)


@pytest.mark.parametrize("reader", ["grep", "rg"])
@pytest.mark.parametrize(
    "prefixes",
    [
        ("", "", ""),
        ("13:", "14-", "14-"),
        ("13:", "15-", "14-"),
        ("0:", "1-", "2-"),
        ("13:", "14-", "not-a-number-"),
    ],
)
def test_search_requires_readable_strictly_increasing_numbers(reader, prefixes):
    cmd, _ = view(reader, 4)
    assert not observe({}, cmd, [pre + row for pre, row in zip(prefixes, rows("e"))])


@pytest.mark.parametrize("reader", ["grep", "rg", "awk"])
@pytest.mark.parametrize(
    "marker", ["[stderr]", "[truncated output", "bytes omitted", "characters cut"]
)
def test_incomplete_output_is_not_progress(reader, marker):
    cmd, output = view(reader, 4)
    output[-1] += " " + marker
    assert not observe({}, cmd, output)


@pytest.mark.parametrize(
    "command",
    [
        "awk 'NR >= 13 && NR <= 15 {print toupper($0)}' pricing.py",
        "awk 'NR >= 13 && NR <= 14' pricing.py",
        "awk 'NR >= 13 && NR <= 15' pricing.py | head -3",
        "grep -n -A2 calculate_e pricing.py | head -3",
        "rg -n -A2 calculate_e pricing.py | tail -3",
    ],
)
def test_transformed_or_ambiguous_commands_do_not_reset_the_counter(command):
    output = rows("e") if command.startswith("awk") else view("grep", 4)[1]
    assert not observe({}, command, output)

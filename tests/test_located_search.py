"""Cross-check literal grep context and AWK source receipts with numbered pages."""

import json
import shutil
import subprocess

import pytest

from birds.canvas import work_evidence as rules


def measure(mem, command, body, cwd="", **override):
    args = {"directory": cwd, "command": command}
    last = {**args, "ok": True, "head": "before", "complete": True, "exit": 0}
    last.update(override)
    return rules.source_window(
        {"head": "before", "last_run": last}, mem, "before", args, "exit 0\n" + body
    )


@pytest.mark.parametrize(
    "cmd,body",
    [
        ("awk 'NR>=5 && NR<=6' f.py", "aaa\nbbb"),
        ("awk 'NR >= 5 && NR <= 6 {print}' ./f.py", "aaa\nbbb\n"),
        ("awk 'NR >= 5 && NR <= 6 {print $0}' f.py", "aaa\nbbb\n"),
        ("awk 'NR >= 5 && NR <= 6 {print NR, $0}' f.py", "5 aaa\n6 bbb"),
        ("awk 'NR>=5 && NR<=6 {print NR \":\" $0}' f.py", "5:aaa\n6:bbb"),
        ("awk 'NR>=5 && NR<=6 {print NR \": \" $0}' f.py", "5: aaa\n6: bbb"),
        (
            "grep -nH -F 'bb' f.py | head -n 6",
            "f.py:5:aaa\nf.py:6:bbb",
        ),
        ("rg -nH abc f.py", "f.py:5:aaa\nf.py:6:bbb"),
        ("grep -nH -A1 aaa f.py", "f.py:5:aaa\nf.py-6-bbb"),
        ("grep -n -B 1 bbb f.py", "5-aaa\n6:bbb"),
        ("grep -n -C 1 -- bbb f.py | tail -2", "5-aaa\n6:bbb"),
        ("git grep -nH -C1 bbb f.py", "f.py-5-aaa\nf.py:6:bbb"),
    ],
)
def test_shared_locations(cmd, body):
    state = {}
    assert measure(state, "cd ./lib && " + cmd, body) == (2, 2)
    assert measure(state, "sed -n '5,6p' lib/f.py", "aaa\nbbb\n") == (2, 0)
    assert measure(state, "sed -n '5,6p' lib/f.py", "aaa\nb2b\n") == (2, 1)
    assert measure(state, cmd, body, cwd="new") == (2, 2)
    assert "aaa" not in repr(state) and "f.py" not in repr(state)


@pytest.mark.parametrize(
    "cmd,body",
    [
        ("grep -nH term f.py", "other.py:1:first"),
        ("grep -nH term f.py", "f.py:1:first\nbroken"),
        ("grep -nH term f.py", "f.py:1:first\nf.py:1:second"),
        ("grep -nH term f.py", "f.py:1-first"),
        ("grep -nH term f.py", "f.py:2:first\nf.py:1:second"),
        ("grep -nH term f.py | sed 's/first/second/'", "f.py:1:first"),
        ("grep -nH term f.py | head -n 8; true", "f.py:1:first"),
        ("grep -nH term f.py | tail -n 8 | wc", "f.py:1:first"),
        ("grep -nH term ../f.py", "../f.py:1:first"),
        ("grep -nH term f.py >log", "f.py:1:first"),
        ("grep -nH term f.py g.py", "f.py:1:first"),
        ("grep -nH term f.py\n", "f.py:1:first"),
        ("grep -nH x f.py", "f.py:1:line\x1b"),
        ("grep -nH '$CODE' f.py", "f.py:1:first"),
        ("grep -nH term *.py", "f.py:1:first"),
        ("grep -nA1 term f.py", "1:first\nbroken"),
        ("grep -nA1 term f.py", "1:first\n--\n0:invalid"),
        ("awk 'NR>=5 && NR<=6 {print NR, $0}' f.py", "5 aaa\n7 bbb"),
        ("awk 'NR>=5 && NR<=6' f.py", "aaa\nbbb\nccc"),
        ("awk 'NR>=5 && NR<=6 {print $1}' f.py", "aaa\nbbb"),
        ("awk 'NR>=5 && NR<=6' f.py g.py", "aaa\nbbb"),
        ("awk 'NR>=5 && NR<=6' ../f.py", "aaa\nbbb"),
        ("awk 'NR>=5 && NR<=6' f.py", "[diagnostic excerpt]\naaa"),
        ("cd a && cd b && awk 'NR>=5 && NR<=6' f.py", "aaa\nbbb"),
        ("cd ../y && awk 'NR>=5 && NR<=6' f.py", "aaa\nbbb"),
        ("awk 'NR>=5 && NR<=6' f.py | tee log", "aaa\nbbb"),
    ],
)
def test_ambiguous(cmd, body):
    state = {}
    assert measure(state, cmd, body) is None
    assert not state


@pytest.mark.parametrize(
    "flag",
    [
        {"ok": False},
        {"exit": 1},
        {"changed_during_run": True},
        {"timed_out": True},
        {"unverified": True},
        {"suite_issue": "failed"},
        {"complete": False},
        {"directory": "other"},
    ],
)
def test_only_completed_observations(flag):
    mem = {}
    assert measure(mem, "grep -nH hit f.py", "f.py:6:hit", **flag) is None
    assert not mem


@pytest.mark.skipif(
    not shutil.which("awk") or not shutil.which("grep"), reason="requires POSIX tools"
)
def test_real_commands(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "demo.py").write_text(
        "".join(f"row{i:03} = {i}\n" for i in range(1, 151))
    )
    mem = {}
    for i, cmd in enumerate(
        [
            "awk 'NR>=42 && NR<=51 {print NR \": \" $0}' demo.py",
            "grep -n -A9 'row042' demo.py",
            "grep -nH row demo.py | head -n 51 | tail -n 10",
            "awk 'NR>=42 && NR<=51' demo.py",
        ]
    ):
        full = "cd pkg && " + cmd
        actual = subprocess.check_output(
            full, shell=True, text=True, cwd=tmp_path, timeout=3
        )
        assert measure(mem, full, actual) == (10, 10 if i == 0 else 0)
    assert "row" not in json.dumps(list(mem["source_window_rows"]))


def test_feedback_does_not_copy_untrusted_results_or_confer_success():
    project = {"head": "r1", "made": []}
    mem = {
        "inspection_due": True,
        "overlap_streak": 2,
        "inspection_head": "r1",
        "output": "unknown",
    }
    msg = rules.inspection_step(project, mem)
    assert "No new source lines" in msg and "unknown" not in msg
    assert not rules.inspection_step(project, mem)
    assert not rules.current_test(project, "r1")

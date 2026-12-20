"""Tail aliases only describe coverage after the command actually returned."""
import pytest

from birds.canvas import work_evidence as rules
from test_pipeline import measure


@pytest.mark.parametrize("cmd", [
    "tail -n+3 lib.py", "tail -n +3 './lib.py'", 'tail -n +3 -- "lib.py"',
])
def test_tail_visible_lines_share_existing_identity(cmd):
    mem = {}
    assert rules.literal_source(cmd, "") is None
    assert measure(mem, "sed -n '2,5p' base/lib.py", "b\nc\nd\ne\n") == (4, 4)
    assert measure(mem, cmd, "c\nd\ne\n", directory="base") == (3, 0)
    assert measure(mem, cmd, "c\nnew\ne\n", directory="base") == (3, 1)
    assert measure(mem, cmd, "c\nd\ne\n", directory="other") == (3, 3)
    assert "lib.py" not in repr(mem)


@pytest.mark.parametrize("cmd", [
    "tail -n +0 a", "tail -n -3 a", "tail -n 3 a", "tail a", "tail -f -n +3 a",
    "tail -n +003 a", "tail -n +3 a b", "tail -n +3 $P", "tail -n +3 ../a",
    "tail -n +3 a 2>&1", "tail -n +3 a | head", "tail -n +3 a; true", "tail -n +3 -",
    "tail -n +3 a\n", "tail -n +3 'a", "tail -n +3 a*",
])
def test_ambiguous_suffix_is_not_indexed(cmd):
    mem = {}
    assert measure(mem, cmd, "private text\n") is None
    assert mem == {}


@pytest.mark.parametrize("receipt", [
    {"exit": 1}, {"timed_out": True}, {"unverified": True}, {"background": True},
    {"changed_during_run": True}, {"head": "stale"}, {"complete": False},
])
def test_failed_tail_does_not_count_as_evidence(receipt):
    assert measure({}, "tail -n +2 file", "data\n", receipt=receipt) is None


@pytest.mark.parametrize("body", ["tail: failure", "a\x00b", "bytes omitted", "text\nsh: error", ""])
def test_tail_interleaved_errors_or_omissions(body):
    assert measure({}, "tail -n +2 file", body) is None

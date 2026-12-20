"""Only previously observed lines can suppress an inactivity reset."""

import json

import pytest

from birds.canvas import work_evidence as rules

BODY = "exit 0\nline_alpha = public_example(10)\nline_beta = public_example(11)\n"
VIEW = "cd /source && sed -n '1,4p' x.py | grep 'line' ; awk 'NR >= 2 && NR <= 5' x.py | head -3"


def observe(mem, cmd=VIEW, body=BODY, head="r1", **changes):
    args = {"command": cmd}
    record = {
        "head": head,
        "complete": True,
        "ok": True,
        "exit": 0,
        "command": cmd.strip(),
    }
    record.update(changes)
    return rules.filtered_overlap(
        {"head": head, "last_run": record}, mem, head, args, body
    )


def test_same_content_other_order():
    mem = {}
    for i in range(3):
        assert not observe(mem, VIEW.replace("1,4", f"1,{4 + i}"))
    assert observe(
        mem,
        VIEW.replace("1,4", "1,99"),
        "exit 0\n" + "\n".join(BODY.splitlines()[1:][::-1]),
    )
    assert mem["inspection_due"]
    assert mem["filter_due"] == (3, 4)
    assert not observe(mem, body=BODY.replace("10", "99"))
    assert not observe(mem, body=BODY.replace("line_beta", " line_beta"))
    assert not observe(mem, cmd=VIEW.replace("x.py", "y.py"))
    assert not observe(mem, cmd=VIEW.replace("x.py", "y.py", 1))
    assert not observe(mem, head="r2")
    for private in ("line_beta", "public_example", "source", "x.py", "awk"):
        assert private not in json.dumps(mem)


@pytest.mark.parametrize(
    "flag",
    [
        {"exit": False},
        {"exit": 1},
        {"complete": False},
        {"error": "error"},
        {"changed_during_run": True},
        {"directory": "other"},
        {"timed_out": True},
        {"unverified": True},
        {"background": True},
        {"command": "git status"},
        {"ok": False},
    ],
)
def test_unreliable_receipts_do_not_update(flag):
    mem = {}
    assert not observe(mem, **flag)
    assert not mem


@pytest.mark.parametrize(
    "suffix",
    [
        "; git add x.py",
        "; pytest",
        " > y",
        " && echo done",
        "; git commit -m done",
        "; make test",
        ";",
        " | sort; ls",
        " | python",
        " | foo",
        " || true",
        " | awk 'BEGIN{print 1}' && git status",
        "; cat ../x.py",
        "; sed -i x.py",
    ],
)
def test_mixed_shell_receipts(suffix):
    cmd = VIEW + suffix
    mem = {}
    for _ in range(6):
        result = observe(mem, cmd)
    if suffix == ";":
        assert result
    else:
        assert not mem


@pytest.mark.parametrize(
    "body",
    [
        "exit 0\n",
        "exit 1\n" + BODY,
        BODY + "[truncated output",
        BODY + "x" * 14000,
        "exit 0\n1234\n1235\n",
        "exit 0\none long single row\n",
    ],
)
def test_ambiguous_data(body):
    mem = {}
    assert not observe(mem, body=body)
    assert not mem


def test_new_material_in_sliding_window():
    mem = {}
    for n in range(130):
        assert not observe(mem, body=BODY + f"another_number = {n}\n")
    assert not mem.get("filter_repeated")
    assert not mem.get("inspection_due")

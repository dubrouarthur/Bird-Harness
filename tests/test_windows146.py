"""A literal search and grouped edits stay within one explicitly requested file."""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from birds import standalone as cli
from birds.canvas import work_evidence as rules
from birds.harness.guard import ToolError


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return cli.Project([], [])


def decode(*pairs, **flags):
    calls = [
        {
            "id": f"i{i}",
            "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)},
        }
        for i, (name, args) in enumerate(pairs)
    ]
    reply = {
        "choices": [{"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}]
    }
    return cli.decode_response(
        reply, native=True, commit_tool=True, diagnostics=True, repo_tools=True, **flags
    )[2]


def edit(n, old="constant", new="new", path="m.py"):
    patch = {"old": old, "new": new}
    if n:
        patch["line"] = n
    return "project_edit", {"path": path, "edits": [patch]}


def view(**args):
    return "project_read", {"path": "m.py", **args}


def numbers(text):
    return list(map(int, re.findall(r"^([0-9]+): ", text, re.MULTILINE)))


@pytest.mark.parametrize("linebreak", ["\n", "\r\n"])
def test_scattered_lines_are_numbered_and_overlap_is_measured(repo, linebreak):
    path = Path("m.py")
    path.write_bytes(
        linebreak.join(
            "symbol()" if i in (4, 8, 90) else f"body {i}" for i in range(1, 111)
        ).encode()
    )
    name, args = view(find="symbol()", start=2, to_line=93)
    result = repo.execute(name, args)
    assert numbers(result) == [*range(2, 14), *range(85, 94)]
    assert "body 14" not in result and "body 94" not in result
    assert "End of literal" in result
    mem = {}
    assert rules.native_window(mem, args, result) == (21, 21)
    assert rules.native_window(mem, args, result) == (21, 0)
    assert "symbol" not in str(mem) and "m.py" not in str(mem)
    assert rules.native_window(mem, args, result.replace("85: ", "13: ")) is None
    assert rules.native_window(mem, args, result.replace("93: ", "94: ")) is None
    assert rules.native_window(mem, args, result.replace("2: ", "1: ", 1)) is None
    assert not repo.state.get("made") and not repo.state.get("check_evidence")


def test_pagination_never_drops_matches_or_expands_scope(repo):
    Path("m.py").write_text("anchor\n" * 501)
    seen = set()
    start = 5
    for _ in range(6):
        result = repo.execute(*view(find="anchor", start=start, to_line=498))
        assert len(result) < 12000
        seen.update(numbers(result))
        more = re.search("repeat find with start=([0-9]+)", result)
        if not more:
            break
        assert int(more[1]) > start
        start = int(more[1])
    assert sorted(seen) == list(range(5, 499))


def test_long_lines_and_unicode_separators_never_create_fake_coordinates(repo):
    Path("m.py").write_text("A" * 2000 + "needle\nneedle\u2028123456: fake\n")
    result = repo.execute(*view(find="needle"))
    assert numbers(result) == [1, 2]
    assert "[line clipped" in result and "[separator escaped]" in result
    assert rules.native_window({}, {"path": "m.py", "find": "needle"}, result) is None


def test_isolated_literal_search_does_not_run_text_or_expand_paths(repo, tmp_path):
    path = tmp_path / "m.py"
    path.write_text("$(touch surprising)\n.*/\n" + "x\n" * 10)
    assert "1: $(touch" in repo.execute(*view(find="$(touch surprising)"))
    assert not (tmp_path / "surprising").exists()
    assert "No literal match" in repo.execute(*view(find=".*", start=3))
    assert "No literal match" in repo.execute(*view(find="TOUCH"))
    with pytest.raises(ToolError):
        repo.execute("project_read", {"path": "../outside", "find": "needle"})


@pytest.mark.parametrize(
    "find", [True, None, 0, "", " \t ", "x\nhello", "x" * 129, "\x00", "\u2028"]
)
def test_reject_invalid_groups_without_salvaging_a_prefix(find):
    result = decode(view(), view(find=find))
    assert "validated_calls" not in result
    assert result["incomplete_tool_batch"]


def test_search_uses_repo_capability_and_preserves_call_order(repo):
    group = decode(view(find="one"), view(find="two"), view(start=10))
    assert [c["arguments"].get("find") for c in group["validated_calls"].calls] == [
        "one",
        "two",
        None,
    ]
    assert "validated_calls" not in decode(view(find="x"), read_only=True)
    for plan in [False, True]:
        spec = next(x for x in repo.tools(plan=plan) if x.name == "project_read")
        assert ("find" in spec.parameters["properties"]) is plan


@pytest.mark.parametrize("seq", [(1, 3), (3, 1), (3, 2, 1)])
def test_disjoint_same_file_replacements_are_saved_together(repo, seq):
    path = Path("m.py")
    path.write_bytes(b"constant\r\n" * 3)
    repo.execute(*view(find="constant"))
    calls = decode(*(edit(n, new=str(n)) for n in seq))["validated_calls"].calls
    assert len(calls) == 1
    result = repo.execute(calls[0]["name"], calls[0]["arguments"])
    assert "Saved" in result and len(repo.state["made"]) == 1
    assert (
        path.read_bytes()
        == "".join(
            (str(i) if i in seq else "constant") + "\r\n" for i in range(1, 4)
        ).encode()
    )


@pytest.mark.parametrize(
    "extra",
    [
        edit(1),
        edit(None),
        edit(4, path="b"),
        edit(3, new="a\nb"),
        edit(3, old="a\rb"),
        view(),
    ],
)
def test_conflicting_groups_are_not_merged(extra):
    result = decode(edit(1), extra)
    assert "validated_calls" not in result


def test_one_missing_coordinate_leaves_entire_original_untouched(repo):
    path = Path("m.py")
    path.write_text("before\nother\nunique\n")
    call = decode(edit(1, "before"), edit(2, "unique"))["validated_calls"].calls[0]
    with pytest.raises(ToolError):
        repo.execute(call["name"], call["arguments"])
    assert path.read_text() == "before\nother\nunique\n"


def test_partial_results_never_reset_an_existing_stale_binding(repo):
    path = Path("m.py")
    path.write_text("constant\nconstant\n")
    repo.execute(*view())
    path.write_text("constant\nconstant\nextra\n")
    repo.execute(*view(find="extra"))
    call = decode(edit(1), edit(2))["validated_calls"].calls[0]
    with pytest.raises(ToolError, match="changed since"):
        repo.execute(call["name"], call["arguments"])
    assert path.read_text() == "constant\nconstant\nextra\n"


def test_sparse_continuation_keeps_context_before_first_deferred_hit(repo):
    anchors = {30 + i * 70 for i in range(14)}
    Path("m.py").write_text(
        "".join("needle\n" if n in anchors else "body\n" for n in range(1, 1001))
    )
    first = repo.execute(*view(find="needle"))
    cursor = int(re.search(r"repeat find with start=([0-9]+)", first)[1])
    second = repo.execute(*view(find="needle", start=cursor))
    assert numbers(first) + numbers(second) == sorted(
        n for hit in anchors for n in range(hit - 5, hit + 6)
    )


@pytest.mark.parametrize(
    "kind", ["miss", "other", "batch", "bounded", "reverse", "reverse_batch", "edit"]
)
def test_find_does_not_evict_unrelated_context(tmp_path, monkeypatch, kind):
    monkeypatch.chdir(tmp_path)
    for k in list(os.environ):
        if k.startswith("GIT_"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("HOME", str(tmp_path))

    def git(*args):
        subprocess.run(["git", *args], check=True, capture_output=True, timeout=8)

    git("init", "-b", "main", "-q")
    reverse = kind in ("reverse", "reverse_batch", "edit")
    Path("x.py").write_text(
        "first_location = 0\n"
        + "# filler\n" * (490 if reverse else 40)
        + "second_location = 1\n"
    )
    git("add", "--", "x.py")
    git(
        "-c",
        "user.email=demo@example.invalid",
        "-c",
        "user.name=Demo",
        "commit",
        "-qm",
        "init",
    )

    first = (
        {"find": "first_location"}
        if kind in ("other", "batch")
        else {"start": 1, "to_line": 8}
        if kind == "bounded"
        else {}
    )
    second = {"find": "missing" if kind == "miss" else "second_location"}
    if kind == "bounded":
        second.update(start=1, to_line=42)
    batches = [[first, second]] if kind == "batch" else [[first], [second]]
    if reverse:
        first = {"find": "second_location"}
        second = {}
        batches = [[first, second]] if kind == "reverse_batch" else [[first], [second]]
        if kind == "edit":
            batches.append(
                [
                    {
                        "edits": [
                            {"old": "second_location = 1", "new": "second_location = 2"}
                        ]
                    }
                ]
            )
    tools = []

    def send(payload, timeout):
        tools.append(
            [m.get("content", "") for m in payload["messages"] if m["role"] == "tool"]
        )
        if not batches:
            return {
                "choices": [{"message": {"content": "Done."}, "finish_reason": "stop"}]
            }
        calls = [
            {
                "id": f"i{len(tools)}_{i}",
                "type": "function",
                "function": {
                    "name": "project_edit" if "edits" in spec else "project_read",
                    "arguments": json.dumps({"path": "x.py", **spec}),
                },
            }
            for i, spec in enumerate(batches.pop(0))
        ]
        return {
            "choices": [
                {"message": {"tool_calls": calls}, "finish_reason": "tool_calls"}
            ]
        }

    cli.session(
        "Fix x on a new branch from main and commit the changes.",
        transport=send,
        model="fixture",
        effort="high",
        prefix=["env"],
        external_limits=True,
        context_window=1048576,
        max_output_tokens=393216,
    )
    latest = next(t for t in tools if len(t) == (3 if kind == "edit" else 2))
    if not reverse:
        assert (
            "No literal match" if kind == "miss" else "42: second_location"
        ) in latest[1]
        assert "1: first_location" in latest[0]
    elif kind != "edit":
        assert "1: first_location" in latest[1]
        assert "492: second_location" not in latest[1]
        assert "492: second_location" in latest[0]
    else:
        assert "Saved" in latest[2]
        assert all("superseded" in r for r in latest[:2])

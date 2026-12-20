"""Model projection of cleared shell inspections is inert and fail-closed."""

import copy

import pytest

from birds.canvas import work

AWK = "cd /work/project && awk 'NR>=41 && NR<=49 {print}' src/file.py"
GREP = "cd /work/project && grep -nH -F 'def' src/file.py | head -n 64 | tail -n 8"
COMBO = "cd /work/project && sed -n '41,51p' src/file.py | grep 'item_'"


def chain(count=16):
    rows = [{"role": "user", "content": "Fix it and commit."}]
    for i in range(count):
        fn = {
            "name": "project_run",
            "arguments": {"command": (AWK, GREP, COMBO)[i % 3]},
        }
        rows.extend(
            [
                {"role": "assistant", "tool_calls": [{"id": str(i), "function": fn}]},
                {
                    "role": "tool",
                    "tool_call_id": str(i),
                    "content": "exit 0\n" + work.CLEARED,
                },
            ]
        )
    return rows


@pytest.mark.parametrize(
    "cmd",
    [
        AWK,
        GREP,
        COMBO,
        "awk 'NR >= 2 && NR <= 8 { print NR, $0 }' 'src/tasks.py'",
        "cd 'project' && rg -n -C12 'def item' src/file.py | tail -10",
    ],
)
def test_inspections_fold_in_view_only(cmd):
    rows = chain(200)
    rows[11]["tool_calls"][0]["function"]["arguments"]["command"] = cmd
    prior = copy.deepcopy(rows)
    view = work._fold_inspections(rows)
    assert rows == prior
    assert view[0] == rows[0] and view[-4:] == rows[-4:] and len(view) == 6
    assert "198 earlier" in view[1]["content"] and "src/" not in view[1]["content"]
    assert work._fold_inspections(view) == view


@pytest.mark.parametrize(
    "cmd",
    [
        "awk 'NR>=2 && NR<=3 {print > \"out\"}' src/file.py",
        "awk 'NR>=2 && NR<=3 {system(\"ls\")}' src/file.py",
        "awk 'NR>=2 && NR<=3 {print}' ../src/file.py",
        "cd $(pwd) && " + AWK,
        "cd .. && " + AWK.split(" && ", 1)[1],
        "rg '--pre' file.py",
        "rg '--pre' file.py | tail -n 10",
        "grep -nH 'def' src/a.py | sed -i 's/a/b/g' file",
        AWK + " && pytest",
        AWK + " | tee out",
        GREP + " | tail -n 3",
        AWK + "\ntrue",
        AWK + " > out",
        AWK + " || true",
        AWK + " | head -n $N",
        AWK + " | grep '--pre'",
        COMBO + "; git push",
        COMBO + " | tee file",
        AWK + " " * 1100,
        "pytest -q",
        "git log | head -10",
    ],
)
def test_unknown_commands_remain_visible(cmd):
    rows = chain()
    rows[13]["tool_calls"][0]["function"]["arguments"]["command"] = cmd
    view = work._fold_inspections(rows)
    assert rows[13] in view and rows[14] in view


@pytest.mark.parametrize(
    "variant",
    [
        "mixed",
        "partial",
        "error",
        "flags",
        "background",
        "unexpected",
        "reasoning",
        "status",
        "image",
        "different",
        "question",
    ],
)
def test_do_not_collapse_ambiguous_pairs(variant):
    rows = chain()
    req, res = rows[13:15]
    call = req["tool_calls"][0]
    if variant == "mixed":
        req["tool_calls"].append(copy.deepcopy(call))
    elif variant == "partial":
        res["content"] = "exit 0\nstill visible"
    elif variant in ("error", "flags"):
        res[variant] = True
    elif variant in ("background", "unexpected"):
        call["function"]["arguments"][variant] = True
    elif variant == "reasoning":
        req["reasoning_content"] = "progress"
    elif variant == "status":
        res["content"] = "exit 1\n" + work.CLEARED
    elif variant == "image":
        res["images"] = ["x.png"]
    elif variant == "different":
        res["tool_call_id"] = "wrong"
    elif variant == "question":
        rows.insert(14, {"role": "user", "content": "Now pause."})
    out = work._fold_inspections(rows)
    assert req in out and res in out


def repeated_guidance():
    rows = chain(19)
    first = {"role": "user", "content": "Agent reminder"}
    second = first.copy()
    rows.insert(9, first)
    rows.insert(18, second)
    return (
        rows,
        first,
        second,
        {id(row): (row, row["content"]) for row in (first, second)},
    )


def test_only_project_older_identical_reminder_between_cleared_reads():
    rows, first, second, marks = repeated_guidance()
    prior = copy.deepcopy(rows)
    view = work._fold_inspections(rows, marks)
    assert rows == prior
    assert "8 earlier" in view[1]["content"] and view[2] is second
    assert all(r is not first for r in view)
    assert work._fold_inspections(view, marks) == view


@pytest.mark.parametrize(
    "reason",
    [
        "unmarked",
        "cloned",
        "changed",
        "image",
        "other",
        "user",
        "failure",
        "check",
        "visible",
    ],
)
def test_never_remove_external_guidance_or_cross_an_event(reason):
    rows, first, second, marks = repeated_guidance()
    if reason == "unmarked":
        marks.pop(id(first))
    elif reason == "cloned":
        first = rows[9] = first.copy()
    elif reason == "changed":
        first["content"] = "new instruction"
    elif reason == "image":
        first["images"] = ["x.png"]
    elif reason == "other":
        second["content"] = "a different agent reminder"
        marks[id(second)] = (second, second["content"])
    elif reason == "user":
        rows.insert(14, first.copy())
    elif reason == "failure":
        rows[13]["content"] = "exit 1\n" + work.CLEARED
    elif reason == "check":
        rows[12]["tool_calls"][0]["function"]["arguments"]["command"] = "pytest"
    elif reason == "visible":
        rows[13]["content"] = "exit 0\nvisible"
    view = work._fold_inspections(rows, marks)
    assert any(r is first for r in view) and any(r is second for r in view)


def test_only_last_occurrence_of_each_trusted_guidance_is_projected():
    rows, first, second, marks = repeated_guidance()
    third = {"role": "user", "content": "Other agent reminder"}
    rows.insert(14, third)
    marks[id(third)] = (third, third["content"])
    view = work._fold_inspections(rows, marks)
    assert all(r is not first for r in view)
    assert any(r is third for r in view) and any(r is second for r in view)

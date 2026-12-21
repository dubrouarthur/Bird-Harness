"""A clipped grep location must not hide a file from saved-output navigation."""

import json
import re

import pytest

from birds import standalone as cli
from birds.harness import guard

CMD = "grep -n needle a.py tests/check.py z.py"
LOCATION = "tests/check.py:1:"
TARGET = LOCATION + "needle found here\n"


@pytest.mark.parametrize("start, tail, offset", [(3998, 9000, 0), (13500, 6999, 12000)])
def test_split_location_reachable_without_rerunning(
    tmp_path, monkeypatch, start, tail, offset
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    # Exactly 'start' bytes of grep output before the only matching test.
    prefix = "needle first\nneedle"
    padding = start - len(prefix + "a.py:1:a.py:2:\n")
    (tmp_path / "a.py").write_text(prefix + "a" * padding + "\n")
    (tmp_path / "tests/check.py").write_text("needle found here\n")
    padding = tail - len("z.py:1:needle\nz.py:2:needle\n")
    (tmp_path / "z.py").write_text("needle" + "z" * padding + "\nneedle\n")
    project = cli.Project([], [])
    preview = project.execute("project_run", {"command": CMD})
    assert LOCATION not in preview and "bytes omitted" in preview
    assert f"{offset} (1, likely test)" in preview
    args = json.loads(re.search(r"via project_output (\{[^}]+\})", preview)[1])
    assert args["offset"] == offset
    before = project.state.copy()
    assert TARGET.strip() in project.execute("project_output", args).splitlines()
    assert project.state == before
    wrapped = guard.wrap_untrusted("", "en") + preview
    assert TARGET in cli._search_sample(wrapped, project.pages)


@pytest.mark.parametrize("command", ["rg -n needle", CMD, "git grep -n needle"])
@pytest.mark.parametrize("edge", ["left", "right"])
def test_cut_in_location_not_content(command, edge):
    # The UTF-8 preview counts bytes. Saved offsets count characters.
    for cut in range(len(TARGET)):
        start = (4000 - cut if edge == "left" else 12100) - 100
        tail = 9000 if edge == "left" else 7000 - len(TARGET) + cut
        prefix = ("a.py:1:" + "é" * 100).ljust(start - 1, "x") + "\n"
        end = "\nz.py:2:needle\n"
        suffix = "z.py:1:".ljust(tail - len(end), "z") + end
        clipped = cut < len(LOCATION) if edge == "left" else cut > 0
        pages = cli._grep_pages(command, prefix + TARGET + suffix)
        assert pages == ([(start // 4000 * 4000, 1, True)] if clipped else []), cut


@pytest.mark.parametrize(
    "visible", ["tests/check.py:3:needle\n", "./tests/check.py:3:needle\n"]
)
def test_another_visible_location_still_suppresses_duplicate_hint(visible):
    prefix = (visible + "a.py:1:").ljust(3998, "a") + "\n"
    assert not cli._grep_pages(
        CMD, prefix + TARGET + "z.py:1:" + "z" * 9000 + "\nz.py:2:needle\n"
    )

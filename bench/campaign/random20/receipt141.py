"""Inject lost save acknowledgments locally using H141's worker fixture on either checkout."""

import argparse
from collections import Counter
from contextlib import chdir
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from birds import standalone as cli
from birds.harness.guard import ToolError


def simulate(fixture):
    ops = [
        (
            "project_write",
            fixture.APPEND,
            b"seed\n" + fixture.APPEND["content"].encode(),
        ),
        ("project_write", fixture.WRITE, b"replacement"),
        ("project_edit", fixture.EDIT, b"seedseed\n"),
    ]
    totals = Counter()
    for fault in (
        "empty",
        "shape",
        "missing",
        "truncated",
        "wrong",
        "conflict",
        "timeout",
        "exit",
        "stale",
    ):
        for name, args, expected in ops:
            with (
                TemporaryDirectory() as root,
                chdir(root),
                pytest.MonkeyPatch.context() as mp,
            ):
                path = Path("target")
                path.write_bytes(b"seed\n")
                project = cli.Project([], [])
                writes = fixture.intercept(mp, fault)
                for attempt in range(2):
                    try:
                        project.execute(name, args)
                    except (
                        AttributeError,
                        ValueError,
                        RuntimeError,
                        TypeError,
                        KeyError,
                        ToolError,
                    ):
                        pass
                    if attempt == 0:
                        if len(writes) != 1 or path.read_bytes() != expected:
                            raise RuntimeError(
                                "initial worker operation did not succeed"
                            )
                        totals["uncertain"] += int(
                            bool(project.state.get("save_uncertain"))
                        )
                        totals["claimed"] += int(bool(project.state.get("made")))
                totals["dispatched_again"] += int(len(writes) > 1)
                totals["wrong_bytes"] += int(path.read_bytes() != expected)
                read = project.execute("project_read", fixture.READ)
                totals["presence_reported"] += int("Requested content present" in read)
                totals["all"] += 1
    return dict(totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "fixture", type=Path, help="trusted H141 tests/test_save_receipt141.py"
    )
    args = parser.parse_args()
    spec = spec_from_file_location("receipt_fixture", args.fixture.resolve())
    fixture = module_from_spec(spec)
    spec.loader.exec_module(fixture)
    result = simulate(fixture)
    print(result)
    if args.check and result != {
        "uncertain": 27,
        "claimed": 0,
        "dispatched_again": 0,
        "wrong_bytes": 0,
        "presence_reported": 27,
        "all": 27,
    }:
        raise SystemExit("save replay mismatch")

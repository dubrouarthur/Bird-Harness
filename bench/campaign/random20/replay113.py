"""Run from the root of Bird 112 and 113 with python -B - < replay113.py.

The harness under test must be importable from the checkout. Python 3.11+,
Bash, pytest and the standalone test dependencies are required. No model.
"""

import contextlib
import os
import sys
import tempfile
from pathlib import Path

from birds import standalone as cli
from birds.canvas import work_evidence as rules


def main():
    print(cli.__file__)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PATH"] = (
        str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
    )
    for choice in (False, True):
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d):
            expected = 5 if choice else 6
            Path("test_calc.py").write_text(
                f"def test_calc():\n    assert 5 == {expected}\n"
            )
            project = cli.Project([], [])
            for suffix in (" 2>&1 | tail -1", ""):
                args = {
                    "command": "pytest -q -p no:cacheprovider test_calc.py" + suffix
                }
                output = project.execute("project_run", args)
                state = project.state
                receipt = state["last_run"]
                rules.observe(state, args, receipt, output, long_repository=True)
                print(
                    choice,
                    repr(suffix),
                    receipt["exit"],
                    receipt["ok"],
                    receipt.get("checked_tail"),
                    [row["status"] for row in state["check_evidence"].values()],
                    rules.current_test(state, state["head"]),
                )


if __name__ == "__main__":
    main()

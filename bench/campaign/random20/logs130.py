"""Measure the first suggested page on generated compiler logs. No model or target project."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from birds import standalone as cli


def fixture(size):
    line = "   Compiling library v0.2.3".ljust(99) + "\n"
    half = line * ((size // 2 - 4000) // 100)
    return (
        half + "error[E0308]: mismatched types\n  --> src/convert.rs:47:21\n"
        "   | expected u64, found String\n" + line * 80
        + "error: could not compile sample (lib) due to 1 previous error\n" + half
    )


def measure():
    original = Path.cwd()
    result = []
    with tempfile.TemporaryDirectory() as work:
        try:
            os.chdir(work)
            project = cli.Project(["env", "-i", f"PATH={Path(sys.executable).parent}:{os.defpath}",
                                   f"HOME={work}", "LANG=C.UTF-8"], [])
            for size in (26000, 90000, 600000):
                doc = fixture(size)
                Path("sample.log").write_text(doc)
                reply = project.execute("project_run", {"command": "cat sample.log; exit 1"})
                match = re.search(r"via project_output (\{[^}]+\})", reply)
                args = json.loads(match[1]) if match else None
                page = project.execute("project_output", args) if args else ""
                target = "src/convert.rs:47:21"
                if project.state["last_run"]["exit"] != 1:
                    raise RuntimeError("unexpected worker result")
                result.append((len(doc), target in reply, args and args["offset"], target in page))
        finally:
            os.chdir(original)
    return result


if __name__ == "__main__":
    print("characters / location in preview / initial offset / location on suggested page")
    for row in measure():
        print(*row)

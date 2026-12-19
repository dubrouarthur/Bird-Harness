"""Public synthetic strings only. Compare one installed Bird implementation per process."""

import json
import tempfile
from contextlib import chdir
from pathlib import Path

from birds import standalone
from birds.harness.guard import ToolError

CASES = (
    ("multiline", "note\nX\nY", [{"old":"X", "new":"one\ntwo"}, {"old":"Y","new":"three"}],
     "note\none\ntwo\nthree", ["+ 2: one", "+ 3: two", "+ 4: three"]),
    ("inline", "PRIVATE: value\n", [{"old":"value", "new":"updated"}],
     "PRIVATE: updated\n", ["+ 1: updated"]),
    ("delete", "PRIVATE\nremove\n", [{"old":"remove\n", "new":""}], "PRIVATE\n", ["original line 2"]),
    ("long", "a", [{"old":"a", "new":"q"*1800}], "q"*1800, ["clipped"]),
    ("ambiguous", "PRIVATE\nkey\nkey\n", [{"old":"key", "new":"new"}],
     "PRIVATE\nkey\nkey\n", ["lines 2, 3"]),
    ("bad_batch", "initial\nclose enough PRIVATE source\nuntouched", [{"old": "initial","new":"other"},
     {"old":"close enough UNKNOWN source","new":"replacement"}], "initial\nclose enough PRIVATE source\nuntouched",
     ["edit 2", "2-2"]),
)


def run():
    report = []
    for case, before, batch, expected, labels in CASES:
        with tempfile.TemporaryDirectory() as root, chdir(root):
            path = Path("example.txt")
            path.write_text(before)
            project = standalone.Project([], [])
            try:
                output = project.execute("project_edit", {"path": "example.txt", "edits": batch})
            except ToolError as exc:
                output = str(exc)
            report.append({"case": case, "file_correct": path.read_text() == expected,
                           "location_or_clip": all(label in output for label in labels),
                           "unrelated_text_echoed": "PRIVATE" in output, "output_chars": len(output)})
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()

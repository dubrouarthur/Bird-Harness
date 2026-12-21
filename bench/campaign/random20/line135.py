"""Read a numbered file and edit the first visible duplicate with the real local worker."""
import csv
import os
import sys
import tempfile
from pathlib import Path

from birds import standalone as cli


def trial(path, separator, eol):
    header = "# first" + separator + "second"
    old = "value = 1"
    new = "value = 2"
    source = eol.join([header, old, old, ""])
    path.write_bytes(source.encode())
    client = cli.Project([], [])
    view = client.execute("project_read", {"path": path.name})
    number = int(next(r.split(":")[0] for r in view.splitlines() if r.endswith(old)))
    client.execute("project_edit", {"path": path.name, "edits": [{"old": old, "new": new, "line": number}]})
    actual = path.read_bytes()
    if actual == source.replace(old, new, 1).encode():
        return number, "first"
    if actual == eol.join([header, old, new, ""]).encode():
        return number, "second"
    raise ValueError("unexpected file contents")


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["separator", "line_ending", "displayed_first", "actually_changed"])
    with tempfile.TemporaryDirectory() as temp:
        old_dir = Path.cwd()
        try:
            os.chdir(temp)
            for eol, label in [("\n", "LF"), ("\r\n", "CRLF")]:
                for sep in (" ", "\t", "\v", "\f", "\r", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
                    writer.writerow([f"U+{ord(sep):04X}", label, *trial(Path("sample.py"), sep, eol)])
        finally:
            os.chdir(old_dir)

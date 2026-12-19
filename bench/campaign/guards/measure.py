"""Publish deterministic, named behavior checks, not model scores. Run with a selected birds on PYTHONPATH."""
import csv
import json
import sys
from birds.canvas import exactedit, work_evidence as evidence


def receipts():
    suites = [
        ("pytest -q", "1 passed in 0.05s", "1 skipped in 0.02s", "3 passed, 1 failed in 0.02s"),
        ("python -m unittest", "Ran 1 test in 0.02s\n\nOK", "Ran 1 test in 0.05s\n\nOK (skipped=1)",
         "Ran 2 tests in 0.02s\n\nFAILED (errors=1)"),
        ("node --test", "# tests 1\n# pass 1\n# fail 0", "# tests 2\n# pass 0\n# fail 0\n# skipped 2",
         "ℹ tests 4\nℹ pass 3\nℹ fail 1"),
    ]
    for cmd, success, skip, fail in suites:
        for label, code, output, expected in [
            ("success", 0, success, "settled"), ("skip", 0, skip, "open"),
            ("failure", 1, fail, "open"), ("masked", 0, fail, "open"),
            ("color_skip", 0, "\033[33m" + skip.replace("\n", "\r\n") + "\033[0m", "open"),
            ("empty", 0, "no tests ran", "open"),
        ]:
            project = {}
            args = {"command": cmd}
            for status, body in [(1, fail), (code, output)]:
                last = dict(args, head="saved", complete=True, ok=status == 0, exit=status)
                evidence.observe(project, args, last, body)
            restored = json.loads(json.dumps(project))
            evidence.observe(restored, {"command": "pwd"},
                             dict(command="pwd", head="saved", ok=True, exit=0, complete=True), "/app")
            actual = "open" if evidence.pending(restored, "saved") else "settled"
            yield "suite", cmd + "/" + label, expected, actual


def edits():
    for idx, token in enumerate(("save()", "taux = 0.2", "return 3")):
        for pos in ("first", "last"):
            full, part, double = token, "prefix " + token, token + " + " + token
            lines = [full, part, double, "other"] if pos == "first" else [double, part, "other", full]
            for label, selected, target in [
                ("whole", full, full), ("part", part, part), ("ambiguous", double, None),
                ("stale", "other", None), ("outside", None, None),
            ]:
                line = lines.index(selected) + 1 if selected else len(lines) + 5
                original = "\n".join(lines)
                expected = "updated" if target else "refused"
                try:
                    changed = exactedit.apply(original, [{"old": token, "new": "NEW", "line": line}]).text
                except exactedit.EditError:
                    actual = "refused"
                else:
                    wanted = "\n".join(s.replace(token, "NEW") if s == target else s for s in lines)
                    actual = "updated" if target and changed == wanted else "wrong"
                yield "edit", f"{idx}/{pos}/{label}", expected, actual


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["family", "case", "expected", "actual"])
    writer.writerows(receipts())
    writer.writerows(edits())

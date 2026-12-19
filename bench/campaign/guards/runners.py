"""Replay the eight JS footers, then ten constructed variations and Rust cases."""
import csv
import json
import sys
from pathlib import Path

from birds.canvas import work_evidence as evidence


def cases():
    examples = json.loads(Path(__file__).with_name("js-footers.json").read_text())
    for name in ("jest", "vitest"):
        for case in ("pass", "mixed", "skip", "fail"):
            output = examples[name + "-" + case]
            yield name, case, int(case == "fail"), output, case in {"pass", "mixed"}
        yield name, "masked", 0, examples[name + "-fail"], False
    yield "npm test", "import", 0, "Test Suites: 1 failed, 1 total\nTests:       0 total", False
    yield "npm test", "padded", 0, "Tests:       0 total", False
    yield "pnpm exec vitest run", "runner", 0, "Tests  2 passed (2)\nErrors  1 error", False
    yield "npx jest", "todo", 0, "Tests:       1 todo, 1 total", False
    good = "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
    ignored = "test result: ok. 0 passed; 0 failed; 1 ignored; 0 measured; 0 filtered out;"
    failed = "test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out;"
    for case, report, settled in (("pass", good, True), ("skip", ignored, False),
                                  ("mixed", good + "\n" + ignored, True), ("masked", failed + "\n" + good, False)):
        yield "cargo test", case, 0, report, settled


def run():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["command", "case", "exit", "expected", "actual"])
    for command, label, status, report, settled in cases():
        project = {}
        args = {"command": command}
        for rc, text in [(1, ""), (status, report)]:
            last = dict(args, head="saved", complete=True, ok=rc == 0, exit=rc)
            evidence.observe(project, args, last, text)
        actual = "open" if evidence.pending(json.loads(json.dumps(project)), "saved") else "settled"
        writer.writerow([command, label, status, "settled" if settled else "open", actual])


if __name__ == "__main__":
    run()

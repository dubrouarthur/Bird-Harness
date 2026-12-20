"""Report applicability of the 108 tail handler on public commands without executing any."""
import ast
import re
from pathlib import Path
import sys
from collections import Counter
import subprocess
from random20 import go102, sequence100, phases100

REV = "06b8f62f271abfb0f4bdd1934070584ffa0abcea"


def pattern(root):
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if sha != REV:
        raise ValueError(f"Use an exact {REV} checkout")
    raw = subprocess.check_output(["git", "show", "HEAD:birds/standalone.py"], cwd=root)
    module = ast.parse(raw)
    worker, = [a.value.value for a in module.body if isinstance(a, ast.Assign)
               and getattr(a.targets[0], "id", None) == "WORKER"]
    regex, = [a.value.args[0].value for a in ast.parse(worker).body if isinstance(a, ast.Assign)
              and getattr(a.targets[0], "id", None) == "_test_tail"]
    return re.compile(regex)


def main(root):
    matcher = pattern(root)
    counts = Counter()

    def coverage(steps):
        for step in steps:
            for t in (step.get("tool_calls") or []):
                if sequence100.go_counts([[t]])["go_test"]:
                    c = t["arguments"]["command"]
                    counts["total"] += 1
                    counts["tail"] += bool(re.search(r"\|\s*tail\b", c))
                    counts["eligible"] += len(c) <= 1024 and bool(matcher.fullmatch(c))

    index = {(r["harness"], int(r["attempt"])): r for r in phases100.read() if r["slot"] == "19"}
    for r, _ in sequence100.sources():
        if sequence100.TASKS[r["task"]] == 19:
            key = (r["harness"], int(r["attempt"]))
            go102.extract((r, index.pop(key)), inspect_steps=coverage)
    if index or counts["total"] != 199 or counts["tail"] != 121:
        raise ValueError("Panel or command count changed")
    print(dict(counts))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

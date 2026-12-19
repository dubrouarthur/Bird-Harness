"""Run only the built-in synthetic sources. Never pass an external program to this demo."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from cases_extra import cases
from challenge import boundaries, choose
from contrast import Receipt, review

ROOT = Path(__file__).parent
SCRIPT = """
import json, sys
sys.path.insert(0, ".")
from solution import solve
rows = []
for item in json.load(sys.stdin):
    try:
        answer = solve(item)
        rows.append([type(answer).__name__, answer])
    except Exception:
        rows.append(None)
print(json.dumps(rows, allow_nan=False))
"""


def run(files, values):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in files.items():
            if Path(name).name != name or not name.endswith(".py"):
                raise ValueError("Expected fixture file")
            (Path(tmp) / name).write_text(text, encoding="utf-8")
        child = subprocess.run([sys.executable, "-IB", "-c", SCRIPT], input=json.dumps(values), text=True,
                               capture_output=True, timeout=10, cwd=tmp, check=True,
                               env={"PATH": os.defpath, "HOME": tmp, "LANG": "C.UTF-8"})
        return json.loads(child.stdout)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def measure(base, changes, probes):
    """No holdout inputs or labels cross this boundary."""
    if len(changes) > 4 or sum(len(c) for c in changes.values()) != len(set().union(*changes.values())):
        raise ValueError("Expected up to four disjoint fixture changes")
    original = [row[1] for row in probes]
    extra = list(boundaries(original))
    observations, samples, files = {}, {}, {}
    for n in range(len(changes) + 1):
        for subset in itertools.combinations(changes, n):
            s = "".join(sorted(subset))
            candidate = base.copy()
            for group in s:
                candidate.update(changes[group])
            files[s] = candidate
            outputs = run(candidate, original + extra)
            samples[s] = outputs[len(probes):]
            outcomes = tuple((name, "unknown" if answer is None else
                              "pass" if answer == [type(expected).__name__, expected] else "fail")
                             for (name, _, expected), answer in zip(probes, outputs))
            observations[s] = Receipt(digest(candidate), digest([probes, sys.version_info[:2]]), outcomes)
    passing = [s for s, r in observations.items() if s and all(v == "pass" for _, v in r.values)]
    reviews = {}
    for s in passing:
        item = observations[s]
        ablated = {g: observations[s.replace(g, "")] for g in s}
        rc = review(observations[""], item, item, ablated)
        reviews[s] = {"decision": rc.action, "uncovered": list(rc.uncovered), "witnesses": list(rc.witnesses)}
    matrix = [[samples[s][i] for s in passing] for i in range(len(extra))]
    selected = choose(matrix) if len(passing) > 1 else ()
    questions = [dict(value=extra[i], outcomes=dict(zip(passing, matrix[i]))) for i in selected]
    # Do not use the tests reserved for evaluation to modify or rank these candidates.
    return dict(versions=len(files), extra_inputs=len(extra), public_green=passing,
                checks=reviews, questions=questions), files


def audit(row, versions, reserved):
    # Independent evaluation after locking all questions. The labels here are
    # never used in choose, review, or any request to a model.
    correct = {}
    for s in row["public_green"]:
        answers = run(versions[s], [value for _, value, _ in reserved])
        correct[s] = all(a == [type(expected).__name__, expected]
                         for a, (_, _, expected) in zip(answers, reserved))
    pairs = list(itertools.combinations(correct, 2))
    discordant = [(a, b) for a, b in pairs if correct[a] != correct[b]]
    def separated(pair, questions):
        a, b = pair
        return any(q["outcomes"][a] != q["outcomes"][b] for q in questions)
    return dict(reserved_ok=correct, discordant=len(discordant),
                separated=sum(separated(pair, row["questions"]) for pair in discordant))


def main():
    report = {}
    for scenario in cases():
        record, versions = measure(scenario["base"], scenario["changes"], scenario["probes"])
        record["audit"] = audit(record, versions, scenario["oracle"])
        report[scenario["name"]] = record
        print(scenario["name"], record["public_green"], [q["value"] for q in record["questions"]], record["audit"])
    out = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if sys.argv[1:] == ["--check"]:
        if out != (ROOT / "results.json").read_text(encoding="utf-8"):
            raise SystemExit("Results differ")
    else:
        (ROOT / "results.json").write_text(out, encoding="utf-8")


if __name__ == "__main__":
    main()

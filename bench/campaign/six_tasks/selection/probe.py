"""Measure two verdict modules on the same real pytest outputs. No model or network."""
import argparse
import csv
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

FLAGS = ("--lf", "--last-failed", "--ff", "--failed-first")
HEADER = "run-last-failure: 1 known failures not in selected tests"
COLUMNS = ["flag", "history", "followup", "exit", "header", "expect_open", "is_open", "eligible", "ok"]


def load_module(root):
    location = Path(root) / "birds/canvas/work_evidence.py"
    spec = importlib.util.spec_from_file_location("work_evidence", location)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def execute(folder, *flags, code=0):
    env = {"HOME": str(folder.parent), "PATH": os.environ["PATH"], "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "TMPDIR": str(folder.parent), "LC_ALL": "C.UTF-8"}
    argv = [sys.executable, "-IB", "-m", "pytest", "--color=no", *flags]
    result = subprocess.run(argv, check=False, cwd=folder, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=30)
    if result.returncode != code:
        raise RuntimeError(f"Unexpected pytest exit {result.returncode} for {flags}")
    return "python3 -m pytest --color=no " + " ".join(flags), result.stdout


def observe(api, state, report, cwd="package", head="r1"):
    command, output = report
    args = {"directory": cwd, "command": command}
    last = {**args, "head": head, "exit": 0, "complete": True, "ok": True}
    state.update(head=head, last_run=last)
    api.observe(state, args, last, output)
    return last


def score(api, report, follow, directory, revision, expected):
    state = {}
    last = observe(api, state, report)
    if follow:
        state = json.loads(json.dumps(state))
        last = observe(api, state, follow, directory, revision)
    pending = int(bool(api.pending(state, state["head"])))
    eligible = int(api.current_test(state, state["head"]))
    clean_exit = last["exit"] == 0 and last["ok"] is True
    in_scope = bool(api.summary(state, state["head"], "en"))
    ok = clean_exit and pending == in_scope == expected and eligible == (1 - expected)
    return [pending, eligible, int(ok)]


def collect(flag):
    with tempfile.TemporaryDirectory() as tmp:
        app, other = (Path(tmp) / s for s in ("package", "sibling"))
        for folder in (app, other):
            folder.mkdir()
            (folder / "test_selected.py").write_text("def test_selected(): assert True\n")
        old = app / "test_old.py"
        old.write_text("def test_old(): assert False\n")
        execute(app, code=1)  # populate a prior-run cache before the harness observes anything
        live = execute(app, flag, "test_selected.py")
        quiet = execute(app, flag, "-q", "test_selected.py")
        if HEADER in quiet[1] or "1 passed" not in quiet[1]:
            raise RuntimeError("The quiet-mode limitation changed. Review the protocol.")
        focus = execute(app, "-q", "test_selected.py")
        sibling = execute(other, "-q")
        old.write_text("def test_old(): assert True\n")
        repaired = execute(app, "-q")
        old.write_text("def test_old(): assert False\n")
        execute(app, code=1)
        old.unlink()
        gone = execute(app, flag)
        broad = execute(app, "-q")
        for history, first, final, head in (("omitted", live, repaired, "r2"), ("removed", gone, broad, "r1")):
            if HEADER not in first[1] or "1 passed" not in first[1]:
                raise RuntimeError("Expected collection notice not found")
            yield history, "none", first, None, "package", "r1", 1
            yield history, "targeted", first, focus, "package", "r1", 1
            yield history, "sibling", first, sibling, "sibling", "r1", 1
            yield history, "full", first, final, "package", head, 0
        fresh = execute(other, flag)
        if HEADER in fresh[1] or "1 passed" not in fresh[1]:
            raise RuntimeError("Unexpected status for fresh control")
        yield "clean", "none", fresh, None, "package", "r1", 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    modules = [load_module(root) for root in (args.baseline, args.candidate)]
    rows = [[], []]
    for flag in FLAGS:
        for history, followup, first, second, directory, head, expected in collect(flag):
            data = [flag, history, followup, 0, int(HEADER in first[1]), expected]
            for api, target in zip(modules, rows, strict=True):
                target.append(data + score(api, first, second, directory, head, expected))
    for label, results in zip(("31", "32"), rows, strict=True):
        with (args.destination / f"pytest{label}.csv").open("w", newline="", encoding="utf-8") as file:
            csvout = csv.writer(file, lineterminator="\n")
            csvout.writerow(COLUMNS)
            csvout.writerows(results)
        print(label, sum(row[-1] for row in results), "of", len(results))
    print("Quiet first run omitted the notice for each of the four aliases. Excluded from the scored cases.")


if __name__ == "__main__":
    main()

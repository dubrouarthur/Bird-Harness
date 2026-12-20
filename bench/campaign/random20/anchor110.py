"""Reproduce the location benchmark. Source blobs only. No tests or solutions are loaded.
Usage: python anchor110.py checkout_107 checkout_110 folder_of_three_git_repos
Use directory names task, python-statemachine and fastapi. Only committed .py/.go blobs
at the exact public base revisions are read. Only aggregates leave this process.
"""

import csv
import importlib.util
import random
import subprocess
import sys
from pathlib import Path

REPOS = {
    "go-task/task": "54bdcba369357b47e19066b57badfb216a4c8d95",
    "fgmacedo/python-statemachine": "8d17ba9f6ba8420cf05fddb94013bc221ed9a222",
    "fastapi/fastapi": "11614be9021aa4ac078d4d0693a8b5250a1010d8",
}
BASE = "81c4a029d3c9694d92ef9defbf726e01bbb5bcc7"


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def locator(path, label):
    mod = importlib.util.spec_from_file_location(
        label, Path(path) / "birds/canvas/exactedit.py"
    )
    m = importlib.util.module_from_spec(mod)
    sys.modules[label] = m
    mod.loader.exec_module(m)
    return m._nearest


def cases(root, sha):
    # Preselect by path and file size only. Do not select by recovery outcome.
    rng = random.Random(110)
    paths = [
        p
        for p in git(root, "ls-tree", "-r", "--name-only", sha).decode().splitlines()
        if p.endswith((".go", ".py")) and "test" not in p.lower() and "vendor/" not in p
    ]
    rng.shuffle(paths)
    blocks = []
    for path in paths:
        raw = git(root, "show", f"{sha}:{path}")
        if len(raw) > 160000:
            continue
        lines = raw.decode("utf-8").splitlines()
        if len(lines) < 40:
            continue
        for start in rng.sample(range(len(lines) - 6), min(20, len(lines) - 6)):
            snippet = lines[start : start + 7]
            if len({s.strip() for s in snippet if len(s.strip()) >= 4}) < 4:
                continue
            if sum(lines[i : i + 7] == snippet for i in range(len(lines) - 6)) != 1:
                continue
            # One stale line in the middle, retaining the six original neighbours.
            stale = snippet.copy()
            stale[3] = "changed_line_110()"
            if stale[3] in lines:
                continue
            blocks.append((lines, start, "\n".join(stale) + "\n"))
            if len(blocks) == 200:
                return blocks
    return blocks


def main(before, after, data):
    if git(before, "rev-parse", "HEAD").decode().strip() != BASE:
        raise ValueError("unexpected baseline")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "repo",
            "n",
            "top1_before",
            "top1_after",
            "plus",
            "minus",
            "top3_before",
            "top3_after",
        ]
    )
    old, new = locator(before, "base"), locator(after, "candidate")
    for repo, sha in REPOS.items():
        name = repo.split("/")[1]
        rows = cases(Path(data) / name, sha)
        counts = [0] * 6
        for lines, start, stale in rows:
            a = [i for i, _ in old(lines, stale)]
            b = [i for i, _ in new(lines, stale)]
            good = a[:1] == [start]
            now = b[:1] == [start]
            flags = [
                good,
                now,
                now and not good,
                good and not now,
                start in a,
                start in b,
            ]
            counts = [v + int(f) for v, f in zip(counts, flags)]
        writer.writerow([name, len(rows), *counts])


if __name__ == "__main__":
    main(*sys.argv[1:])

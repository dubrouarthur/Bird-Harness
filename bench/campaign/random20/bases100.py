"""Public git objects at the pinned base. No checkout or execution of any project code."""

from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import subprocess as sp
import sys
import tomllib

DS = "0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea"
HERE = Path(__file__).parent


def setup(destination):
    root = Path(destination).resolve()
    root.mkdir(exist_ok=True)

    def clone(key, url, revision):
        where = root / key
        if not where.exists():
            sp.run(["git", "init", "-q", "--bare", str(where)], check=True)
        if sp.run(
            ["git", "-C", str(where), "cat-file", "-e", revision + "^{commit}"],
            capture_output=True,
        ).returncode:
            sp.run(
                [
                    "git",
                    "-C",
                    str(where),
                    "fetch",
                    "--no-tags",
                    "-q",
                    "--depth=1",
                    url,
                    revision,
                ],
                check=True,
                timeout=140,
            )
        sha = (
            sp.check_output(
                [
                    "git",
                    "-C",
                    str(where),
                    "rev-parse",
                    "--verify",
                    revision + "^{commit}",
                ]
            )
            .decode()
            .strip()
        )
        if sha != revision:
            raise ValueError("base revision mismatch")
        return where

    ds = clone("ds", "https://github.com/datacurve-ai/deep-swe.git", DS)

    def prepare(row):
        slot, task = row["slot"], row["task"]
        if not slot.isdigit() or not re.fullmatch(r"[a-z0-9._-]+", task):
            raise ValueError("invalid input")
        raw = sp.check_output(
            ["git", "-C", str(ds), "show", DS + ":tasks/" + task + "/task.toml"]
        )
        meta = tomllib.loads(raw.decode())["metadata"]
        url, rev = meta["repository_url"], meta["base_commit_hash"]
        if url == "https://github.com/eicrud/eicrud" and rev == "68dafce":
            rev = "68dafce500a85227b996d8fcab466d7a0c88809e"
        if not re.fullmatch(
            r"https://github.com/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+", url
        ) or not re.fullmatch(r"[a-f0-9]{40}", rev):
            raise ValueError("unknown source")
        clone(slot, url, rev)
        (root / ("revision-" + slot)).write_text(rev)
        print(slot, rev, url, flush=True)

    with (HERE / "schedule.csv").open() as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["attempt"] == "1" and r["benchmark"] == "deep-swe"
        ]
    with ThreadPoolExecutor(4) as executor:
        list(executor.map(prepare, rows))


if __name__ == "__main__":
    setup(sys.argv[1])

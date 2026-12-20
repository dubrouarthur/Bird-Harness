"""Independent, in-memory trials on pristine public sources. Never run edits, shells or repository code."""

import concurrent.futures as cf
import csv
import hashlib
import json
import re
from pathlib import Path
import subprocess as sp
import sys
import time
from functools import lru_cache

from random20 import sequence100 as seq, phases100 as panel, replay100 as replay
from birds.canvas import exactedit


@lru_cache(maxsize=256)
def read(base, slot, path):
    objects = base / slot
    rev = (base / ("revision-" + slot)).read_text().strip()
    if not re.fullmatch(r"[a-f0-9]{40}", rev):
        raise ValueError("base")
    # Use an immutable Git object name. No checkout, filters or shell.
    spec = rev + ":" + path
    raw = sp.run(
        ["git", "-C", str(objects), "cat-file", "-s", spec],
        capture_output=True,
        timeout=10,
    )
    if raw.returncode or int(raw.stdout) > 1_000_000:
        return None
    data = sp.run(
        ["git", "-C", str(objects), "cat-file", "blob", spec],
        capture_output=True,
        timeout=10,
    )
    if data.returncode or b"\0" in data.stdout:
        return None
    try:
        text = data.stdout.decode("utf-8")
    except UnicodeError:
        return None
    if "\r\n" in text and text.count("\r\n") == text.count("\n"):
        text = text.replace("\r\n", "\n")
    return text


def apply(source, edits):
    try:
        changed = exactedit.apply(source, edits).text
        return None if changed == source else changed
    except exactedit.EditError:
        return None


def compare(source, edits):
    if source is None:
        return "no_source"
    joined = apply(source, edits)
    first = apply(source, [edits[0]])
    second = apply(first, [edits[1]]) if first is not None else None
    if second is None:
        return "neither" if joined is None else "joint_only"
    if joined is None:
        return "serial_only"
    return "equal" if joined == second else "different"


def extract(item):
    base, ref, expected = item
    for attempt in range(3):
        try:
            blob = seq.ap.fetch(ref)
            break
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if hashlib.sha256(blob).hexdigest() != expected["sha256"]:
        raise ValueError("source changed")
    result = []
    seen = set()
    num = 0
    for step in json.loads(blob)["steps"]:
        group = step.get("tool_calls") or []
        if seq.pair_counts([group])["explicit_pairs"]:
            num += 1
            if replay.project(group, True) == "admitted":
                a, b = map(replay.convert, group)
                path = a["path"].removeprefix("/app/")
                source = read(base, expected["slot"], path)
                tag = compare(source, a["edits"] + b["edits"])
                result.append((num, int(path not in seen), tag))
        for tool in group:
            args = tool.get("arguments") or {}
            if isinstance(args, dict) and "edit" in seq.tags(tool):
                path = args.get("path") or args.get("file_path")
                if isinstance(path, str):
                    seen.add(path.removeprefix("/app/"))
    return expected, result


def main():
    directory = Path(replay.cli.__file__).resolve().parents[1]
    revision = sp.check_output(
        ["git", "-C", str(directory), "rev-parse", "HEAD"], text=True
    ).strip()
    if replay.REVISIONS.get(revision) != 100:
        raise ValueError("use the pinned 100 runtime")
    sp.run(
        ["git", "-C", str(directory), "diff", "--quiet", "HEAD", "--", "birds"],
        check=True,
    )
    by_key = {
        (r["harness"], int(r["slot"]), int(r["attempt"])): r for r in panel.read()
    }
    inputs = [
        (
            Path(sys.argv[1]),
            r,
            by_key[r["harness"], seq.TASKS[r["task"]], int(r["attempt"])],
        )
        for r, _ in seq.sources()
    ]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["harness", "slot", "attempt", "pair", "first_observed", "comparison"]
    )
    with cf.ThreadPoolExecutor(5) as pool:
        for r, result in pool.map(extract, inputs):
            for rec in result:
                writer.writerow([r["harness"], r["slot"], r["attempt"], *rec])
            sys.stdout.flush()


if __name__ == "__main__":
    main()

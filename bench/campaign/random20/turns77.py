"""Public Qwen tool groups and recurrence. Do not retain prompts, arguments, or outputs."""

import csv
import hashlib
import itertools
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from random20.action_profile import fetch
from random20.frozen_hub import checked_read  # noqa: E402
from random20.deep_swe_usage import BENCH, HARNESSES, MODEL, table

from compare_hlb import INDEX, INDEX_SHA

ROOT = Path(__file__).parent
VERSION20 = "releases/v0.1.20/20261220T075659Z/index.json"
DIGEST20 = "f0b94bacaa3d30db0e95e1cf373919962f5a6763a0e962e0c0eb36167e486a5f"
REFS = (*HARNESSES, "qwen-code", "zcode", "grok-build")


def release():
    old = json.loads(checked_read(INDEX, INDEX_SHA, 1_000_000))
    new = json.loads(checked_read(VERSION20, DIGEST20, 1_000_000))

    def cells(index):
        return {
            (r["harness"], r["benchmark"]): r
            for r in index["cells"]
            if r["model"] == MODEL and r["effort"] == "high"
        }

    a, b = cells(old), cells(new)
    if len(a) != 50 or a.keys() != b.keys():
        raise ValueError("Qwen panel changed")
    for key, c in a.items():
        path = c["path"] + "trials.csv"
        if (
            c["board"] != b[key]["board"]
            or old["files"][path]["sha256"] != new["files"][path]["sha256"]
        ):
            raise ValueError("Qwen trial summary changed")
    with (ROOT / "schedule.csv").open() as f:
        tasks = {
            (r["task"], r["attempt"])
            for r in csv.DictReader(f)
            if r["benchmark"] == BENCH
        }
    for name in REFS:
        cell = b[name, BENCH]
        path = cell["path"] + "trials.csv"
        meta = new["files"][path]
        rows = table(checked_read(path, meta["sha256"], 250000))
        chosen = [
            r
            for r in rows
            if (r["task"], r["attempt"]) in tasks and r["verdict"] in ("pass", "fail")
        ]
        if len(chosen) != 33 or {(r["task"], r["attempt"]) for r in chosen} != tasks:
            raise ValueError("incomplete sample " + name)
        if not all(
            r["harness"] == name
            and r["effort"] == "high"
            and r["model"] == MODEL
            and r["benchmark"] == BENCH
            and r["provider"] == "hf-endpoint"
            for r in chosen
        ):
            raise ValueError("foreign row " + name)
        yield from sorted(chosen, key=lambda r: (r["task"], r["attempt"]))


def signals(steps):
    # Compare exact ordered tool groups. Outputs and model text are never inputs.
    keys = []
    for step in steps:
        if calls := step.get("tool_calls"):
            group = [(c.get("function_name"), c.get("arguments")) for c in calls]
            data = json.dumps(group, sort_keys=True, separators=(",", ":")).encode()
            keys.append(hashlib.sha256(data).digest())
    if not keys:
        raise ValueError("missing tool metadata")
    freq = Counter(keys)
    return {
        "tool_turns": len(keys),
        "unique": len(freq),
        "most_common": max(freq.values()),
        "consecutive": sum(x == y for x, y in itertools.pairwise(keys)),
        "triple": sum(
            keys[i] == keys[i + 1] == keys[i + 2] for i in range(len(keys) - 2)
        ),
        "alternating": sum(
            keys[i] != keys[i + 1] and keys[i : i + 2] * 3 == keys[i : i + 6]
            for i in range(len(keys) - 5)
        ),
    }


def profile(r):
    row = {k: r[k] for k in ("harness", "task", "attempt", "calls", "verdict")}
    for i in range(3):
        try:
            blob = fetch(r)
            return {
                **row,
                "file_sha256": hashlib.sha256(blob).hexdigest(),
                **signals(json.loads(blob)["steps"]),
            }
        except OSError:
            if i >= 2:
                raise
            time.sleep(i + 1)


if __name__ == "__main__":
    items = list(release())
    with ThreadPoolExecutor(max_workers=3) as pool:
        out = pool.map(profile, items)
        first = next(out)
        writer = csv.DictWriter(sys.stdout, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        for record in out:
            writer.writerow(record)
            sys.stdout.flush()

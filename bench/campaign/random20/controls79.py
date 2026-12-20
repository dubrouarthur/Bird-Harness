"""Rebuild the 25-harness panel from the pinned public Hub release. No model calls."""

import csv
import hashlib
import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
BASE = "https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
INDEX = "releases/v0.1.20/20261220T075659Z/index.json"
INDEX_SHA = "f0b94bacaa3d30db0e95e1cf373919962f5a6763a0e962e0c0eb36167e486a5f"
PLAN_SHA = "c7ba65ceaedb65e634118c07e929c14c8e994a8a69af84861be34fe6bc256070"
BUILD = "c4c324cf32e5721da1adf6955807e6889fe9b19013fdcf228f5e2f7372b80b4d"
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
BIRD = "Bird 79"
SUITES = {"deep-swe": 108, "terminal-bench-2.1": 87}
REF_SHA = "ac7cef8742c8912504df189999867851ac375b7cc7cb2ce5c97cbd32c195ee2c"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def table(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def schedule(path):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == PLAN_SHA, "unknown schedule")
    return {
        int(r["slot"]): (r["benchmark"], r["task"], int(r["attempt"]))
        for r in table(data)
    }


def checked_read(path, sha, limit):
    with urllib.request.urlopen(BASE + path, timeout=40) as r:
        raw = r.read(limit + 1)
    require(
        len(raw) <= limit and hashlib.sha256(raw).hexdigest() == sha,
        "public data changed",
    )
    return raw


def reference(plan, out, *, all_deep=False):
    suites = {"deep-swe": 108} if all_deep else SUITES
    if all_deep:
        require(len(plan) == len(set(plan.values())) == 324, "need all 324 DeepSWE attempts")
    index = json.loads(checked_read(INDEX, INDEX_SHA, 1_000_000))
    cells = [
        c
        for c in index["cells"]
        if c["model"] == MODEL and c["effort"] == "high" and c["benchmark"] in suites
    ]
    names = {c["harness"] for c in cells}
    require(
        index["release"] == "0.1.20" and len(names) == 25 and len(cells) == 25 * len(suites),
        "wrong release",
    )
    require(
        {(c["harness"], c["benchmark"]) for c in cells}
        == {(h, b) for h in names for b in suites},
        "incomplete roster",
    )

    def fetch(c):
        path = c["path"] + "trials.csv"
        meta = index["files"][path]
        require(
            0 < meta["bytes"] <= 200000 and path.startswith("results/"),
            "bad row metadata",
        )
        rows = table(checked_read(path, meta["sha256"], meta["bytes"]))
        attempts = {}
        infra = passes = 0
        for r in rows:
            require(
                all(r[k] == c[k] for k in ("harness", "effort", "model", "benchmark"))
                and r["provider"] == "hf-endpoint",
                "mixed cells",
            )
            if r["verdict"] == "infra-excluded" and not r["attempt"]:
                infra += 1
                continue
            key = (r["benchmark"], r["task"], int(r["attempt"]))
            require(
                key not in attempts
                and r["verdict"] in {"pass", "fail"}
                and key[-1] in (1, 2, 3),
                "invalid trial",
            )
            attempts[key] = r
            passes += r["verdict"] == "pass"
        size = SUITES[c["benchmark"]]
        require(
            len({k[1] for k in attempts}) == size and len(attempts) == size * 3,
            "unbalanced trials",
        )
        require(
            (len(attempts), infra, passes)
            == tuple(c["board"][k] for k in ("n_scored", "n_infra", "n_pass")),
            "board mismatch",
        )
        return {
            (c["harness"], slot): attempts[k]
            for slot, k in plan.items()
            if k[0] == c["benchmark"]
        }

    selected = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for chunk in pool.map(fetch, cells):
            selected.update(chunk)
    require(len(selected) == (8100 if all_deep else 1500), "incomplete references")
    writer = csv.writer(out, lineterminator="\n")
    cols = ("verdict", "cost_usd", "agent_s", "model_s", "trial_s", "calls")
    writer.writerow(["harness", "slot", *cols])
    for (name, slot), r in sorted(selected.items()):
        writer.writerow([name, slot, *(r[k] for k in cols)])


if __name__ == "__main__":
    data = io.StringIO()
    reference(schedule(HERE / "schedule.csv"), data)
    raw = data.getvalue().encode()
    require(hashlib.sha256(raw).hexdigest() == REF_SHA, "reference mismatch")
    sys.stdout.buffer.write(raw)

"""H159 diagnostic on already scored public action events. Offline by default.

From a checkout with bench, add bench:bench/campaign to PYTHONPATH.
Run python -BP -m ovh159.public_replay. For --refresh also prepend
the H159 checkout root to PYTHONPATH. Read-only public downloads.
No model or verifier runs. Control only inspects tool names, argument
fingerprints, edit markers and observation fingerprints. Never execute
commands from traces or inspect model reasoning or proposed solutions.
The only output of --refresh is a CSV of aggregate counts and trial digests.

One tool-bearing turn per ATIF step. Exclude the whole group on a possible
edit, ambiguous association, missing result or empty observation. An edit
marker is a conservative proxy, not the revision of a Bird workspace. No
portable tool error classification is assumed. The action-only control holds
results constant. The error sensitivity check marks *all* complete results
as errors to count identical triplets, never as observed errors.
"""

import argparse
import csv
import hashlib
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from random20 import events121, frozen_hub, paired88, study121
from random20.deep_swe_usage import table
from random20.paired88 import require

HARNESSES = ("openhands-sdk", "mini-swe-agent")
PIN = "560528d37d52f7e89198d51895976ffa4ed2ecb89c26eec9c2f675ab8e36f267"
CSV_PIN = "30bbf14b97dba343b6e74426162b51fccef786f9966949408df72bdfc78bf35c"
FILE = Path(__file__).with_name("public_replay.csv")
METRICS = (
    "turns",
    "actions",
    "edit_barrier",
    "unlinked_barrier",
    "complete",
    "single_fallback",
    "repeat",
    "cycle",
    "action_only_repeat",
    "action_only_cycle",
    "identical_triplet",
)
BASE = ("harness", "slot", "attempt", "passed", "sha256")
FIELDS = (*BASE, *METRICS)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def linked(tools, observations):
    """Return ordered digests or nothing. Never infer positions in a batch."""
    if len(tools) != len(observations) or not tools:
        return (), False
    sources = [o.get("source_call_id") for o in observations]
    ids = [c.get("tool_call_id") for c in tools]
    fallback = len(sources) == 1 and not sources[0]
    if not fallback:
        if not all(ids) or len(set(ids)) != len(ids) or set(ids) != set(sources):
            return (), False
        mapping = dict(zip(sources, observations, strict=True))
        observations = [mapping[i] for i in ids]
    if not all(o.get("content") for o in observations):
        return (), False
    return tuple(digest(o["content"]) for o in observations), fallback


def measure(steps, detector):
    exact, control, sensitivity = detector(), detector(), detector()
    counts = Counter()
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            for watch in (exact, control, sensitivity):
                watch.observe((), (), changed=True)
            continue
        counts["turns"] += 1
        counts["actions"] += len(tools)
        changed = any("edit" in events121.classify(t)[0] for t in tools)
        results, single = (), False
        if changed:
            counts["edit_barrier"] += 1
        else:
            results, single = linked(
                tools, (step.get("observation") or {}).get("results") or []
            )
            if not all(
                t.get("function_name") and isinstance(t.get("arguments"), dict)
                for t in tools
            ):
                results, single = (), False
            counts["complete" if results else "unlinked_barrier"] += 1
            counts["single_fallback"] += single
        actions = (
            tuple(digest((t["function_name"], t["arguments"])) for t in tools)
            if results
            else ()
        )
        signal = exact.observe(actions, results, changed=changed)
        if signal:
            require(signal in ("repeat", "cycle"), "unexpected replay signal")
            counts[signal] += 1
        signal = control.observe(actions, ("constant",) * len(results), changed=changed)
        if signal:
            counts["action_only_" + signal] += 1
        signal = sensitivity.observe(
            actions, tuple("error:" + r for r in results), changed=changed
        )
        counts["identical_triplet"] += signal == "errors"
    return {k: counts[k] for k in METRICS}


def panel():
    rows = [
        r
        for r in study121.load()
        if r["harness"] in HARNESSES
        and paired88.PLAN[r["slot"]]["benchmark"] == "deep-swe"
    ]
    require(
        len(rows) == len({r["sha256"] for r in rows}) == 66, "incomplete public cohort"
    )
    return sorted(rows, key=lambda r: (r["harness"], r["slot"], r["attempt"]))


def sources(archive):
    data = (
        frozen_hub.verify(archive.read_bytes(), frozen_hub.DIGEST, frozen_hub.SIZE)
        if archive
        else frozen_hub.read_public(
            frozen_hub.ARCHIVE, frozen_hub.DIGEST, frozen_hub.SIZE
        )
    )
    cells = frozen_hub.split_cells(data)
    trials = {}
    for name in HARNESSES:
        path = f"results/{name}/Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv"
        for row in table(cells[path]):
            if not row["attempt"] and row["verdict"] == "infra-excluded":
                continue
            key = (name, row["task"], row["attempt"])
            require(
                key not in trials
                and row["provider"] == "hf-endpoint"
                and row["verdict"] in ("pass", "fail"),
                "unscored or duplicate",
            )
            trials[key] = row
    for frozen in panel():
        row = trials[
            frozen["harness"],
            paired88.PLAN[frozen["slot"]]["task"],
            str(frozen["attempt"]),
        ]
        require(
            frozen["calls"] == int(row["calls"])
            and frozen["passed"] == int(row["verdict"] == "pass"),
            "trial mismatch",
        )
        yield frozen, row


def replay(pair):
    from birds.canvas.turn_watch import TurnWatch

    frozen, row = pair
    for attempt in range(3):
        try:
            blob = events121.a.fetch(row)
            break
        except OSError:
            if attempt == 2:
                raise ValueError("public download unavailable") from None
            time.sleep(2**attempt)
    require(
        hashlib.sha256(blob).hexdigest() == frozen["sha256"],
        "trajectory digest changed",
    )
    # No prompts, traces, action digests, output digests or text leave this function.
    counts = measure(json.loads(blob)["steps"], TurnWatch)
    return {**{k: frozen[k] for k in BASE}, **counts}


def verify(rows):
    for row, frozen in zip(rows, panel(), strict=True):
        require(
            tuple(row) == FIELDS and all(str(row[k]) == str(frozen[k]) for k in BASE),
            "trial key",
        )
        for k in (*METRICS, "passed"):
            row[k] = int(row[k])
            require(row[k] >= 0, "negative count")
        require(
            row["turns"] == frozen["turns"] and row["actions"] == frozen["actions"],
            "clock mismatch",
        )
        require(
            row["turns"]
            == row["complete"] + row["edit_barrier"] + row["unlinked_barrier"],
            "barriers",
        )
        require(
            row["single_fallback"] <= row["complete"]
            and all(row[k] <= row["complete"] for k in METRICS[6:]),
            "invalid signals",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument(
        "--archive", type=Path, help="optional pinned public trials.csv.gz"
    )
    args = parser.parse_args()
    if args.refresh:
        from birds.canvas import turn_watch

        require(
            hashlib.sha256(Path(turn_watch.__file__).read_bytes()).hexdigest() == PIN,
            "detector changed",
        )
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(replay, sources(args.archive)))
        verify(rows)
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return
    require(
        hashlib.sha256(FILE.read_bytes()).hexdigest() == CSV_PIN, "aggregate changed"
    )
    with FILE.open() as stream:
        rows = list(csv.DictReader(stream))
    verify(rows)
    for name in HARNESSES:
        subset = [r for r in rows if r["harness"] == name]
        print(
            name,
            len(subset),
            {k: sum(r[k] for r in subset) for k in ("passed", *METRICS)},
        )


if __name__ == "__main__":
    main()

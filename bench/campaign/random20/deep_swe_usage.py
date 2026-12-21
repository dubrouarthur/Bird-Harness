"""Descriptive Qwen4 DeepSWE usage, Harness Hub v0.1.19 and frozen Bird 52/57.

From the repo root, set PYTHONPATH=bench and run this script with
--output <new directory>. The only network reads are the pinned release index
and its archived aggregate, split into five checksummed tables. No trial paths or trajectories are opened.

Only scored rows enter means. Bird time excludes setup and grading. HLB agent,
model and whole-trial clocks are separate. Providers, budgets and selected
tasks differ. Bird 57 is a diagnostic rerun, outside the registered draw.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from statistics import mean, median

from compare_hlb import INDEX, INDEX_SHA
if __package__:
    from .frozen_hub import checked_read
else:
    from frozen_hub import checked_read

MODEL = "Qwen/Qwen4-35B-A3B-FP8"
BENCH = "deep-swe"
HARNESSES = ("claude-code", "deepseek-harness", "openhands-sdk", "mini-swe-agent", "oppi")
SLOTS = ("10", "12", "18")
LOCAL = {
    "schedule.csv": "c7ba65ceaedb65e634118c07e929c14c8e994a8a69af84861be34fe6bc256070",
    "trials52.csv": "050bba58f5302041daa2a977898f63ddff0390356748bf50d049db06c9b4b866",
    "deep-pilots.csv": "286c6695a56ad915bfe58932700bb6ffb8ed33b30c6d1dc5af6e4157bbae4743",
}


def table(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def local_data(panel):
    files = {}
    for name, digest in LOCAL.items():
        raw = (panel / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} changed. Review the frozen panel.")
        files[name] = table(raw)
    schedule = {r["slot"]: r for r in files["schedule.csv"]}
    if len(schedule) != 60 or any(schedule[s]["benchmark"] != BENCH or
                                  schedule[s]["attempt"] != "1" for s in SLOTS):
        raise ValueError("Invalid first-attempt selection")
    series52 = [r for r in files["trials52.csv"] if r["benchmark"] == BENCH]
    series57 = [r for r in files["deep-pilots.csv"] if r["series"] == "57"]
    if any(any(r[k] != schedule[r["slot"]][k] for k in ("task", "attempt", "benchmark"))
           for r in series52):
        raise ValueError("Bird 52 differs from the schedule")
    if len(series52) != 33 or len(series57) != 6:
        raise ValueError("Incomplete Bird data")
    return [schedule[s]["task"] for s in SLOTS], {"bird-52": series52, "bird-57": series57}


def references(fetch=checked_read):
    index = json.loads(fetch(INDEX, INDEX_SHA, 1_000_000))
    if index["release"] != "0.1.19":
        raise ValueError("Unexpected release")
    tasks = None
    for name in HARNESSES:
        expected = dict(harness=name, model=MODEL, effort="high", benchmark=BENCH)
        cell, = [c for c in index["cells"] if all(c[k] == v for k, v in expected.items())]
        path = f"results/{name}/Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv"
        if cell["path"] + "trials.csv" != path:
            raise ValueError("Unexpected trial summary path")
        meta = index["files"][path]
        if not 0 < meta["bytes"] <= 200_000:
            raise ValueError("Unexpected trial summary size")
        raw = fetch(path, meta["sha256"], meta["bytes"])
        rows, infra = {}, 0
        for r in table(raw):
            if any(r[k] != v for k, v in expected.items()) or r["provider"] != "hf-endpoint":
                raise ValueError("Mixed HLB cells")
            if r["verdict"] == "infra-excluded" and not r["attempt"]:
                infra += 1
                continue
            key = (r["task"], r["attempt"])
            if key in rows or r["verdict"] not in ("pass", "fail"):
                raise ValueError("Invalid or duplicate verdict")
            rows[key] = r
        if tasks is None:
            tasks = {task for task, _ in rows}
        if len(tasks) != 108 or set(rows) != {(t, a) for t in tasks for a in ("1", "2", "3")}:
            raise ValueError("Incomplete or inconsistent HLB panel")
        board = cell["board"]
        passed = sum(r["verdict"] == "pass" for r in rows.values())
        if (len(rows), infra, passed) != (board["n_scored"], board["n_infra"], board["n_pass"]):
            raise ValueError("HLB counts do not match")
        for field in ("calls", "agent_s", "model_s"):
            value = mean(float(r[field]) for r in rows.values())
            if float(f"{value:.4g}") != board[field + "_per_trial"]:
                raise ValueError(f"HLB mean differs for {name} {field}")
        yield name, rows, infra, meta["sha256"]


def summary(name, scope, rows, excluded, digest):
    local = name.startswith("bird-")
    calls = [int(r["calls"]) for r in rows]
    passed = sum(r["status" if local else "verdict"] == "pass" for r in rows)
    out = dict(scope=scope, harness=name, scored=len(rows), passed=passed, infra=excluded,
               calls_total=sum(calls), calls_mean=f"{mean(calls):.3f}", calls_median=median(calls))
    for k in ("agent_s", "model_s", "trial_s", "seconds"):
        col = "bird_local_s_mean" if k == "seconds" else "hlb_" + k + "_mean"
        out[col] = f"{mean(float(r[k]) for r in rows):.3f}" if local == (k == "seconds") else ""
    return dict(out, source_sha256=digest)


def compare(panel, fetch=checked_read):
    tasks, birds = local_data(panel)
    full, paired = [], []
    for name, rows, infra, digest in references(fetch):
        full.append(summary(name, "hlb_108x3", list(rows.values()), infra, digest))
        paired.append(summary(name, "slots_10_12_18_attempt_1",
                              [rows[t, "1"] for t in tasks], 0, digest))
    for name, records in birds.items():
        scored = {r["slot"]: r for r in records if r["status"] in ("pass", "fail")}
        infra = sum(r["status"] == "infra" for r in records)
        if len(scored) + infra != len(records) or (name == "bird-57" and set(scored) != set(SLOTS)):
            raise ValueError("Invalid Bird pilot stratum")
        scope = "bird_draw_11x3" if name == "bird-52" else "bird_pilot_6x1"
        digest = LOCAL["trials52.csv" if name == "bird-52" else "deep-pilots.csv"]
        full.append(summary(name, scope, list(scored.values()), infra, digest))
        paired.append(summary(name, "slots_10_12_18_attempt_1",
                              [scored[s] for s in SLOTS], 0, digest))
    return {"deep-swe-scopes.csv": full, "deep-swe-matched.csv": paired}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, default=Path("bench/campaign/random20"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    outputs = compare(args.panel)
    args.output.mkdir()
    for filename, records in outputs.items():
        with (args.output / filename).open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)

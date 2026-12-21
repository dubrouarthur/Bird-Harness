"""Public FastAPI messages and adjacent POST sizes, no inference or grading.

Read only pinned public files. Keep aggregate counts. No model reasoning is
accessed, reconstructed or saved. The visible tool payloads are sized only.
"""

import argparse
import csv
import io
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ovh159 import first20, public_replay

FILE = Path(__file__).with_suffix(".csv")
FIELDS = (
    "harness",
    "attempt",
    "calls",
    "system_chars",
    "system_sections",
    "dynamic_chars",
    "user_chars",
    "common_user_chars",
    "prefix_chars",
    "suffix_chars",
    "initial_input_tokens",
    "initial_request_bytes",
    "results_20",
    "linked_results_20",
    "observation_chars_20",
    "peak_call",
    "peak_reasoning_tokens",
    "peak_input_tokens",
    "next_input_tokens",
    "request_growth_bytes",
    "results_bytes",
    "visible_text_bytes",
    "args_json_bytes",
)


def need(test):
    if not test:
        raise ValueError("unexpected public message projection")


def project(pair):
    row, src = pair
    kind, attempt = key = row["harness"], row["attempt"]
    meter_hash, trace_hash, n, passed, *_ = first20.TRIALS[key]
    need(row["sha256"] == trace_hash and row["calls"] == n and row["passed"] == passed)
    need(row["slot"] == 15 and src["provider"] == "hf-endpoint")
    need(src["task"] == "fastapi-deprecation-response-headers")
    trace = first20.fetch(lambda: public_replay.events121.a.fetch(src), trace_hash)
    system, user, *turns = json.loads(trace)["steps"]
    need(system["source"] == "system" and user["source"] == "user")
    need(len(turns) >= 21 and all(s["source"] == "agent" for s in turns[:21]))

    def meter():
        url = (
            public_replay.frozen_hub.BASE + src["trial_path"] + "agent/hlb-meter.jsonl"
        )
        with urllib.request.urlopen(url, timeout=30) as reply:
            return reply.read(2_000_000)

    lines = first20.fetch(meter, meter_hash).splitlines()
    posts = sorted(
        [
            p
            for line in lines
            if (p := json.loads(line)).get("method") == "POST" and not p.get("refused")
        ],
        key=lambda p: p["call"],
    )
    need(len(posts) == n)
    for i, post in enumerate(posts, 1):
        need(post["call"] == i and post["status"] == 200)
        need(post["req"] == {"reasoning_effort": "high"} and post["stream"] is False)
        need(post["effort_requested"] == post["effort_sent"] == "high")
        need(post["limit_set"] == "filled" and post["limit_sent"] == 393216)
    for step, post in zip(turns[:21], posts[:21], strict=True):
        metrics = step["metrics"]
        need(metrics["prompt_tokens"] == post["input"])
        need(metrics["completion_tokens"] == post["output"])
        need(0 <= post["reasoning"] <= post["output"])
    results = [r for s in turns[:20] for r in s["observation"]["results"]]
    need(all(isinstance(r["content"], str) for r in results))
    i = max(range(20), key=lambda k: posts[k]["reasoning"])
    peak, following = posts[i], posts[i + 1]
    step = turns[i]
    args = sum(
        len(
            json.dumps(
                t["arguments"], ensure_ascii=False, separators=(",", ":")
            ).encode()
        )
        for t in step["tool_calls"]
    )
    counts = {
        "harness": kind,
        "attempt": attempt,
        "calls": n,
        "system_chars": len(system["message"]),
        "system_sections": len(
            re.findall(r"^<[A-Z_]+>", system["message"], re.MULTILINE)
        ),
        "dynamic_chars": len(system.get("extra", {}).get("dynamic_context", "")),
        "user_chars": len(user["message"]),
        "initial_input_tokens": posts[0]["input"],
        "initial_request_bytes": posts[0]["req_bytes"],
        "results_20": len(results),
        "linked_results_20": sum(bool(r.get("source_call_id")) for r in results),
        "observation_chars_20": sum(len(r["content"]) for r in results),
        "peak_call": i + 1,
        "peak_reasoning_tokens": peak["reasoning"],
        "peak_input_tokens": peak["input"],
        "next_input_tokens": following["input"],
        "request_growth_bytes": following["req_bytes"] - peak["req_bytes"],
        "results_bytes": sum(
            len(r["content"].encode()) for r in step["observation"]["results"]
        ),
        "visible_text_bytes": len((step.get("message") or "").encode()),
        "args_json_bytes": args,
    }
    return user["message"], counts


def refresh(archive):
    pairs = [p for p in public_replay.sources(archive) if p[0]["slot"] == 15]
    need([(r["harness"], r["attempt"]) for r, _ in pairs] == list(first20.TRIALS))
    with ThreadPoolExecutor(3) as pool:
        trials = list(pool.map(project, pairs))
    task = next(user for user, data in trials if data["harness"] == "openhands-sdk")
    need(task)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for user, row in trials:
        need(user.count(task) == 1)
        if row["harness"] == "openhands-sdk":
            need(user == task)
        row["common_user_chars"] = len(task)
        row["prefix_chars"] = user.index(task)
        row["suffix_chars"] = len(user) - len(task) - user.index(task)
        writer.writerow(row)
    return output.getvalue().encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, help="pinned trials.csv.gz if available")
    cli.add_argument(
        "--check", action="store_true", help="compare downloads to published CSV"
    )
    opts = cli.parse_args()
    data = refresh(opts.archive)
    if opts.check:
        need(data == FILE.read_bytes())
        print("Verified 6 public trace and meter pairs, 368 POSTs.")
    else:
        sys.stdout.buffer.write(data)

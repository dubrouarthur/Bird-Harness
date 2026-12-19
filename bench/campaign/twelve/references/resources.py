"""Public Qwen4 FP8 / high reference subsets only. Never read a local Bird trial.

HLB v0.1.19 formulas, Space revision b440a1d965b6a02f991521321de96a6c56d5c76d.
The optional online step reads only the pinned index and public trial CSVs.
No messages, solutions, reward contents, identifiers or trajectories are exported.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import statistics
import urllib.request
from collections import Counter
from decimal import Decimal

if __package__:
    from .verify import EFFORT, HERE, INDEX_SHA, MODEL, TASKS, csvtext
else:
    from verify import EFFORT, HERE, INDEX_SHA, MODEL, TASKS, csvtext

BUCKET = "https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
INDEX = "releases/v0.1.19/20261218T151346Z/index.json"
BENCH = "terminal-bench-2.1"
PANEL = (("original_6", TASKS[:6]), ("additional_6", TASKS[6:]), ("all_12", TASKS))
# HLB hlb/data/models.json:2233-2240, prices for 1M tokens in USD
# expressed as micro-USD per million, i.e. pico-USD per token.
INPUT, CACHED, OUTPUT = 18743, 3749, 62476
UNIT = 10**12
METRICS_SHA = "270ae142cd1c88066b6914f97d0ea444f94b9bcfd909198a86ca81fc377947a3"
TOTALS = ("passes", "infra_excluded", "input_tokens", "cached_tokens", "output_tokens",
          "calls", "agent_ms", "model_ms", "scored_cost_picousd")


def rows(file):
    with (HERE / file).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def price(prompt, cached, generated):
    # hlb/scoring.py:431-437 caps cached at prompt, and counts output only once.
    cache = min(prompt, cached)
    return (prompt - cache) * INPUT + cache * CACHED + generated * OUTPUT


def fetch(url, digest, size):
    if not url.startswith(BUCKET) or not (url == BUCKET + INDEX or url.endswith("/trials.csv")):
        raise ValueError("Non-score request")
    with urllib.request.urlopen(url, timeout=40) as reply:
        raw = reply.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Reference content changed")
    return raw


def metric(row):
    # The published metered cost is rounded to six decimal places. Compute
    # at full precision before aggregating, just as the reference scorer does.
    prompt, cached, output, calls = (int(row[k]) for k in ("input_tokens", "cached_tokens", "output_tokens", "calls"))
    if min(prompt, cached, output, calls) < 0 or int(row["tokens"]) != prompt + output:
        raise ValueError("Invalid reference token or call fields")
    time = [Decimal(row[k] or "0") * 1000 for k in ("agent_s", "model_s")]
    if any(not t.is_finite() or t < 0 or t != int(t) for t in time):
        raise ValueError("Missing or malformed time")
    cost = price(prompt, cached, output)
    published = Decimal(row["cost_usd"])
    if not published.is_finite() or abs(published * UNIT - cost) > 500000:
        raise ValueError("Metered cost differs beyond half a microdollar")
    return (int(row["verdict"] == "pass"), 0, prompt, cached, output, calls, int(time[0]), int(time[1]), cost)


def online():
    files = rows("sources.csv")
    if len(files) != 26 or files[0]["url"] != BUCKET + INDEX or files[0]["sha256"] != INDEX_SHA:
        raise ValueError("Unexpected release index")
    index = json.loads(fetch(BUCKET + INDEX, INDEX_SHA, int(files[0]["bytes"])))
    cells = {c["harness"]: c for c in index["cells"] if (c["model"], c["effort"], c["benchmark"]) == (MODEL, EFFORT, BENCH)}
    expected = []
    for c in cells.values():
        path = c["path"] + "trials.csv"
        meta = index["files"][path]
        expected.append((BUCKET + path, meta["sha256"], meta["bytes"]))
    if (len(cells) != 25 or sorted(expected) != [(f["url"], f["sha256"], int(f["bytes"])) for f in files[1:]]
            or sum(size for _, _, size in expected) > 7_000_000):
        raise ValueError("Unexpected reference sources")
    records = [("harness", "task", *TOTALS)]
    for name in sorted(cells):
        path = cells[name]["path"] + "trials.csv"
        meta = index["files"][path]
        raw = fetch(BUCKET + path, meta["sha256"], meta["bytes"])
        trials = {t: {} for t in TASKS}
        extra = Counter()
        for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
            if (row["harness"], row["benchmark"], row["model"], row["effort"]) != (name, BENCH, MODEL, EFFORT):
                raise ValueError("Wrong scoring cell")
            task, attempt = row["task"], row["attempt"]
            if task not in trials:
                continue
            if row["verdict"] == "infra-excluded" and not attempt:
                extra[task] += 1
                continue
            if (row["verdict"] not in ("pass", "fail") or attempt not in ("1", "2", "3")
                    or attempt in trials[task]):
                raise ValueError("Duplicate or unknown verdict")
            trials[task][attempt] = metric(row)
        for task, by_attempt in trials.items():
            if len(by_attempt) != 3:
                raise ValueError("Incomplete panel")
            sums = [sum(col) for col in zip(*by_attempt.values(), strict=True)]
            sums[1] = extra[task]
            records.append((name, task, *sums))
    return csvtext(records)


def verified(payload):
    if hashlib.sha256(payload.encode()).hexdigest() != METRICS_SHA:
        raise ValueError("Reference aggregate digest changed")
    counts = {r["harness"]: r for r in rows("counts.csv")}
    data = {}
    for row in csv.DictReader(io.StringIO(payload)):
        key = (row["harness"], row["task"])
        values = {k: int(row[k]) for k in TOTALS}
        if key in data or min(values.values()) < 0 or values["passes"] != int(counts[key[0]][key[1]]):
            raise ValueError("Duplicate record or disagreement with pass counts")
        if price(values["input_tokens"], values["cached_tokens"], values["output_tokens"]) != values["scored_cost_picousd"]:
            raise ValueError("Inconsistent aggregated token cost")
        data[key] = values
    if len(counts) != 25 or set(data) != {(h, t) for h in counts for t in TASKS}:
        raise ValueError("Missing or repeated names")
    return data


def aggregate(data, harness, tasks):
    # Three scored trials per task, with no infrastructure failures in any
    # per-trial or per-pass denominator. Retain the excluded trial count separately.
    blocks = [data[harness, t] for t in tasks]
    v = {field: sum(b[field] for b in blocks) for field in TOTALS}
    n = 3 * len(tasks)
    passed = v["passes"]
    cost = Decimal(v["scored_cost_picousd"]) / UNIT
    return {
        "scored": n, "passes": passed, "rate": Decimal(passed) / n,
        "infra_excluded": v["infra_excluded"],
        "scored_usd": cost, "usd_per_trial": cost / n, "usd_per_pass": cost / passed,
        "agent_s_per_trial": Decimal(v["agent_ms"]) / (1000*n),
        "model_s_per_trial": Decimal(v["model_ms"]) / (1000*n),
        "calls_per_trial": Decimal(v["calls"]) / n,
        "tokens_per_trial": Decimal(v["input_tokens"] + v["output_tokens"]) / n,
        "input_per_trial": Decimal(v["input_tokens"]) / n,
        "cached_input_per_trial": Decimal(v["cached_tokens"]) / n,
        "output_per_trial": Decimal(v["output_tokens"]) / n,
        "pass_all3": Decimal(sum(b["passes"] == 3 for b in blocks)) / len(tasks),
        "pass_any3": Decimal(sum(b["passes"] >= 1 for b in blocks)) / len(tasks),
    }


def render(values):
    return [f"{v:.12f}" if isinstance(v, Decimal) else v for v in values]


def report(data):
    profiles, medians = [], []
    names = sorted({h for h, _ in data})
    for panel, tasks in PANEL:
        entries = {h: aggregate(data, h, tasks) for h in names}
        # HLB default 70/30 weights, relative only to the same 25 references
        # on this subset. This is not a leaderboard rank.
        best = max(v["rate"] for v in entries.values())
        cheap = min(v["usd_per_trial"] for v in entries.values())
        for v in entries.values():
            v["subset_70_30"] = 70 * v["rate"] / best + 30 * cheap / v["usd_per_trial"]
        columns = list(entries[names[0]])
        if not profiles:
            profiles.append(("panel", "harness", *columns))
            medians.append(("panel", "harnesses", *columns))
        for h in names:
            profiles.append((panel, h, *render(entries[h].values())))
        middle = [statistics.median(v[k] for v in entries.values()) for k in columns]
        medians.append((panel, len(entries), *render(middle)))
    return {"profiles.csv": csvtext(profiles), "medians.csv": csvtext(medians)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Verify the pinned public index and 25 CSVs")
    parser.add_argument("--write", action="store_true", help="Regenerate aggregates")
    args = parser.parse_args()
    task_file = HERE / "task_metrics.csv"
    payload = online() if args.online else task_file.read_text(encoding="utf-8")
    outputs = {"task_metrics.csv": payload, **report(verified(payload))}
    for name, body in outputs.items():
        dest = HERE / name
        if args.write:
            dest.write_text(body, encoding="utf-8", newline="\n")
        elif dest.read_bytes() != body.encode():
            raise ValueError(f"{name} needs regeneration")
    print(outputs["medians.csv"], end="")


if __name__ == "__main__":
    main()

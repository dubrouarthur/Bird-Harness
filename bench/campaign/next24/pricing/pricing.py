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
from pathlib import Path

HERE = Path(__file__).resolve().parent
INDEX_SHA = "0e4bd31e5082709927fb2dcdc908fb1487aba0fe05b5179262ca09a04ad478b8"
EFFORT = "high"
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
TB, SWE = "terminal-bench-2.1", "deep-swe"
PANELS = ("terminal_12", "deep_swe_12", "combined_24")
TASKS_SHA = "efe44f738c0f28e0ff0498f0e173875040a20e795e0a16356d19c6e95f5e2aaf"
VERDICTS_SHA = "0fb06cb51f031a9ff7a2d77cba40a50f0b0514da1a7e6f6cd9607b827a9a45d0"


def csvtext(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


BUCKET = "https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
INDEX = "releases/v0.1.19/20261218T151346Z/index.json"
# HLB hlb/data/models.json:2233-2240, prices for 1M tokens in USD
# expressed as micro-USD per million, i.e. pico-USD per token.
INPUT, CACHED, OUTPUT = 18743, 3749, 62476
UNIT = 10**12
METRICS_SHA = "45cd77b27a55cfb8b0eb176ab63955e026791e6dcf0e651455a5fd17634d4ca2"
SOURCES_SHA = "ce67f19c367bc078673d7833f4029ca81bd5b63839fa97777ce5056d27ee2702"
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
    if min(prompt, cached, output, calls) < 0 or cached > prompt or int(row["tokens"]) != prompt + output:
        raise ValueError("Invalid reference token or call fields")
    time = [Decimal(row[k] or "0") * 1000 for k in ("agent_s", "model_s")]
    if any(not t.is_finite() or t < 0 or t != int(t) for t in time):
        raise ValueError("Missing or malformed time")
    cost = price(prompt, cached, output)
    published = Decimal(row["cost_usd"])
    if not published.is_finite() or abs(published * UNIT - cost) > 500000:
        raise ValueError("Metered cost differs beyond half a microdollar")
    return (int(row["verdict"] == "pass"), 0, prompt, cached, output, calls, int(time[0]), int(time[1]), cost)



def panel():
    for name, digest in (("panel.csv", TASKS_SHA), ("verdict_counts.csv", VERDICTS_SHA)):
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected {name} revision")
    groups = {b: [x["task"] for x in rows("panel.csv") if x["benchmark"] == b] for b in (TB, SWE)}
    actual = groups[TB] + groups[SWE]
    if len(set(actual)) != 24 or len(groups[TB]) != 12 or actual != [x["task"] for x in rows("verdict_counts.csv")]:
        raise ValueError("Unexpected panel size or order")
    return groups


def online():
    groups = panel()
    index = json.loads(fetch(BUCKET + INDEX, INDEX_SHA, 964948))
    sources = [("url", "sha256", "bytes"), (BUCKET + INDEX, INDEX_SHA, 964948)]
    records = [("benchmark", "harness", "task", *TOTALS)]
    for bench, tasks in groups.items():
        cells = {c["harness"]: c for c in index["cells"] if (c["model"], c["effort"], c["benchmark"]) == (MODEL, EFFORT, bench)}
        if len(cells) != 25:
            raise ValueError("Expected 25 public cells")
        for name in sorted(cells):
            path = cells[name]["path"] + "trials.csv"
            meta = index["files"][path]
            if not 0 < meta["bytes"] < 500_000:
                raise ValueError("Unexpected file size")
            sources.append((BUCKET + path, meta["sha256"], meta["bytes"]))
            raw = fetch(*sources[-1])
            trials = {t: {} for t in tasks}
            extra = Counter()
            for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
                if (row["harness"], row["benchmark"], row["model"], row["effort"]) != (name, bench, MODEL, EFFORT):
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
                records.append((bench, name, task, *sums))
    return csvtext(records), csvtext(sources)


def verify(payload, sources):
    for body, digest in ((payload, METRICS_SHA), (sources, SOURCES_SHA)):
        if hashlib.sha256(body.encode()).hexdigest() != digest:
            raise ValueError("Frozen aggregate hash mismatch")
    groups = panel()
    official = {r["task"]: r for r in rows("verdict_counts.csv")}
    names = set(next(iter(official.values()))) - {"benchmark", "task"}
    expected = {(h, t) for h in names for t in groups[TB] + groups[SWE]}
    data = {}
    for row in csv.DictReader(io.StringIO(payload)):
        key = (row["harness"], row["task"])
        values = {k: int(row[k]) for k in TOTALS}
        if (key in data or key not in expected or min(values.values()) < 0
                or values["passes"] != int(official[key[1]][key[0]])
                or official[key[1]]["benchmark"] != row["benchmark"]):
            raise ValueError("Unexpected record or verdict")
        if price(values["input_tokens"], values["cached_tokens"], values["output_tokens"]) != values["scored_cost_picousd"]:
            raise ValueError("Inconsistent aggregated cost")
        data[key] = values
    if len(names) != 25 or expected != set(data):
        raise ValueError("Missing or repeated names")
    return data


def aggregate(data, name, tasks):
    blocks = [data[name, t] for t in tasks]
    v = {field: sum(b[field] for b in blocks) for field in TOTALS}
    n = 3 * len(tasks)
    passed = v["passes"]
    cost = Decimal(v["scored_cost_picousd"]) / UNIT
    # Counterfactuals at fixed public token counts. Neither estimates future Bird usage.
    floor = Decimal("0.30") * v["output_tokens"] / 1_000_000
    full = floor + Decimal("0.040") * v["input_tokens"] / 1_000_000
    # Pearl prices reported at the start of series 33. Preserve every reference
    # harness's own cached token count and charge all remaining input at full price.
    cached = v["cached_tokens"]
    if cached > v["input_tokens"]:
        raise ValueError("Check per-attempt cached input counts")
    cache_mix = full - (Decimal("0.040") - Decimal("0.003")) * cached / 1_000_000
    if not floor <= cache_mix <= full:
        raise ValueError("Invalid cached-input scenario")
    return {
        "scored": n, "passes": passed, "rate": Decimal(passed) / n,
        "infra_excluded": v["infra_excluded"],
        "input_tokens": v["input_tokens"], "cached_tokens": v["cached_tokens"],
        "output_tokens": v["output_tokens"], "calls": v["calls"],
        "hlb_scored_usd": cost, "hlb_usd_per_trial": cost / n,
        "hlb_usd_per_pass": cost / passed if passed else None,
        "pearl_output_only_usd": floor, "pearl_reference_cache_usd": cache_mix, "pearl_no_cache_usd": full,
        "agent_s_per_trial": Decimal(v["agent_ms"]) / (1000*n),
        "model_s_per_trial": Decimal(v["model_ms"]) / (1000*n),
        "pass_all3": Decimal(sum(b["passes"] == 3 for b in blocks)) / len(tasks),
        "pass_any3": Decimal(sum(b["passes"] >= 1 for b in blocks)) / len(tasks),
    }


def render(values):
    return [f"{v:.12f}" if isinstance(v, Decimal) else v for v in values]


def report(data):
    groups = panel()
    profiles, stats = [], []
    names = sorted({h for h, _ in data})
    for key, tasks in zip(PANELS, (groups[TB], groups[SWE], groups[TB] + groups[SWE]), strict=True):
        entries = {h: aggregate(data, h, tasks) for h in names}
        columns = list(entries[names[0]])
        if not profiles:
            profiles.append(("panel", "harness", *columns))
            stats.append(("panel", "statistic", *columns))
        for h in names:
            profiles.append((key, h, *render(entries[h].values())))
        # Compute summaries after combining each harness's 36+36 trials,
        # since a sum of marginal medians is not the median of paired totals.
        for tag, fn in (("min", min), ("median", statistics.median), ("max", max)):
            values = [fn(v[k] for v in entries.values() if v[k] is not None) for k in columns]
            stats.append((key, tag, *render(values)))
    return {"profiles.csv": csvtext(profiles), "summary.csv": csvtext(stats)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="Verify public index and 50 public score tables")
    parser.add_argument("--write", action="store_true", help="Regenerate verified data")
    args = parser.parse_args()
    if args.online:
        payload, sources = online()
    else:
        payload = (HERE / "task_metrics.csv").read_text(encoding="utf-8")
        sources = (HERE / "sources.csv").read_text(encoding="utf-8")
    outputs = {"task_metrics.csv": payload, "sources.csv": sources, **report(verify(payload, sources))}
    for name, body in outputs.items():
        dest = HERE / name
        if args.write:
            dest.write_text(body, encoding="utf-8", newline="\n")
        elif dest.read_bytes() != body.encode():
            raise ValueError(f"{name} needs regeneration")
    print(outputs["summary.csv"], end="")


if __name__ == "__main__":
    main()

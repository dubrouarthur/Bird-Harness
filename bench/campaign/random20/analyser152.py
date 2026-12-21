"""Reconcile public Hub trial metadata by identity, without accessing task contents.

Offline by default. --refresh compares two public dated snapshots against
the Space. No raw trajectory, verifier output, prompt or action is fetched.
"""

import argparse
import csv
import gzip
import io
import json
import urllib.parse
import urllib.request
from collections import Counter
from decimal import Decimal
from statistics import mean

from random20 import frozen_hub as hub
from random20 import paired88 as p
from random20 import study121

LATEST = "releases/v0.1.20/20261221T145718Z/trials.csv.gz"
NEW_SHA = "52cd11ab8a83f097ceb30f611eb7bf36f577bc2d538aed288065d9b072a6e32d"
OH = "openhands-sdk"
GAP = {4, 9, 10, 14, 17, 18}
FIELDS = (
    "board_harness",
    "benchmark",
    "task",
    "trial_run",
    "run_id",
    "trial",
    "outcome",
    "n_calls",
    "harness_version",
    "reused_from",
)
STAGE = f"stage='full' AND model='{hub.MODEL}' AND effort='high'"


def query(sql):
    params = urllib.parse.urlencode({"sql": sql, "max_rows": 20000})
    url = "https://harness-hub-traj-analyser.hf.space/api/sql?" + params
    with urllib.request.urlopen(url, timeout=60) as stream:
        data = json.loads(stream.read(12_000_001))
    p.require(data["truncated"] is False, "incomplete Space response")
    return [dict(zip(data["columns"], row, strict=True)) for row in data["rows"]]


def metadata():
    # Preserve the full run identity of copies explicitly carried over
    # from smoke by the leaderboard. Never pair on name or cost alone.
    rows = query(
        f"SELECT {','.join(FIELDS)} FROM trials WHERE {STAGE} "
        "AND NOT superseded AND outcome IN ('pass','fail') "
        "AND (reused_from IS NULL OR reused_from LIKE '%-smoke-%')"
    )
    p.require(all(tuple(r) == FIELDS for r in rows), "Space schema")
    return rows


def key(r):
    return (
        r.get("board_harness", r.get("harness")),
        r["benchmark"],
        r["run_id"],
        r["trial"],
    )


def index(rows):
    seen = {}
    for r in rows:
        k = key(r)
        p.require(k not in seen, "duplicate public trial")
        seen[k] = r
    return seen


def trials(path, digest):
    data = hub.read_public(path, digest, 15_000_000)
    with gzip.open(io.BytesIO(data), "rt", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            if row["model"] == hub.MODEL and row["effort"] == "high":
                if not row["attempt"] and row["verdict"] == "infra-excluded":
                    continue
                p.require(
                    row["attempt"] in ("1", "2", "3")
                    and row["verdict"] in ("pass", "fail")
                    and row["provider"] == "hf-endpoint",
                    "unscored or wrong route",
                )
                yield row


def reconcile(a, b, space):
    p.require(key(a) == key(b) == key(space), "wrong identity")
    # Only this field has changed meaning in the newer release.
    p.require(
        {k: v for k, v in a.items() if k != "cost_usd"}
        == {k: v for k, v in b.items() if k not in ("cost_usd", "cost_known")},
        "snapshot drift",
    )
    p.require(
        (b["cost_known"] == "yes" and b["cost_usd"] == a["cost_usd"] != "")
        or (
            b["cost_known"] == "no"
            and b["cost_usd"] == ""
            and Decimal(a["cost_usd"]) == 0
        ),
        "unexpected cost change",
    )
    p.require(
        space["task"] == a["task"]
        and space["harness_version"] == a["harness_version"]
        and space["outcome"] == a["verdict"]
        and space["reused_from"] == (a["reused_from"] or None)
        and space["trial_run"] == (a["reused_from"] or a["run_id"]),
        "Space disagreement",
    )
    calls = int(a["calls"]) if a["calls"] else None
    p.require(space["n_calls"] == calls, "call meter mismatch")


def refresh():
    old = index(trials(hub.ARCHIVE, hub.DIGEST))
    new = index(trials(LATEST, NEW_SHA))
    p.require(old.keys() == new.keys() and len(new) == 14625, "snapshot roster")
    live = index(metadata())
    p.require(new.keys() <= live.keys(), "missing public trials")
    plan = {
        (r["benchmark"], r["task"], r["attempt"]): slot for slot, r in p.PLAN.items()
    }
    expected = {(h, i) for h in p.REFERENCE for i in p.PLAN}
    seen = set()
    stats = Counter()
    for k, r in new.items():
        reconcile(old[k], r, live[k])
        stats["verified"] += 1
        stats["carried"] += bool(r["reused_from"])
        stats["unknown_cost"] += r["cost_known"] == "no"
        stats["unknown_calls"] += not r["calls"]
        slot = plan.get((r["benchmark"], r["task"], r["attempt"]))
        if slot is None:
            continue
        h = r["harness"]
        p.require(
            (h, slot) in expected and (h, slot) not in seen, "unexpected panel trial"
        )
        p.require(
            r["cost_known"] == "yes"
            and r["calls"]
            and (int(r["calls"]), Decimal(r["cost_usd"])) == p.PUBLIC_METERS[h][slot]
            and int(r["verdict"] == "pass") == p.REFERENCE[h][slot],
            "panel mismatch",
        )
        seen.add((h, slot))
        stats["panel_carried"] += bool(r["reused_from"])
    p.require(seen == expected, "missing panel trial")
    stats["panel"] = len(seen)
    stats["outside_join"] = len(live.keys() - new.keys())
    print("Frozen", dict(stats))
    print(
        "Live, separate",
        query(
            f"SELECT count(*) AS n, count(distinct (benchmark,task)) AS tasks FROM scored WHERE {STAGE}"
        ),
    )


def describe(rows):
    selected = [r for r in rows if study121.after(r) and study121.local(r)]
    pairs = study121.contrast(selected, lambda r: r["suite_actions"])
    if not pairs:
        return len(selected), sum(1 - r["passed"] for r in selected), 0, None, None
    return (
        len(selected),
        sum(1 - r["passed"] for r in selected),
        len(pairs),
        *map(mean, zip(*pairs.values())),
    )


def report():
    bird = p.experiments()[139]
    matched = {
        i
        for i, r in bird.items()
        if i <= 20
        and r["benchmark"] == "deep-swe"
        and not r["reward"]
        and p.REFERENCE[OH][i]
    }
    p.require(matched == GAP, "H139 selection changed")
    print(
        "H139 first",
        sum(bird[i]["calls"] for i in matched),
        "OpenHands first",
        sum(p.PUBLIC_METERS[OH][i][0] for i in matched),
    )
    rows = study121.load()
    study121.enrich(rows)
    ds = [r for r in rows if p.PLAN[r["slot"]]["benchmark"] == "deep-swe"]
    p.require(len(ds) == 396, "DeepSWE traces")
    for label, part in [
        ("H139 gaps", [r for r in ds if r["slot"] in GAP]),
        ("other", [r for r in ds if r["slot"] not in GAP]),
        ("all", ds),
    ]:
        print(
            label, "selected, rejected, pairs, suite actions win/loss", describe(part)
        )
        oh = [r for r in part if r["harness"] == OH]
        print(
            "OpenHands attempts, linked, repeated, repeated output",
            len(oh),
            *(
                sum(r[f] for r in oh)
                for f in ("linked_outputs", "repeats", "repeat_result")
            ),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    if parser.parse_args().refresh:
        refresh()
    report()

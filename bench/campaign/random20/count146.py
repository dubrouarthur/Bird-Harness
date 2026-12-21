"""Decompose six disagreements without mixing model requests with tool turns.

Run at the repo root with PYTHONPATH=bench:bench/campaign. No model or network.
"""

import hashlib
import json
from collections import Counter
from decimal import Decimal

from random20 import collect139, phase134, study121
from random20 import paired88 as p

CONTROL_PIN = "ac7cef8742c8912504df189999867851ac375b7cc7cb2ce5c97cbd32c195ee2c"
H139_PIN = "e2d455a453f03f9a69c43c58e11de276ae8b4f4762fb9adc83ddca6992eb93b7"
PEER = "openhands-sdk"
MATCHED = tuple(sorted(phase134.SLOTS - {3}))
LOST = (4, 9, 10, 14, 17, 18)


def load():
    arm = p.experiments()[139]
    panel = [arm[s] for s in MATCHED]
    controls = [
        r
        for r in p.pinned("controls79.csv", CONTROL_PIN)
        if r["harness"] == PEER and int(r["slot"]) in MATCHED
    ]
    peer = [
        r
        for r in study121.load()
        if r["harness"] == PEER and r["attempt"] == 1 and r["slot"] in MATCHED
    ]
    return panel, controls, peer


def unique(rows):
    index = {int(r["slot"]): r for r in rows}
    p.require(
        len(index) == len(rows) == 10 and tuple(sorted(index)) == MATCHED, "first panel"
    )
    return index


def pairs(panel, controls, peer):
    bird, reference, events = map(unique, (panel, controls, peer))
    body = json.dumps([bird[s] for s in MATCHED], sort_keys=True, separators=(",", ":"))
    p.require(
        hashlib.sha256(body.encode()).hexdigest() == H139_PIN, "changed H139 panel"
    )
    schedule = {s: job for job, ids in collect139.JOBS.values() for s in ids}
    rows = {}
    for s in MATCHED:
        a, c, r = bird[s], reference[s], events[s]
        p.require(
            a["slot"] == s
            and a["v"] == 139
            and a["revision"] == collect139.REVISION
            and a["profile_job"] == schedule[s]
            and a["task"] == p.PLAN[s]["task"]
            and a["attempt"] == p.PLAN[s]["attempt"] == "1"
            and a["benchmark"] == p.PLAN[s]["benchmark"] == "deep-swe"
            and a["local_loopback"] is True
            and a["host_pin_expanded"] is (s == 12)
            and a["calls"] == a["usage_with_reasoning_count"] > 0,
            "Bird profile",
        )
        p.require(
            c["harness"] == r["harness"] == PEER
            and r["attempt"] == 1
            and c["verdict"] in ("pass", "fail")
            and r["passed"] == int(c["verdict"] == "pass") == p.REFERENCE[PEER][s]
            and int(c["calls"]) == r["calls"] >= r["turns"] > 0
            and r["actions"] >= r["turns"] + r["groups"],
            "public meter",
        )
        before, during, after = phase134.phase(
            a["first_write_request"], a["last_write_ok"], a["calls"]
        )
        pre, mid, post = phase134.phase(r["first_edit"], r["last_edit"], r["turns"])
        counts, t = a["counters"], a["tools"]
        p.require(0 <= counts["native_new_rows"] <= counts["native_rows"], "row counts")
        p.require(counts["stale_checks"] <= counts["open_checks"], "check counts")
        rows[s] = {
            "bird_solved": a["reward"],
            "peer_solved": r["passed"],
            "bird": a["calls"],
            "peer": r["calls"],
            "gap": a["calls"] - r["calls"],
            "bird_before": before,
            "bird_during": during,
            "bird_after": after,
            "peer_turns": r["turns"],
            "peer_before": pre,
            "peer_during": mid,
            "peer_after": post,
            "peer_unlocated": r["calls"] - r["turns"],
            "peer_actions": r["actions"],
            "peer_groups": r["groups"],
            "peer_edits": r["edits"],
            "peer_suites": r["suites"],
            "peer_filtered": r["filtered"],
            "native_reads": t["project_read"],
            "native_rows": counts["native_rows"],
            "seen_rows": counts["native_rows"] - counts["native_new_rows"],
            "commands": t["project_run"],
            "read_markers": t["looks_read"],
            "same_request_output": t.get("same_output_same_request", 0),
            "mixed_rejected": t.get("invalid_mixed_actions", 0),
            "saved": t["write_ok"],
            "test_commands": t["looks_test"],
            "piped": t["test_with_pipe"],
            "test_repeats": t.get("repeat_test_scope", 0),
            "after_revision": t.get("repeat_after_revision", 0),
            "stale": counts["stale_checks"],
            "open_checks": counts["open_checks"],
            "refused": counts["runs_refused"],
            "malformed": counts["malformed_calls"],
            "bird_nano": a["nano"],
            "peer_nano": int(Decimal(c["cost_usd"]) * 10**9),
        }
    p.require(
        tuple(s for s, r in rows.items() if not r["bird_solved"] and r["peer_solved"])
        == LOST,
        "discordance set",
    )
    return rows


def totals(rows, ids):
    p.require(len(ids) == len(set(ids)) and set(ids) <= rows.keys(), "subset")
    out = Counter()
    for s in ids:
        out.update(rows[s])
    return dict(out)


if __name__ == "__main__":
    table = pairs(*load())
    print(
        json.dumps(
            {
                "slots": table,
                "six": totals(table, LOST),
                "both_solved": totals(
                    table,
                    [
                        s
                        for s, r in table.items()
                        if r["bird_solved"] and r["peer_solved"]
                    ],
                ),
                "ten": totals(table, MATCHED),
            },
            indent=2,
        )
    )

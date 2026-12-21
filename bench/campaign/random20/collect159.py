"""Offline first attempts for H159 on DeepSWE 1.1 only.

From bench/campaign run python -m random20.collect159 DIR --manifest RUN
[--prior PRIOR]. RUN contains revision, jobs and command_sha256. Both maps
use aliases 33d and 33f. Pin SHA256 of the exact UTF-8 command[2] at launch.
Supply DIR/33d.json and/or DIR/33f.json with profile_job, command_sha256
independently read back from the job, and lines (ordered, filtered host
records only). Never include credentials, actions, outputs or exceptions.
Preserve profile159, pinned, controller159, meter, finished, patch, postgrade and verdict.
An optional incident159 record is the sanitized terminal meter from host126.

PRIOR is a separate array of previously accepted H159 receipts. Stdout
contains just new grades, stderr the combined audit. Missing profiles and
incomplete trials never acquire a reward. No dispatch, retries, network,
credentials, persistent writes or changes to receipts89.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from random20 import collect139 as base
from random20 import collect147
from random20.collect139 import need

VERSION = 159
GROUPS = {alias: base.JOBS[alias][1] for alias in ("33d", "33f")}
SLOTS = frozenset(i for slots in GROUPS.values() for i in slots)
TELEMETRY = collect147.TELEMETRY | frozenset(
    [
        "core159",
        "turn_repeat",
        "turn_cycle",
        "turn_errors",
        "turn_delivery",
        "turn_failure",
        "turn_verify",
        "turn_repair",
        "turn_stalled",
        "turn_unchanged",
        "turn_declined",
        "turn_blocked",
        "turn_observed",
        "turn_reviews",
        "turn_cut",
        "turn_rejected",
        "repeat_risk_notice",
        "revised_check_recovery",
        "stop_command_failure",
        "stop_tool_failure",
        "stop_read_batch_failure",
        "behavior_sent",
        "behavior_stale_sent",
        "behavior_block_failure",
        "behavior_block_baseline",
        "behavior_block_current",
        "behavior_block_stale",
        "demonstration_hint",
        "gap_evidence",
        "gap_save",
        "gap_office",
        "gap_git",
        "gap_test",
        "gap_text",
        "gap_branch",
        "gap_save_refused",
    ]
)
KINDS = {
    "controller159",
    "pinned",
    "meter",
    "finished",
    "patch",
    "postgrade",
    "verdict",
    "incident159",
}


def _hex(value, length):
    return (
        type(value) is str and len(value) == length and re.fullmatch("[0-9a-f]+", value)
    )


def campaign(manifest):
    need(
        type(manifest) is dict
        and set(manifest) == {"revision", "jobs", "command_sha256"},
        "manifest fields",
    )
    rev = manifest["revision"]
    need(
        _hex(rev, 40)
        and base.ledger.PILOTS.get(VERSION, rev) == rev
        and all(v == VERSION or sha != rev for v, sha in base.ledger.PILOTS.items()),
        "revision",
    )
    for name, size in (("jobs", 24), ("command_sha256", 64)):
        values = manifest[name]
        need(
            type(values) is dict
            and values.keys() == GROUPS.keys()
            and all(_hex(x, size) for x in values.values())
            and len(set(values.values())) == len(GROUPS),
            "job identity or command",
        )
    jobs = manifest["jobs"]
    old = base.parse((base.ledger.HERE / "run147.json").read_bytes())
    used = set(old["jobs"].values()) | {j for j, _ in base.JOBS.values()}
    used.update(r.get("profile_job") for r in _history() if r["v"] != VERSION)
    need(used.isdisjoint(jobs.values()), "historic job")
    need(
        SLOTS
        == {
            i
            for i, p in base.ledger.PLAN.items()
            if p["benchmark"] == "deep-swe" and p["attempt"] == "1"
        },
        "schedule",
    )
    return base.Campaign(
        VERSION,
        rev,
        {k: (jobs[k], v) for k, v in GROUPS.items()},
        TELEMETRY,
        ("provider_401", "unexpected_stop"),
    )


def _history():
    return base.parse((base.ledger.HERE / "receipts89.json").read_bytes())


def _trials(record, alias, digest, config):
    job, allowed = config.jobs[alias]
    need(
        type(record) is dict
        and set(record) == {"profile_job", "command_sha256", "lines"}
        and record["profile_job"] == job
        and record["command_sha256"] == digest
        and type(record["lines"]) is list,
        "job binding",
    )
    # Prefixes, gaps and truncated tails are allowed. Reordering and replays are not.
    batches = {}
    position = -1
    for line in record["lines"]:
        need(type(line) is str and "\n" not in line and "\r" not in line, "line")
        kind, sep, body = line.partition(" ")
        need(sep and body, "empty event")
        if kind == "profile159":
            header = base.parse(body)
            need(type(header) is dict, "profile shape")
            slot = base.number(header.get("slot"))
            need(slot in allowed and allowed.index(slot) > position, "slot or order")
            need(
                base.canonical(header)
                == base.canonical(base.profile(slot, campaign=config)),
                "foreign profile",
            )
            position = allowed.index(slot)
            batches[slot] = []
            continue
        need(position >= 0 and kind in KINDS, "missing profile or unexpected record")
        slot = allowed[position]
        if kind == "controller159":
            need(
                batches[slot] == [("pinned", f"{slot} True")]
                and body == f"{slot} True",
                "unverified controller",
            )
        elif kind not in ("pinned", "incident159"):
            need(
                ("controller159", f"{slot} True") in batches[slot], "missing controller"
            )
        if kind in ("finished", "verdict", "postgrade"):
            obj = base.parse(body.partition(" ")[2] if kind == "postgrade" else body)
            need(type(obj) is dict, "record shape")
            for k, expected in (
                ("slot", slot),
                ("v", VERSION),
                ("revision", config.revision),
                ("profile_job", job),
            ):
                need(
                    k not in obj or base.canonical(obj[k]) == base.canonical(expected),
                    "conflicting record identity",
                )
        batches[slot].append((kind, body))
    for slot, events in batches.items():
        yield base.trial(
            job, slot, [e for e in events if e[0] != "controller159"], campaign=config
        )


def _validate(row, config, totals):
    """Recheck saved grades too. The header and receipt are not interchangeable."""
    need(type(row) is dict, "receipt shape")
    slot = base.number(row.get("slot"))
    need(slot in SLOTS, "not DeepSWE")
    job = next(j for j, slots in config.jobs.values() if slot in slots)
    need(
        (row.get("f2p_total"), row.get("p2p_total")) == totals[slot],
        "changed test suite",
    )
    # The canonical receipt excludes raw host payloads and untrusted text.
    checked = base.receipt(job, slot, row, None, campaign=config)
    if "postgrade_classes" in row:
        classes = row["postgrade_classes"]
        missing = sum(totals[slot]) - checked["f2p_passed"] - checked["p2p_passed"]
        need(
            type(classes) is dict
            and set(classes) <= base.CLASS
            and sum(base.counts(classes, base.CLASS).values()) == missing,
            "postgrade mismatch",
        )
        checked["postgrade_classes"] = classes
    need(
        base.canonical(row) == base.canonical(checked),
        "noncanonical receipt or identity",
    )
    counts = row.get("counters", {})
    need(
        counts.get("core159") == 1 or (not counts and row.get("stop") == "time"),
        "controller counters",
    )
    need(
        sum(v for k, v in counts.items() if k.startswith("refused_"))
        == counts.get("runs_refused", 0),
        "refusal breakdown",
    )
    return slot


def collect(inputs, prior, manifest):
    config = campaign(manifest)
    need(type(inputs) is dict and inputs.keys() <= GROUPS.keys(), "unknown job")
    need(type(prior) is list, "prior H159 receipts")
    # H119 has a verified denominator for all eleven slots, including slot 3
    # where the H147 host recorded an incident instead of a grade.
    totals = {
        r["slot"]: (r["f2p_total"], r["p2p_total"])
        for r in _history()
        if r["v"] == 119
        and r["slot"] in SLOTS
        and r["revision"] == base.ledger.PILOTS[119]
    }
    need(totals.keys() == SLOTS, "reference coverage")
    known, pending, delta = {}, {}, {}
    for row in prior:
        slot = _validate(row, config, totals)
        need(slot not in known, "repeated prior")
        known[slot] = row
    for alias, record in inputs.items():
        for row, partial in _trials(
            record, alias, manifest["command_sha256"][alias], config
        ):
            if row is None:
                slot = partial["slot"]
                if slot in known:
                    need(
                        partial["source"] not in ("incident", "pin_failed")
                        and all(
                            partial.get(k, 0) <= known[slot][k]
                            for k in ("calls", "nano")
                        ),
                        "conflicting partial",
                    )
                else:
                    pending[slot] = partial
                continue
            slot = _validate(row, config, totals)
            if slot in known:
                need(
                    base.canonical(known[slot]) == base.canonical(row), "grade conflict"
                )
            else:
                delta[slot] = row
    graded = {**known, **delta}
    observed = {**graded, **pending}
    for slots in GROUPS.values():
        cost = sum(observed.get(s, {}).get("nano", 0) for s in slots)
        need(cost <= base.profile(slots[0], campaign=config)["cap_nano"], "job cap")
    return [delta[i] for i in sorted(delta)], {
        "graded_slots": sorted(graded),
        "new_slots": sorted(delta),
        "no_profile": sorted(SLOTS - observed.keys()),
        "ungraded": [pending[i] for i in sorted(pending)],
        "graded_nano": sum(r["nano"] for r in graded.values()),
        "ungraded_observed_nano": sum(r.get("nano", 0) for r in pending.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--prior", type=Path)
    args = parser.parse_args()
    need(
        args.logs.is_dir() and not (args.logs / "343.json").exists(),
        "DeepSWE inputs only",
    )
    inputs = {
        alias: base.parse(path.read_bytes())
        for alias in GROUPS
        if (path := args.logs / f"{alias}.json").is_file()
    }
    prior = base.parse(args.prior.read_bytes()) if args.prior else []
    additions, audit = collect(inputs, prior, base.parse(args.manifest.read_bytes()))
    print(json.dumps(additions, indent=2))
    print(json.dumps(audit, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()

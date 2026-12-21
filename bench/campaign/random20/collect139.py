"""Offline-only collection for the three frozen H139 jobs.

Run from the campaign directory with PYTHONPATH pointing at bench/campaign.
The input directory contains preselected JSON arrays, one ordered array of
host log lines per job. It is the caller's responsibility to fetch the
declared public jobs. This script never fetches logs or edits the ledger.
The optional incident139 line is a sanitized JSON projection of the final
provider error counters. Never ingest the raw exception or treat it as a score.
Only new, validated receipts go to stdout. Audit totals go to stderr on success.
Example: python -m random20.collect139 <logs> >candidate.json 2>audit.json
"""

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import NamedTuple

from random20 import paired88 as ledger

REVISION = "66055fb660dad1cf83d36e94d4e1349ce421bc76"
MODEL = "Qwen/Qwen4-35B-A3B:pearl-research"
JOBS = {
    "33d": ("6b28c7521ba84414f2884fd4", (15, 7, 9, 12, 17)),
    "33f": ("6b28c7741ba84414f288500e", (14, 19, 4, 10, 18, 3)),
    "343": ("6b28c7751ba84414f2885010", (13, 2, 1, 6, 8, 5, 11, 16, 20)),
}
EMPTY = hashlib.sha256(b"").hexdigest()
CLASS = {"timeout", "dependency", "network", "type", "assertion", "other"}
METRICS = {
    "notice",
    "changed",
    "first_write_request",
    "first_clear",
    "requests_with_clear",
    "maxctx",
    "first_commit_observed",
    "first_test_command",
    "first_test_like",
    "first_review",
    "last_test_like",
    "last_write_ok",
    "last_test_command",
    "last_direct_green",
    "last_suite_nonzero",
    "last_diff_or_status",
    "repeat_refusal",
    "pre_edit_at",
    "terminal_notice_at",
    "filter_review_at",
    "drift_notice",
    "growth_review_at",
    "read_index_at",
    "broad_read_pause",
    "submit_offered",
    "build_hint_call",
    "selection_at",
    "repeat_at",
    "example_advice",
    "snapshot_advice",
    "post_commit_review",
    "early_git_review",
    "behavior_probe_at",
    "contrast_hint_at",
    "revision_review_at",
    "read_recovery_at",
    "commit_lookup",
    "delivery_review",
    "test_gap",
    "usage_with_reasoning_count",
    "reasoning_tokens",
}
COUNTERS = {
    "gates",
    "runs_refused",
    "malformed_calls",
    "inspection_reviews",
    "inspection_prompts",
    "open_checks",
    "tracked_checks",
    "check_overflow",
    "stale_checks",
    "failed_here",
    "changed_test_runs",
    "invalidated_summaries",
    "native_rows",
    "native_new_rows",
    "native_after_shell",
    "shell_after_native",
    "source_rows",
    "new_rows",
    "drifting_views",
    "retry_after_edit",
    "delivery_review",
    "finish_review",
    "idle_finish_review",
    "revision_events",
    "revision_probes",
    "revision_reviews",
    "checkpoint_read",
    "filter_review",
    "growth_review",
    "after_commit_review",
    "build_test_hint",
    "example_test_hint",
    "read_schema_retry",
    "pre_edit_hint",
    "microcompactions",
    "compactions",
    "piped_check_prompt",
    "writes",
    "runs",
    "test_scope_progress",
    "terminal_read_pairs",
    "opening_read",
    "refreshed_review",
    "test_change_notice",
    "stop_idle",
    "stop_replays",
    "stop_same_check",
    "stop_flip",
    "stop_restricted_read",
    "stop_invalid_read",
    "stop_invalid_batch",
    "stop_partial_text",
    "idle_review_context",
    "idle_review_revision",
    "idle_review_budget",
    "idle_review_shell",
    "idle_review_pending",
    "idle_review_last_run",
    "idle_review_prior",
    "idle_review_git",
    "idle_review_interrupted",
    "idle_review_after_commit",
}
TOOLS = {
    "combined",
    "commit_error",
    "commit_exit0",
    "denied",
    "direct_green_after_write",
    "direct_test_exit0",
    "direct_zero_on_stable_files",
    "focused_go",
    "git-commit",
    "git_commit",
    "git_inspect",
    "git_other",
    "git_pending",
    "git_receipt",
    "go_action",
    "go_build",
    "go_list",
    "go_run",
    "go_test",
    "group_with_edit",
    "group_with_shell",
    "head",
    "looks_read",
    "looks_test",
    "manual_with_pipe",
    "multiple_commands",
    "native_batches",
    "new_test_scope_after_write",
    "no_identity",
    "nonzero",
    "other_group",
    "other_shell_changed_revision",
    "project_commit",
    "project_edit",
    "project_output",
    "project_read",
    "project_run",
    "project_write",
    "todo_write",
    "pytest_module",
    "read_shell_only",
    "repeat_after_revision",
    "repeat_test_scope",
    "returned",
    "same_output_same_request",
    "seen_command",
    "submit_ok",
    "submit_rejected",
    "suite_timeout",
    "tail_nonzero",
    "tail_zero",
    "test_changed_revision",
    "test_with_pipe",
    "timed_out",
    "write_ok",
    "write_refused",
    "zero",
    "zero_on_stable_files",
    "atomic_edit_groups",
    "atomic_edit_proposals",
    "recent_cleared",
}
for prefix, names in {
    "err": "project_commit project_edit project_read project_run project_write todo_write project_output other",
    "invalid": "commit edit mixed_actions overflow read_cli schema text_tool empty arguments unknown",
    "commit_problem": "title fields duplicate count schema path",
    "read_shape": "offset other start end reversed",
    "test_err": "assertion compile dependency network",
    "submission": "file_content scope_differs index_differs revision_changed unavailable attempted regular_files incomplete other",
}.items():
    TOOLS.update(f"{prefix}_{name}" for name in names.split())
TOOLS.update(
    f"opening_{i:02}_{kind}"
    for i in range(11)
    for kind in ("mixed", "schema", "accepted", "other")
)


def need(value, reason):
    if not value:
        raise ValueError(reason)


def parse(text):
    def pairs(items):
        need(len(dict(items)) == len(items), "duplicate JSON key")
        return dict(items)

    try:
        return json.loads(
            text,
            object_pairs_hook=pairs,
            parse_constant=lambda _: need(False, "non-finite"),
        )
    except (ValueError, RecursionError):
        raise ValueError("invalid or duplicate JSON") from None


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def number(n):
    need(type(n) is int and 0 <= n < 2**63, "invalid count")
    return n


def counts(values, allowed, *, exact=False):
    need(
        isinstance(values, dict) and (not exact or set(values) == allowed),
        "counter keys",
    )
    return {k: number(v) for k, v in values.items() if k in allowed}


class Campaign(NamedTuple):
    """Trusted local run definition. Values never come from the trial log."""

    version: int
    revision: str
    jobs: dict
    counters: frozenset = frozenset()
    incident_reasons: tuple[str, ...] = ("provider_401",)


ORIGINAL = Campaign(139, REVISION, JOBS)


def profile(slot, *, campaign=ORIGINAL):
    plan = ledger.PLAN[slot]
    ds = plan["benchmark"] == "deep-swe"
    return {
        "slot": slot,
        "v": campaign.version,
        "revision": campaign.revision,
        "model": MODEL,
        "effort": "high",
        "host": 126,
        "network": "loopback" if ds else "online",
        "cap_nano": 1_650_000_000 if ds else 1_100_000_000,
    }


def match_result(slot, record, *, campaign=ORIGINAL):
    need(
        isinstance(record, dict)
        and number(record.get("slot")) == slot
        and number(record.get("v")) == campaign.version,
        "identity",
    )
    need(
        number(record.get("calls")) > 0 and number(record.get("input")) > 0,
        "missing usage",
    )
    number(record.get("output"))
    need(
        number(record.get("nano")) <= profile(slot, campaign=campaign)["cap_nano"],
        "invalid cost",
    )
    elapsed = record.get("elapsed")
    need(
        type(elapsed) in (float, int) and math.isfinite(elapsed) and elapsed > 0,
        "elapsed",
    )


def receipt(job, slot, verdict, post, *, campaign=ORIGINAL):
    match_result(slot, verdict, campaign=campaign)
    plan = ledger.PLAN[slot]
    out = {
        "revision": campaign.revision,
        "slot": slot,
        "benchmark": plan["benchmark"],
        "task": plan["task"],
        "attempt": plan["attempt"],
        "v": campaign.version,
        "profile_job": job,
    }
    need(type(verdict.get("reward")) is int and verdict["reward"] in (0, 1), "reward")
    out.update(
        {
            k: verdict[k]
            for k in ("reward", "calls", "nano", "input", "output", "elapsed")
        }
    )
    out.update(counts(verdict, METRICS))
    for k, allowed in (("tools", TOOLS), ("counters", COUNTERS | campaign.counters)):
        if k in verdict:
            out[k] = counts(verdict[k], allowed)
    for k in ("open_issue", "fallback"):
        if k in verdict:
            need(type(verdict[k]) is bool, "boolean")
            out[k] = verdict[k]
    if verdict.get("git") == "clean":
        out["git"] = "clean"
    if verdict.get("stop") in (
        "answer",
        "time",
        "timeout",
        "no_progress",
        "empty_output",
        "budget",
        "stuck",
        "stopped",
    ):
        out["stop"] = verdict["stop"]
    if plan["benchmark"] == "deep-swe":
        need(
            verdict.get("local_loopback") is True
            and verdict.get("host_pin_expanded") is (slot == 12),
            "network or pin",
        )
        out.update(local_loopback=True, host_pin_expanded=(slot == 12))
        need(not (out["reward"] and verdict.get("apply_failed")), "application failed")
        digest, size = verdict.get("digest"), number(verdict.get("patch"))
        need(
            isinstance(digest, str)
            and re.fullmatch("[a-f0-9]{64}", digest)
            and (size == 0) == (digest == EMPTY)
            and size < 20_000_000,
            "patch",
        )
        out.update(digest=digest, patch=size)
        if "tree_counts" in verdict:
            out["tree_counts"] = counts(
                verdict["tree_counts"], {"untracked", "staged", "unstaged"}, exact=True
            )
        for k in ("dirty", "apply_failed"):
            if k in verdict and type(verdict[k]) is bool:
                out[k] = verdict[k]
        out.update(counts(verdict, {"diff_files", "diff_testlike"}))
        for suite in ("f2p", "p2p"):
            for field in ("passed", "total"):
                k = suite + "_" + field
                out[k] = number(verdict.get(k))
        if post is not None:
            total = out["f2p_total"] + out["p2p_total"]
            missing = total - out["f2p_passed"] - out["p2p_passed"]
            classes = post.get("classes")
            need(
                number(post.get("total")) == total
                and number(post.get("nonpassing")) == missing
                and isinstance(classes, dict)
                and set(classes) <= CLASS
                and sum(counts(classes, CLASS).values()) == missing,
                "postgrade mismatch",
            )
            out["postgrade_classes"] = classes
    else:
        need(post is None, "foreign postgrade")
        ctrf = counts(
            verdict.get("ctrf"),
            {"tests", "passed", "failed", "skipped", "other"},
            exact=True,
        )
        need(
            not out["reward"] or (ctrf["passed"] and not ctrf["other"]),
            "CTRF inconsistent",
        )
        out["ctrf"] = ctrf
    ledger.group([out], versions={campaign.version: campaign.revision}, matched=False)
    return out


def incident_cost(job, slot, record, meter=None, *, campaign=ORIGINAL):
    """A terminal cumulative counter replaces, never adds to, the last meter."""
    need(
        isinstance(record, dict)
        and set(record)
        == {
            "slot",
            "v",
            "revision",
            "profile_job",
            "calls",
            "nano",
            "input",
            "output",
            "reason",
        }
        and number(record["slot"]) == slot
        and number(record["v"]) == campaign.version
        and record["revision"] == campaign.revision
        and record["profile_job"] == job
        and any(job == j and slot in slots for j, slots in campaign.jobs.values())
        and record["reason"] in campaign.incident_reasons,
        "incident profile",
    )
    calls, nano = number(record["calls"]), number(record["nano"])
    need(
        calls > 0
        and number(record["input"]) > 0
        and 0 < nano <= profile(slot, campaign=campaign)["cap_nano"],
        "incident usage",
    )
    number(record["output"])
    need(meter is None or (calls >= meter[0] and nano >= meter[1]), "incident meter")
    return {**record, "source": "incident", "benchmark": ledger.PLAN[slot]["benchmark"]}


def trial(job, slot, events, *, campaign=ORIGINAL):
    ds = ledger.PLAN[slot]["benchmark"] == "deep-swe"
    pinned = None if ds else True
    finished = verdict = post = patch = meter = incident = None
    for kind, body in events:
        need(verdict is None, "event after verdict")
        need(incident is None, "event after incident")
        if kind == f"incident{campaign.version}":
            need(pinned and finished is None, "unpinned or finished incident")
            incident = incident_cost(job, slot, parse(body), meter, campaign=campaign)
        elif kind == "pinned":
            need(
                ds and pinned is None and body in (f"{slot} True", f"{slot} False"),
                "invalid pin",
            )
            pinned = body == f"{slot} True"
        elif kind == "meter":
            fields = body.split(maxsplit=4)
            need(
                pinned
                and len(fields) >= 4
                and fields[:2] == [str(slot), str(campaign.version)]
                and all(re.fullmatch(r"[0-9]{1,18}", x) for x in fields[2:4]),
                "meter identity",
            )
            calls, nano = map(int, fields[2:4])
            need(
                not finished
                and calls > 0
                and nano <= profile(slot, campaign=campaign)["cap_nano"]
                and (meter is None or (meter[0] < calls and meter[1] <= nano)),
                "meter order",
            )
            meter = (calls, nano)
        elif kind == "finished":
            need(
                pinned and finished is None and verdict is None,
                "duplicate or unpinned finish",
            )
            finished = parse(body)
            match_result(slot, finished, campaign=campaign)
            need(
                meter is None
                or (finished["calls"] >= meter[0] and finished["nano"] >= meter[1]),
                "meter mismatch",
            )
        elif kind == "patch":
            fields = body.split()
            need(
                ds
                and finished
                and post is None
                and patch is None
                and len(fields) == 5
                and fields[:2] == [str(slot), str(campaign.version)],
                "patch identity",
            )
            patch = fields[2:]
        elif kind == "postgrade":
            idx, _, data = body.partition(" ")
            need(
                ds and finished and post is None and idx == str(slot),
                "postgrade identity",
            )
            post = parse(data)
            need(isinstance(post, dict), "postgrade shape")
        elif kind == "verdict":
            need(
                pinned and finished and verdict is None, "duplicate or unbound verdict"
            )
            verdict = parse(body)
            need(
                isinstance(verdict, dict)
                and "reward" not in finished
                and all(
                    k in verdict and canonical(verdict[k]) == canonical(v)
                    for k, v in finished.items()
                ),
                "verdict disagrees with finished",
            )
    if incident is not None:
        return None, incident
    if verdict is not None:
        row = receipt(job, slot, verdict, post, campaign=campaign)
        if patch:
            need(
                patch == [str(row["patch"]), str(row.get("dirty")), row["digest"]],
                "patch mismatch",
            )
        return row, None
    partial = {
        "profile_job": job,
        "slot": slot,
        "v": campaign.version,
        "revision": campaign.revision,
        "benchmark": ledger.PLAN[slot]["benchmark"],
    }
    if finished:
        partial.update(
            source="finished", calls=finished["calls"], nano=finished["nano"]
        )
    elif meter:
        partial.update(source="meter", calls=meter[0], nano=meter[1])
    else:
        partial.update(source="pin_failed" if pinned is False else "profile")
    return None, partial


def collect(inputs, prior, *, campaign=ORIGINAL):
    need(
        len({job for job, _ in campaign.jobs.values()}) == len(campaign.jobs)
        and all(
            re.fullmatch(r"[a-f0-9]{24}", job) for job, _ in campaign.jobs.values()
        ),
        "job identity",
    )
    need(
        sorted(i for _, slots in campaign.jobs.values() for i in slots)
        == list(range(1, 21)),
        "schedule",
    )
    versions = {**ledger.PILOTS, campaign.version: campaign.revision}
    need(
        versions[campaign.version]
        == ledger.PILOTS.get(campaign.version, campaign.revision),
        "pilot conflict",
    )
    ledger.group(prior, versions=versions, matched=False)
    known = {(r["v"], r["slot"]): r for r in prior}
    graded, pending, seen = [], [], set()
    for alias, lines in inputs.items():
        need(
            alias in campaign.jobs and isinstance(lines, list),
            "unknown job or log format",
        )
        job, allowed = campaign.jobs[alias]
        batches = {}
        slot = None
        for line in lines:
            need(
                isinstance(line, str) and "\n" not in line and "\r" not in line, "line"
            )
            kind, _, body = line.partition(" ")
            if kind.startswith(("profile", "incident")) and kind not in (
                f"profile{campaign.version}",
                f"incident{campaign.version}",
            ):
                raise ValueError("foreign profile or incident")
            if kind == f"profile{campaign.version}":
                obj = parse(body)
                need(isinstance(obj, dict), "profile shape")
                slot = number(obj.get("slot"))
                need(
                    slot in allowed
                    and slot not in seen
                    and canonical(obj) == canonical(profile(slot, campaign=campaign)),
                    "profile",
                )
                need(
                    ledger.PLAN[slot]["attempt"] == "1"
                    and (alias == "343")
                    == (ledger.PLAN[slot]["benchmark"] == "terminal-bench-2.1"),
                    "suite",
                )
                seen.add(slot)
                batches[slot] = []
            elif kind in (
                "pinned",
                f"incident{campaign.version}",
                "meter",
                "finished",
                "patch",
                "postgrade",
                "verdict",
            ):
                need(slot is not None, "missing profile")
                batches[slot].append((kind, body))
        for slot, events in batches.items():
            row, partial = trial(job, slot, events, campaign=campaign)
            if row:
                graded.append(row)
            else:
                if partial["source"] == "incident":
                    need(
                        (campaign.version, slot) not in known, "incident already graded"
                    )
                pending.append(partial)
        # A truncated log can omit previously graded slots in this same job.
        # Retain their cost once even when only an incident remains in the tail.
        costs = {
            i: r["nano"]
            for (v, i), r in known.items()
            if v == campaign.version and r.get("profile_job") == job
        }
        for r in graded + pending:
            if r["profile_job"] == job:
                i = r["slot"]
                costs[i] = max(costs.get(i, 0), r.get("nano", 0))
        need(
            sum(costs.values()) <= profile(allowed[0], campaign=campaign)["cap_nano"],
            "job cap",
        )
    graded.sort(key=lambda r: r["slot"])
    for row in graded:
        saved = known.get((campaign.version, row["slot"]))
        need(not saved or canonical(saved) == canonical(row), "stored grade conflict")
    delta = [r for r in graded if (campaign.version, r["slot"]) not in known]
    ledger.group(prior + delta, versions=versions, matched=False)
    audit = {
        "graded_slots": [r["slot"] for r in graded],
        "new_slots": [r["slot"] for r in delta],
        "ungraded": sorted(pending, key=lambda x: x["slot"]),
        "no_profile": sorted(set(range(1, 21)) - seen),
        "graded_nano": sum(r["nano"] for r in graded),
        "ungraded_observed_nano": sum(r.get("nano", 0) for r in pending),
    }
    return delta, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument("--prior", type=Path, default=ledger.HERE / "receipts89.json")
    args = parser.parse_args()
    inputs = {key: parse((args.logs / (key + ".json")).read_text()) for key in JOBS}
    delta, audit = collect(inputs, parse(args.prior.read_text()))
    print(json.dumps(delta, indent=2))
    print(json.dumps(audit, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()

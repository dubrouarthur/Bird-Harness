"""Separate the 16 frozen OVH records from neutral, forced intervention probes.

PYTHONPATH=bench:bench/campaign python -BP -m ovh159.bird_replay
For --sessions also prepend the experimental H159 root to PYTHONPATH.

Only action categories and finish reasons are known. Empty length responses,
RPC results and arguments below are synthetic. Neither arm uses the previous
hybrid router. The two controllers may send different instructions from
request one. Beyond divergence there is no counterfactual task score.
"""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from unittest.mock import patch

from ovh157 import diagnose as d
from ovh157 import summary as s

TASK = (
    "Fix the boundary in lib.py. Keep existing tests intact. "
    "Run python3 -m unittest -q and commit on the current branch. Do not push."
)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def classify(data, requests, signals):
    """Stop at the first observed write or at the end of an interrupted session."""
    d.audit(data, requests, signals)
    calls = defaultdict(list)
    notes = defaultdict(list)
    for row in requests:
        calls[row["arm"], row["task"]].append(row)
    for row in signals:
        if row["delivered"] == "1":
            notes[row["arm"], row["task"]].append(row)
    stats, patterns = Counter(), Counter()
    for key, rows in calls.items():
        arm, task = key
        trial = data["git8", task, arm, 1]
        check(trial["verdict"] in ("pass", "fail"), "ungraded")
        msg = notes[key]
        check(msg and msg[0]["reason"] == "slice", "missing first signal")
        start = int(msg[0]["request"]) - 1
        prefix = tuple(r["group"] for r in rows[:start])
        check(prefix in (("x", "rr"), ("f", "x", "rr")), "unexpected prefix")
        stats["sessions"] += 1
        stats["initial_rejection_or_error"] += prefix[0] == "f"
        pattern = []
        for row in rows:
            if row["finish"] == "length":
                check(row["group"] == "-" and row["output_tokens"] == "8192", "cut")
                pattern.append("L")
            else:
                check(row["finish"] == "tool_calls", "non-action")
                pattern.append(row["group"])
            if row["group"] == "w":
                break
        tail = tuple(pattern[start:])
        patterns[tuple(pattern)] += 1
        if tail == ("w",):
            check(len(msg) == 1 and msg[0]["observed"] == "project_write", "write")
            stats["immediate_write"] += 1
            continue
        check(
            len(msg) == 2
            and msg[1]["reason"] == "reproduce"
            and int(msg[1]["request"]) == start + 2,
            "retry",
        )
        check(
            tail in (("L", "L"), ("L", "x", "L", "L"), ("L", "x", "w")),
            "unknown interruption",
        )
        ran = tail[1] == "x"
        check(msg[1]["observed"] == ("project_run" if ran else ""), "retry action")
        stop = trial["stop"] == "empty_output"
        check(stop == (tail[-1] == "L"), "end mismatch")
        stats["first_cut"] += 1
        stats["immediate_second_cut"] += not ran
        stats["command_after_cut"] += ran
        stats["empty_stops"] += stop
        stats["stops_after_command"] += ran and stop
        stats["write_after_command"] += ran and not stop
    return dict(stats), patterns


def measured():
    return classify(
        s.frozen(),
        d.load("decisions.csv", d.REQUESTS),
        d.load("signals.csv", d.SIGNALS),
    )


def probe(pattern, direct):
    """One scripted shape, never the observed prompts. Exhaust with empty cuts."""
    from birds import standalone
    from birds.canvas import recovery_graph, short_repair

    check(type(direct) is bool, "direct flag")
    head = "r0"
    actual, expected, prompts, hints = [], [], [], []
    labels = {
        "legacy": recovery_graph._REPRODUCE,
        "legacy_check": recovery_graph._CHECK,
        "first": short_repair.hint("reproduce", prior_edit=False, test_requested=True),
        "second": short_repair.hint(
            "reproduce", prior_edit=False, test_requested=True, interrupted_twice=True
        ),
        "check": short_repair.hint("check", prior_edit=True, test_requested=True),
    }
    # A rejected malformed read stands in for the ambiguous historical class f.
    # No command runs. The one mock write changes just the simulated revision.
    fixtures = {
        "f": [("project_read", {})],
        "x": [("project_run", {"command": "git status --short"})],
        "rr": [("project_read", {"path": p}) for p in ("lib.py", "test_lib.py")],
        "w": [("project_write", {"path": "lib.py", "content": "# neutral\n"})],
        "L": [],
    }

    def rpc(self, name, args):
        nonlocal head
        if name == "head":
            return {"head": head}
        if name == "git_receipt":
            return {
                "head": head,
                "status": "clean" if head == "r0" else "dirty",
                "oid": "a" * 40,
                "branch": "main",
                "changed": False,
            }
        actual.append(name)
        if name == "project_read":
            return {"head": head, "output": "Total lines: 1\n1: # neutral\n"}
        if name == "project_write":
            head = "r1"
            return {"head": head, "output": "Saved."}
        check(name == "project_run", "unexpected RPC")
        return {"head": head, "output": "main\n", "exit": 0, "timed_out": False}

    def send(payload, timeout):
        n = len(prompts)
        check(n < len(pattern) + 5 and timeout is None, "unexpected retry or clock")
        prompts.append(
            hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).digest()
        )
        last = payload["messages"][-1]
        if last["role"] == "user":
            for key, text in labels.items():
                if text and text in last["content"]:
                    check(
                        "neutral" not in last["content"],
                        "fixture text in controller hint",
                    )
                    hints.append((n + 1, key))
        code = pattern[n] if n < len(pattern) else "L"
        group = fixtures[code]
        if code == "x" and n:
            group = [("project_run", {"command": "git branch --show-current"})]
        if code != "f":
            expected.extend(name for name, _ in group)
        batch = [
            {
                "id": f"call_{n}_{i}",
                "type": "function",
                "function": {"name": name, "arguments": args},
            }
            for i, (name, args) in enumerate(group)
        ]
        choice = (
            {"finish_reason": "tool_calls", "message": {"tool_calls": batch}}
            if batch
            else {"finish_reason": "length", "message": {"content": ""}}
        )
        return {"choices": [choice]}

    with patch.object(standalone.Project, "rpc", rpc):
        result = standalone.session(
            TASK,
            model="fixture",
            effort="default",
            prefix=["mock"],
            transport=send,
            direct_git=direct,
            external_limits=True,
            record_decisions=True,
        )
    check(
        result["stop"] == "empty_output" and result["outstanding"],
        "unexpected terminal status",
    )
    check(
        len(prompts) == result["provider_requests"] >= len(pattern), "incomplete prefix"
    )
    check(actual == expected, "unauthorized or missed dispatch")
    check(
        not any(
            marker in json.dumps(result["decision_log"])
            for marker in ("neutral", "lib.py", "git status", "fixture")
        ),
        "diagnostic text leaked",
    )
    metrics = result["work_counters"]
    check(metrics.get("core159", 0) == int(direct), "controller mode")
    return {
        "requests": len(prompts),
        "dispatched": len(actual),
        "guidance": hints,
        "observed": metrics.get("turn_observed", 0),
        "repairs": metrics.get("turn_repair", 0),
        "cuts": metrics.get("turn_cut", 0),
    }, prompts


def compare(pattern):
    left, before = probe(pattern, False)
    right, after = probe(pattern, True)
    divergence = next(
        (n for n, (a, b) in enumerate(zip(before, after), 1) if a != b), None
    )
    if divergence is None and len(before) != len(after):
        divergence = min(len(before), len(after)) + 1
    return {"first_request_difference": divergence, "off": left, "on": right}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", action="store_true")
    args = parser.parse_args()
    stats, patterns = measured()
    print("Observed H157/H158 categories", stats)
    for pattern, count in sorted(patterns.items()):
        print(" ".join(pattern), count)
        if args.sessions:
            print("Forced synthetic stress test, no score", compare(pattern))


if __name__ == "__main__":
    main()

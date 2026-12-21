"""Offline diagnostic. Rebuild minimal ledger shapes, never replay a model or its text.

PYTHONPATH=bench/campaign:/path/to/checkout python -P -m random20.triage141
"""

import argparse
import copy
from collections import Counter

from random20 import paired88, pressure140


def states(arms):
    """Preserve measured counts. Missing details stay unknown. No fake verdicts."""
    for v, slot, *_ in pressure140.observations(arms):
        raw = arms[v][slot]["counters"]
        if "tracked_checks" not in raw:
            paired88.require(
                not any(
                    k in raw for k in ("open_checks", "stale_checks", "failed_here")
                ),
                "partial ledger",
            )
            yield (v, slot), None, None
            continue
        total, pending, old, failed, overflow = (
            raw[k]
            for k in (
                "tracked_checks",
                "open_checks",
                "stale_checks",
                "failed_here",
                "check_overflow",
            )
        )
        paired88.require(
            all(
                type(v) is int and v >= 0
                for v in (total, pending, old, failed, overflow)
            )
            and not overflow
            and old + failed <= pending <= total
            and pending > 0,
            "unsupported counter combination",
        )
        # No original command, order, prior outcome, or revision identifier.
        # All old statuses deliberately unknown. Only membership matters.
        rows = (
            [("old", "unknown")] * old
            + [("live", "unknown")] * (pending - old - failed)
            + [("live", "failed")] * failed
            + [("live", "ok")] * (total - pending)
        )
        project = {
            "head": "live",
            "made": ["live"],
            "check_evidence": {
                i: {"runner": "pytest", "head": head, "status": status}
                for i, (head, status) in enumerate(rows)
            },
        }
        target = "failed" if failed else "uncertain" if pending > old else "earlier"
        yield (v, slot), target, project


def classify(note):
    # Fixed advisory strings. Unrecognized wording requires human review.
    if "Reproduce the failure" in note or "failed on this revision" in note:
        return "failed"
    if "check is inconclusive" in note:
        return "uncertain"
    if "checks are from earlier revisions" in note:
        return "earlier"
    return "unrecognized"


def replay(arms, evidence):
    """Force the same advisory checkpoint on both implementations."""
    matrix = Counter()
    for _, target, project in states(arms):
        if project is None:
            matrix["excluded", "absent"] += 1
            continue
        before = copy.deepcopy(project)
        note = evidence.exploration_note(project, {"source_span": ["live", 44, 44]}, 44)
        paired88.require(
            before == project
            and not evidence.current_test(project, "live")
            and evidence.pending(project, "live"),
            "unsafe change of test evidence",
        )
        matrix[target, classify(note)] += 1
    return matrix


if __name__ == "__main__":
    from birds.canvas import work_evidence

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="reject unseen or misdirected advice"
    )
    args = parser.parse_args()
    counts = replay(paired88.experiments(), work_evidence)
    for (expected, observed), n in sorted(counts.items()):
        print(expected, observed, n)
    if args.check:
        paired88.require(
            counts
            == Counter(
                {
                    ("excluded", "absent"): 6,
                    ("failed", "failed"): 5,
                    ("earlier", "earlier"): 25,
                    ("uncertain", "uncertain"): 13,
                }
            ),
            "inspect advice",
        )

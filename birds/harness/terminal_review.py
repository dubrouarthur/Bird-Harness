"""One bounded recheck of host-approved local tests at submission.

Never call the benchmark grader. A host pins public checks, computes each
check's dependency fingerprint (including test files and environment), and
runs it in a separate read-only sandbox with its own deadline. A git HEAD
alone does not identify a dirty workspace. The default is no extra runs.
"""
from dataclasses import dataclass
from enum import Enum
from time import monotonic


class Outcome(Enum):
    PASS = "pass"
    FAIL = "fail"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True)
class Evidence:
    fingerprint: str
    outcome: Outcome

    def __post_init__(self):
        if not _valid(self.fingerprint) or type(self.outcome) is not Outcome:
            raise ValueError("Invalid host evidence")


def _valid(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


class Review:
    """Cache per-check evidence only within one solve. No shell text or file paths."""

    def __init__(self, checks, *, fingerprint, verify):
        self.checks = tuple(checks)
        if (not 1 <= len(self.checks) <= 16 or len(set(self.checks)) != len(self.checks)
                or not all(type(name) is str and name.isascii() and name.isidentifier()
                           and len(name) <= 32 for name in self.checks)):
            raise ValueError("Invalid host checks")
        self.fingerprint = fingerprint
        self.verify = verify
        self.records = {}
        self.used = False
        self.runs = 0

    def bind(self):
        if self.used:
            raise ValueError("Create a fresh Review per session")
        self.used = True

    def record(self, name, evidence):
        if name not in self.checks or type(evidence) is not Evidence:
            raise ValueError("Unregistered evidence")
        self.records[name] = evidence

    def _snapshot(self):
        ids = {k: self.fingerprint(k) for k in self.checks}
        if not all(_valid(v) for v in ids.values()):
            raise ValueError("Invalid scope fingerprint")
        return ids

    def inspect(self, deadline, audit=None):
        """Keep known errors open. A different scope never clears them."""
        before = self._snapshot()
        for name, revision in before.items():
            previous = self.records.get(name)
            if previous and previous.fingerprint == revision:
                continue
            remaining = int(deadline - monotonic())
            if remaining < 1:
                return "Checks incomplete. No time remains for final verification."
            self.runs += 1
            evidence = self.verify(name, min(30, remaining))
            self.record(name, evidence)
        # A delivery observer can race with a concurrent edit. It must run
        # inside the two fingerprint reads, never after the final snapshot.
        missing = audit is not None and audit()
        after = self._snapshot()
        problems = []
        for name, revision in before.items():
            item = self.records[name]
            if revision != after[name] or item.fingerprint != revision:
                problems.append(f"{name} changed")
            elif item.outcome is Outcome.FAIL:
                problems.append(f"{name} failed")
            elif item.outcome is Outcome.INCOMPLETE:
                problems.append(f"{name} incomplete")
        if missing:
            problems.append("delivery incomplete")
        if not problems:
            return ""
        return ", ".join(problems) + ". Review all gaps. Fix the causes and verify the final revision or report the blocker."

"""Offline time-window guard for a future campaign, before provisioning each slot.

Read only attested Unix expiries and a full wall-time reservation in seconds.
Never read a token, contact a provider, run a job or shorten a timed evaluation.
A zero exit code means time is available, not approval to launch.
"""

import json
import sys
import time


def fits(window, *, now):
    """The earliest deadline must cover startup, agent, verifier and cleanup."""
    deadlines = ("job_until", "inference_until", "sandbox_until")
    durations = ("setup_s", "agent_s", "grader_s", "cleanup_s")
    if type(window) is not dict or set(window) != set(deadlines + durations):
        return False
    if not all(type(x) is int and x > 0 for x in (now, *window.values())):
        return False
    # Strict inequality leaves the expiry instant out of the usable window.
    return min(window[k] for k in deadlines) > now + sum(window[k] for k in durations)


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("duplicate window field")
    return dict(items)


def check(stream):
    try:
        record = stream.read(1025)
        if len(record) <= 1024 and fits(
            json.loads(record, object_pairs_hook=unique), now=int(time.time())
        ):
            return 0
    except (ValueError, TypeError, OverflowError, RecursionError):
        pass
    # No raw input on stderr. This is an infrastructure deferral, never a score.
    print("defer before provisioning", file=sys.stderr)
    return 75


if __name__ == "__main__":
    sys.exit(check(sys.stdin))

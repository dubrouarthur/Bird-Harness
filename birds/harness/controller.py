"""Single controller registry for Bird CLI and hosted tools. No SDK import at startup."""
from __future__ import annotations

from types import SimpleNamespace

HARNESS_VERSION = 166


def controller(counts):
    from .h166.host import ProjectTurn
    return ProjectTurn(counts)


def tool_batch(*args, **kwargs):
    from .h166.dispatch import ToolBatch
    return ToolBatch(*args, **kwargs)


def invoke(agent, operation, fn, /, *args, **kwargs):
    """Schedule one trusted workflow. Keep its typed output and approval state.

    A workflow may decline before execution. Never retry here, in particular
    after an exception, cancellation, a partial delivery or a missing receipt.
    Model inputs, files and credentials never enter this envelope.
    """
    if operation not in {"chat", "resume", "office", "translate", "canvas", "crew"}:
        raise ValueError("Unknown Bird operation")
    counts = {}
    turn = controller(counts)
    item = {"name": operation, "arguments": {}}
    if not turn.begin([item], 0) or turn.invalid:
        raise RuntimeError("Unable to schedule Bird operation")
    announce = getattr(agent, "_controller_started", None)
    if announce is not None:
        announce()
    try:
        result = fn(*args, **kwargs)
    except BaseException:
        # A cancelled tool may have side effects. Retain the original error.
        turn.ledger.close()
        raise
    if result is None:
        turn.skipped(item)
    else:
        stop = getattr(result, "stop_reason", "")
        if stop in {"confirm", "canvas"}:
            counts["handoff"] = 1
        step = SimpleNamespace(
            decision="pause" if stop == "confirm" else "allow", tool=operation,
            error=stop not in {"", "answer", "confirm", "canvas"}, flags=[],
        )
        turn.observe(item, step, receipt={"timeout": stop == "timeout"})
    if not turn.commit():
        raise RuntimeError("Unmatched Bird operation. Inspect the last delivery before retrying.")
    if isinstance(getattr(result, "report", None), dict):
        result.report["controller"] = {"version": HARNESS_VERSION, "operation": operation, **counts}
    return result

"""Single controller registry for Bird CLI and hosted tools. No SDK import at startup."""
from __future__ import annotations

from types import SimpleNamespace

from .h166 import delivery
from .h166.cycle import Stopped, Unsettled, current, driven, request, scope, text_step
from .releases import ACTIVE

__all__ = ["delivery", "ACTIVE", "HARNESS_VERSION", "HARNESS_RELEASE", "controller", "tool_batch", "invoke",
           "Stopped", "Unsettled", "current", "driven", "request", "text_step"]

HARNESS_VERSION = ACTIVE.version
HARNESS_RELEASE = ACTIVE.key


def controller(counts):
    return ACTIVE.turn(counts)


def tool_batch(*args, **kwargs):
    return ACTIVE.batch(*args, **kwargs)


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
        cancel = getattr(getattr(agent, "hooks", None), "cancel", None)
        with scope(cancel) as operation_cycle:
            result = fn(*args, **kwargs)
        if operation_cycle.calls:
            counts["direct_requests"] = operation_cycle.calls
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
        receipt = {"timeout": stop == "timeout"}
        report = getattr(result, "report", None)
        if ACTIVE.extended and stop in {"", "answer"} and isinstance(report, dict):
            receipt["failed"] = bool(report.get("engine_failure") or report.get("project_error"))
            receipt["incomplete"] = bool(report.get("atelier_incomplete") or report.get("office_delivery_issues"))
            work = report.get("work")
            if ACTIVE.proof_review and isinstance(work, dict):
                if type(work.get("failed_here")) is int and work["failed_here"] > 0:
                    receipt["failed"] = True
                if type(work.get("open_checks")) is int and work["open_checks"] > 0:
                    receipt["incomplete"] = True
        turn.observe(item, step, receipt=receipt)
    if not turn.commit():
        raise RuntimeError("Unmatched Bird operation. Inspect the last delivery before retrying.")
    if isinstance(getattr(result, "report", None), dict):
        result.report["controller"] = {"version": HARNESS_VERSION, "release": HARNESS_RELEASE,
                                       "operation": operation, **counts}
    return result

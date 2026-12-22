"""H166 scheduling, model admission and result barriers, shared by both hosts."""
from __future__ import annotations

from contextvars import ContextVar
from functools import wraps
from threading import Lock


class Unsettled(RuntimeError):
    """The host cannot start a generation while an action is unresolved."""


class Stopped(RuntimeError):
    """Cancellation observed immediately before model dispatch."""


_current = ContextVar("bird_cycle", default=None)


class Cycle:
    def __init__(self, release):
        self.release = release
        self.actions = None
        self.cancel = None
        self.calls = 0
        self._busy = Lock()

    def schedule(self, queued, cancel):
        """One scheduler for new decisions and signed queues resumed by the host."""
        self.cancel = cancel
        while True:
            if cancel is not None and cancel.is_set():
                yield "stopped"
                return
            if queued():
                yield "actions"
            else:
                self._settled()
                yield "model"

    def _settled(self):
        if self.release.extended and self.actions is not None:
            if self.actions.invalid or self.actions.pending or self.actions.open_batch:
                raise Unsettled("Settle the previous tool batch before generating")

    def bind(self, turn):
        self._settled()
        self.actions = turn

    def request(self, transport, /, *args, **kwargs):
        # The adapter owns serialization, credentials, streaming and accounting.
        # Neither content nor opaque transport objects enter persistent state.
        if not self._busy.acquire(blocking=False):
            raise Unsettled("Model request already in flight")
        try:
            self._settled()
            for signal in (self.cancel, kwargs.get("cancel")):
                if signal is not None and signal.is_set():
                    raise Stopped
            self.calls += 1
            return transport(*args, **kwargs)
        finally:
            self._busy.release()


def current():
    value = _current.get()
    if value is None:
        raise RuntimeError("Missing harness cycle")
    return value


def driven(fn):
    @wraps(fn)
    def drive(*args, **kwargs):
        from ..releases import ACTIVE
        cycle = ACTIVE.cycle()
        token = _current.set(cycle)
        try:
            result = fn(*args, **kwargs)
            if cycle.calls and isinstance(getattr(result, "report", None), dict):
                result.report["model_cycle"] = {"release": ACTIVE.key, "requests": cycle.calls}
            return result
        finally:
            _current.reset(token)
    return drive


def request(transport, /, *args, **kwargs):
    # Independent services (e.g. parallel translation workers) have no active
    # chat queue. Give each a fresh admission check and the original cancel flag.
    cycle = _current.get()
    if cycle is None:
        from ..releases import ACTIVE
        cycle = ACTIVE.cycle()
    return cycle.request(transport, *args, **kwargs)

"""H166 scheduling, model admission and result barriers, shared by both hosts."""
from __future__ import annotations

from contextlib import contextmanager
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
        self.inherited = ()
        self.calls = 0
        self.decisions = 0
        self.driver = None
        self._selected = None
        self._busy = Lock()

    def stopped(self):
        return any(signal is not None and signal.is_set() for signal in (*self.inherited, self.cancel))

    def schedule(self, queued, cancel):
        """One scheduler for new decisions and signed queues resumed by the host."""
        self.cancel = cancel
        while True:
            if self.stopped():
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

    def project_request(self, agent, prompt, think, *, frame=None, decision_step=True, **options):
        from .decision import project_request

        self._settled()
        if self.stopped():
            raise Stopped
        self._selected = None
        if frame is not None:
            if not self.release.sdk_step or self.actions is None or frame[0] is not prompt:
                raise Unsettled("SDK input must match the admitted project request")
            if self.driver is None:
                from .sdk_turn import Driver
                self.driver = Driver()
            out, stream, decision = self.driver.step(agent, *frame[1:], think, **options)
            if decision_step:
                self._selected = out, decision
            return out, stream
        return project_request(agent, prompt, think, **options)

    def chat_step(self, agent, rows, tools, think, send):
        self._settled()
        if self.stopped():
            raise Stopped
        if self.driver is None:
            from .sdk_turn import Driver
            self.driver = Driver()
        return self.driver.step(agent, rows, tools, None, think, send_chat=send)

    def decode(self, out, think, max_calls):
        from .decision import decode

        if self._selected is not None:
            previous, decision = self._selected
            self._selected = None
            if previous is not out:
                raise Unsettled("SDK decision does not belong to this response")
        elif self.release.sdk_step and self.actions is not None:
            raise Unsettled("Missing SDK project decision")
        else:
            decision = decode(out, think, max_calls)
        self.decisions += 1
        return decision

    def request(self, transport, /, *args, **kwargs):
        # The adapter owns serialization, credentials, streaming and accounting.
        # Neither content nor opaque transport objects enter persistent state.
        if not self._busy.acquire(blocking=False):
            raise Unsettled("Model request already in flight")
        try:
            self._settled()
            signal = kwargs.get("cancel")
            if self.stopped() or (signal is not None and signal.is_set()):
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


@contextmanager
def scope(cancel=None):
    """Nested specialists can work inside a tool, never consume its pending receipt.

    Inherit stop signals even when the child has no queue of its own. Keep the
    parent's signed actions, provider counters and busy lock separate.
    """
    from ..releases import ACTIVE

    parent = _current.get()
    cycle = ACTIVE.cycle()
    cycle.cancel = cancel
    if parent is not None:
        if parent._busy.locked():
            raise Unsettled("Cannot start a nested workflow during inference")
        cycle.inherited = parent.inherited + ((parent.cancel,) if parent.cancel is not None else ())
    token = _current.set(cycle)
    try:
        yield cycle
    finally:
        _current.reset(token)


def driven(fn):
    @wraps(fn)
    def drive(*args, **kwargs):
        with scope() as cycle:
            result = fn(*args, **kwargs)
            if cycle.calls and isinstance(getattr(result, "report", None), dict):
                result.report["model_cycle"] = {"release": cycle.release.key, "requests": cycle.calls}
            if cycle.driver is not None and isinstance(getattr(result, "report", None), dict):
                result.report["sdk_steps"] = cycle.driver.steps
            return result
    return drive


def text_step(agent, rows, send):
    """A tool-free generation, including a final check, uses the same SDK.
    Never put a proposal from this path in the action queue.
    """
    cycle = _current.get()
    if cycle is None:
        with scope():
            return text_step(agent, rows, send)
    if not cycle.release.sdk_step:
        return send(rows, [])
    out, stream, _ = cycle.chat_step(agent, rows, [], False, send)
    return out, stream


def request(transport, /, *args, **kwargs):
    # Workers outside a chat queue still need an active scope. This prevents
    # a transport callback from re-entering the model via another request.
    cycle = _current.get()
    if cycle is None:
        with scope() as child:
            return child.request(transport, *args, **kwargs)
    return cycle.request(transport, *args, **kwargs)

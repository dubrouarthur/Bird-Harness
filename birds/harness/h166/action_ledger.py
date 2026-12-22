"""Content-free execution diagnostics for an individual SDK conversation.

Attach one instance to callbacks per conversation, including async conversations.
No command, argument, path, tool output, provider ID or model text leaves this object.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Callable
from threading import RLock

from openhands.sdk.event import (
    ActionEvent,
    AgentErrorEvent,
    Event,
    MessageEvent,
    ObservationEvent,
    UserRejectObservation,
)

_KNOWN = frozenset(
    {
        "terminal",
        "file_editor",
        "task_tracker",
        "finish",
        "think",
        "apply_patch",
        "glob",
        "grep",
        "browser",
    }
)


class ActionLedger:
    """Append-only diagnostic stream. Failure or absence is never a verifier score."""

    def __init__(self, write: Callable[[dict[str, int | str]], None]) -> None:
        self._write = write
        self._key = secrets.token_bytes(32)
        self._seen: dict[bytes, int] = {}
        self._pending: dict[str, tuple[int, str]] = {}
        self._by_call: dict[str, str] = {}
        self._sequence = 0
        self._lock = RLock()

    def __call__(self, event: Event) -> None:
        with self._lock:
            if isinstance(event, ActionEvent):
                self._action(event)
            elif isinstance(
                event, (ObservationEvent, UserRejectObservation, AgentErrorEvent)
            ):
                self._result(event)
            elif isinstance(event, MessageEvent) and event.source == "user":
                self._seen.clear()

    def _action(self, event: ActionEvent) -> None:
        self._sequence += 1
        seq = self._sequence
        name = event.tool_name if event.tool_name in _KNOWN else "other"
        action = event.action
        # Compare validated arguments locally. The random per-instance key,
        # digests and raw provider identifiers are never written to the sink.
        arguments = action.model_dump(mode="json") if action is not None else {}
        data = json.dumps([event.tool_name, arguments], sort_keys=True).encode()
        key = hashlib.blake2b(data, key=self._key, digest_size=16).digest()
        previous = self._seen.get(key, 0) if action is not None else 0
        self._seen[key] = seq
        self._pending[event.id] = (seq, event.tool_call_id)
        self._by_call[event.tool_call_id] = event.id
        self._write(
            {"event": "action", "index": seq, "tool": name, "repeat_of": previous}
        )

    def _result(
        self, event: ObservationEvent | UserRejectObservation | AgentErrorEvent
    ) -> None:
        call = event.tool_call_id
        key = (
            self._by_call.get(call)
            if isinstance(event, AgentErrorEvent)
            else event.action_id
        )
        if key is None or key not in self._pending or self._pending[key][1] != call:
            self._write({"event": "unmatched_result"})
            return
        seq, _ = self._pending.pop(key)
        if self._by_call.get(call) == key:
            self._by_call.pop(call)
        if isinstance(event, UserRejectObservation):
            status = "blocked"
        elif isinstance(event, AgentErrorEvent):
            status = "error"
        else:
            obs = event.observation
            code = getattr(obs, "exit_code", 0)
            if getattr(obs, "timeout", False) or getattr(obs, "incomplete", False) or code == -1:
                status = "incomplete"
            elif obs.is_error or code not in (0, None):
                status = "error"
            else:
                status = "returned"
        self._write({"event": "result", "index": seq, "status": status})

    def close(self) -> None:
        with self._lock:
            self._write(
                {
                    "event": "end",
                    "actions": self._sequence,
                    "unresolved": len(self._pending),
                }
            )
            self._pending.clear()
            self._by_call.clear()
            self._seen.clear()

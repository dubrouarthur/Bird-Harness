"""An opt-in same-route Qwen4 experiment. No state in Agent, traces, tools or history.

The host binds one wrapper per isolated session and one fixed backend. Only
unmodified native calls and their corresponding results qualify. A shortened
or rewritten transcript drops continuity rather than trying to align by text.
"""
import hashlib
import json
import re


MODEL = "Qwen/Qwen4-35B-A3B:pearl-research"
_MAX_BYTES = 65536


def _identity(message):
    calls = message.get("tool_calls")
    if (message.get("role") != "assistant" or not isinstance(calls, list)
            or not 1 <= len(calls) <= 3 or not isinstance(message.get("content") or "", str)):
        return None
    ids, values = set(), []
    for c in calls:
        if not isinstance(c, dict) or c.get("type") != "function":
            return None
        name, fn = c.get("id"), c.get("function")
        if not isinstance(name, str) or not name or name in ids or not isinstance(fn, dict):
            return None
        ids.add(name)
        if not isinstance(fn.get("name"), str) or not isinstance(fn.get("arguments"), str):
            return None
        try:
            from birds.harness.chatroute import unique_arguments
            args = json.loads(fn["arguments"], object_pairs_hook=unique_arguments)
            if not isinstance(args, dict):
                return None
            values.append((fn["name"], args))
        except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
            return None
    return _hash([message.get("content") or "", values])


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).digest()


class QwenTurn:
    """Transport for one evaluation. Only a host-selected provider may receive its own state."""

    def __init__(self, send):
        self._send = send
        self.clear()

    def clear(self):
        self._pending = None
        self._pairs = {}
        self._prefix = None

    def _bind(self, payload):
        rows = payload["messages"]
        if not rows or not payload.get("tools") or any(
            key in row for row in rows for key in ("reasoning_content", "reasoning")
        ):
            self.clear()
            return payload
        if self._prefix is not None:
            n, digest = self._prefix
            if len(rows) <= n or _hash(rows[:n]) != digest:
                self.clear()
            else:
                turn = rows[n]
                if turn.get("role") != "assistant" or _identity(turn) is None:
                    self.clear()
                else:
                    ids = [c["id"] for c in turn["tool_calls"]]
                    rest = rows[n + 1:]
                    if (len(rest) != len(ids) or any(row.get("role") != "tool" or row.get("tool_call_id") != cid
                            for row, cid in zip(rest, ids)) or any(not re.fullmatch(r"bird_[0-9]+_[0-9]+", cid) for cid in ids)
                            or any("content" not in row for row in rest)):
                        self.clear()
                    elif self._pending and _identity(turn) == self._pending[0]:
                        self._pairs[n] = self._pending[1]
                    elif self._pending:
                        self.clear()
        self._pending = None
        self._prefix = (len(rows), _hash(rows))
        if not self._pairs:
            return payload
        # The configured 1M window is external. Keep a conservative byte
        # allowance for the full input, metadata and the requested reply.
        if (len(json.dumps(payload, ensure_ascii=False).encode()) + _MAX_BYTES + 32768
                + payload.get("max_tokens", 393216) > 1048576):
            self.clear()
            return payload
        outgoing = list(rows)
        for i, value in self._pairs.items():
            outgoing[i] = {**rows[i], "reasoning_content": value}
        return {**payload, "messages": outgoing}

    def __call__(self, payload, timeout):
        if payload.get("model") != MODEL or payload.get("reasoning_effort") != "high":
            self.clear()
            raise ValueError("Continuity requires a fixed Qwen4 provider and effort.")
        try:
            outgoing = self._bind(payload)
        except (KeyError, TypeError, ValueError, AttributeError, RecursionError, OverflowError):
            self.clear()
            outgoing = payload
        try:
            response = self._send(outgoing, timeout)
        except BaseException:
            self.clear()
            raise
        if self._prefix is None or str(response.get("model")).lower() != MODEL.split(":")[0].lower():
            self.clear()
            return response
        try:
            choice, = response["choices"]
            turn = choice["message"]
            field = turn.get("reasoning_content") or turn.get("reasoning")
            if choice.get("finish_reason") != "tool_calls" or not (key := _identity(turn)):
                self.clear()
            elif isinstance(field, str) and field and not (
                turn.get("reasoning") and turn["reasoning"] != field
            ):
                size = len(field.encode())
                if size <= _MAX_BYTES:
                    prior = sum(len(s.encode()) for s in self._pairs.values())
                    while self._pairs and (prior + size > _MAX_BYTES or len(self._pairs) >= 32):
                        prior -= len(self._pairs.pop(next(iter(self._pairs))).encode())
                    self._pending = (key, field)
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
            self.clear()
        return response

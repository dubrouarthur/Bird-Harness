"""Bound terminal history by the size of the serialized message array.

An assistant and all its receipts are indivisible. A receipt is never reissued
to recover missing text. No reduction changes what was run or its exit status.
"""
import json
from collections import deque
from copy import deepcopy

from birds.harness.terminal_diagnostics import failures


def size(value):
    return len(json.dumps(value, ensure_ascii=True))


def _trim_receipt(content, limit):
    """Keep JSON, exit, timeout and both ends, even for heavily escaped text."""
    row = json.loads(content)
    if row.get("executed") is False:
        minimal = '{"executed":false}'
        if size(minimal) > limit:
            raise ValueError("Insufficient space for non-execution status")
        return minimal
    rc = "returncode" if "returncode" in row else "exit"
    compact = {rc: row[rc], "truncated": True}
    if row.get("timed_out") or row.get("exception_info") == "Timeout":
        compact["timed_out"] = True
    if row.get("exception_info"):
        compact["exception"] = True
    if row.get("capture_incomplete"):
        compact["capture_incomplete"] = True

    def render():
        return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))

    best = render()
    if size(best) > limit:
        raise ValueError("Insufficient space for result status")
    start = row.get("output", row.get("start", row.get("output_head", "")))
    end = row.get("output", row.get("end", row.get("output_tail", "")))
    # Preserve the signal from inside an omitted log, including logs cut
    # here for the first time. Never trade away exit or capture status.
    if row[rc] != 0:
        hints = row.get("diagnostics") or failures(row.get("output", start + "\n" + end))
        for count in range(min(4, len(hints)), 0, -1):
            compact["diagnostics"] = hints[:count]
            candidate = render()
            if size(candidate) <= limit * 2 // 3:
                best = candidate
                break
            compact.pop("diagnostics")
    lo, hi = 1, len(start) if "output" in row else min(len(start), len(end))
    while lo <= hi:
        n = (lo + hi) // 2
        compact.update(head=start[:n // 3], tail=end[-(n - n // 3):])
        text = render()
        if size(text) <= limit:
            best, lo = text, n + 1
        else:
            hi = n - 1
    return best


def _fit(turn, limit):
    """Water-fill across results, reserving short outputs and minimum statuses."""
    sizes = {i: size(m["content"]) for i, m in enumerate(turn) if m["role"] == "tool"}
    spare = limit - size(turn) + sum(sizes.values())
    if not sizes:
        raise ValueError("Message exceeds the transport window")
    remaining = len(sizes)
    for i, n in sorted(sizes.items(), key=lambda pair: pair[1]):
        cap = spare // remaining
        if n > cap:
            value = _trim_receipt(turn[i]["content"], cap)
            turn[i] = {**turn[i], "content": value}
            n = size(value)
        spare -= n
        remaining -= 1


class Window:
    """Track serialized sizes incrementally. Never serialize the whole history to measure it."""

    def __init__(self, base, continuation, capacity):
        self.base = base
        self.field = continuation
        self.capacity = capacity
        self.total = size(base)
        self.groups = deque()
        self.optional = deque()
        self.compacted = self.dropped = self.stripped = 0
        if self.total > capacity:
            raise ValueError("Initial messages exceed the transport window")

    def accepts(self, envelope, commands, *, reserve=256):
        # Before dispatch, reserve room for every status including possible
        # timeout, incomplete capture and an independent delivery reminder.
        required = {k: v for k, v in envelope.items() if k != self.field}
        group = [required, *({"role": "tool", "tool_call_id": k, "content": " " * 152}
                             for k, _ in commands)]
        return size(self.base) + size(group) + reserve <= self.capacity

    def append(self, turn):
        n = size(turn)
        group = [turn, n]
        self.groups.append(group)
        self.total += n
        if self.field and self.field in turn[0]:
            self.optional.append(group)
        while self.total > self.capacity and self.optional:
            packet = self.optional.popleft()
            header = packet[0][0]
            reduced = {k: v for k, v in header.items() if k != self.field}
            change = size(header) - size(reduced)
            packet[0][0] = reduced
            packet[1] -= change
            self.total -= change
            self.stripped += 1
        if self.total <= self.capacity:
            return

        # A large new group should not blindly displace the most recent
        # interaction. Protect it when it uses at most half the free window.
        free = self.capacity - size(self.base)
        reserve = self.groups[-2][1] if len(self.groups) > 1 else 0
        if reserve > free // 2 or not any(m["role"] == "tool" for m in turn):
            reserve = 0
        if group[1] > free - reserve:
            original = list(turn)
            try:
                _fit(turn, free - reserve)
            except ValueError:
                turn[:] = original
                _fit(turn, free)
            self.total -= group[1] - size(turn)
            group[1] = size(turn)
            self.compacted += 1
        while self.total > self.capacity and len(self.groups) > 1:
            self.total -= self.groups.popleft()[1]
            self.dropped += 1
        if self.total > self.capacity:
            raise ValueError("Message exceeds the transport window")

    def messages(self):
        # A provider adapter may annotate or otherwise mutate its input.
        return deepcopy([*self.base, *(m for turn, _ in self.groups for m in turn)])

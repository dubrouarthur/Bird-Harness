"""H166 dispatch for live chat, Office, Studio and the engine's individual MCP calls.

The host keeps the approved tools, their native return objects, and the signed
resume queue. SDK events are transient. Only counters reach the run report.
"""
from __future__ import annotations

from ..releases import ACTIVE
from ..toolresult import ToolResult


class ToolBatch:
    def __init__(self, agent, run, queue, generation, *, release=ACTIVE):
        self.agent = agent
        self.run = run
        self.generation = generation
        self.counts = counts = vars(run).setdefault(f"_{release.state_key}_counts", {})
        self.turn = release.turn(counts)
        self.notices = set()
        self.release = release.key
        # Keep malformed values for the existing validation/repair path. Never
        # convert a malformed argument into an executable empty argument list.
        self.source = list(queue)
        self.slots = []
        for item in self.source:
            data = item.get("arguments")
            slot = {"name": str(item.get("name") or "unknown"),
                    "arguments": data if isinstance(data, dict) else {}}
            if "id" in item:
                slot["id"] = item["id"]
            self.slots.append(slot)
        self.cursor = 0
        self.ok = False
        if any(not isinstance(x["id"], str) for x in self.slots if "id" in x):
            return
        try:
            selected = self.turn.begin(self.slots, generation)
        except (ValueError, TypeError, UnicodeError, RecursionError):
            return
        self.ok = bool(selected) and not self.turn.invalid and len(selected) == len(self.source)
        if self.ok:
            announce = getattr(agent, "_controller_started", None)
            if announce is not None:
                announce()

    def _take(self, item):
        if not self.ok or self.cursor >= len(self.source) or item is not self.source[self.cursor]:
            raise RuntimeError("H166 action order mismatch")
        slot = self.slots[self.cursor]
        self.cursor += 1
        return slot

    def skip(self, item):
        self.turn.skipped(self._take(item))

    def execute(self, item, ctx, side_effects, forced, routed, pre_notes):
        slot = self._take(item)
        step, result = self.agent._guarded_call(
            item["name"], item["arguments"], self.generation, self.run, ctx, side_effects,
            forced, routed, pre_notes,
        )
        # No retry after a lost receipt. A write may already have happened.
        if step.tool != item["name"] or step.generation != self.generation:
            self.ok = False
            raise RuntimeError("H166 receipt mismatch")
        if step.decision == "pause":
            self.counts["pauses"] = self.counts.get("pauses", 0) + 1
        notice = self.turn.observe(slot, step, receipt=step.info if isinstance(step.info, dict) else None)
        if self.turn.invalid:
            self.ok = False
            raise RuntimeError("H166 unresolved action")
        # Guide the next model decision without authorizing another action,
        # mutating the delivery card or stripping a visual review attachment.
        if notice and notice not in self.notices and type(result) in (str, ToolResult):
            self.notices.add(notice)
            text = f"[H{self.release}] {notice} Do not repeat unchanged writes.\n{result}"
            result = ToolResult(text, result.images) if isinstance(result, ToolResult) else text
        return step, result

    def close(self):
        # A handoff or approval interrupts the generation. Undispatched slots
        # never become successes. Only the host can resume a signed remainder.
        while self.cursor < len(self.source):
            self.skip(self.source[self.cursor])
        if not self.turn.commit():
            raise RuntimeError("H166 incomplete tool results")

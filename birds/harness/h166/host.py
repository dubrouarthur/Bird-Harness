"""H166's SDK turn on AskBird's signed, pausable tool transport.

A web worker can disappear between *any* two actions. Only the outstanding queue
and Bird's existing, signed checkpoint cross workers. SDK events/arguments,
provider clients, executable tools and workspace capabilities never do.
"""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

# The existing AskBird transport owns inference, cancellation and metering.
# Never fetch a remote model registry when importing SDK types in a web worker.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from openhands.sdk.event import ActionEvent, AgentErrorEvent, ObservationEvent, UserRejectObservation
from openhands.sdk.llm import Message, MessageToolCall
from openhands.sdk.tool.schema import Action, Observation

from .action_ledger import ActionLedger
from .agent import Agent, _ActionBatch
from .evidence import assess
from .response_dispatch import LLMResponseType, ResponseDispatchMixin, classify_response


class ProjectAction(Action):
    arguments: dict


class ProjectObservation(Observation):
    timeout: bool = False
    incomplete: bool = False
    exit_code: int | None = None


class State:
    security_analyzer = None

    def __init__(self):
        self.blocked = {}
        self.finished = False

    def block_action(self, key, reason):
        self.blocked[key] = reason

    def pop_blocked_action(self, key):
        return self.blocked.pop(key, None)


class ProjectTurn(ResponseDispatchMixin):
    """Use the benchmark dispatcher, action barrier, receipt matcher and ledger.

    Bird's policy executor can pause for approval, so prepare and commit are
    separated by the host queue instead of giving a thread pool a local shell.
    No SDK local workspace or untrusted plugin is ever loaded in the API.
    """

    def __init__(self, counters, *, extended=None):
        if extended is None:
            from ..releases import ACTIVE
            extended = ACTIVE.extended
        self.extended = extended
        self._reviewed = self._review_generation = None
        self.counts = counters
        self.ledger = ActionLedger(self._measure)
        self.pending = {}
        self.open_batch = False
        self.receipts = {}
        self.state = State()
        self.sequence = 0
        self.invalid = False
        self.failed = False

    def _measure(self, row):
        if row["event"] == "action":
            self.counts["actions"] = self.counts.get("actions", 0) + 1
            if row.get("repeat_of"):
                self.counts["repeated"] = self.counts.get("repeated", 0) + 1
        elif row["event"] == "result":
            status = row["status"]
            self.counts[status] = self.counts.get(status, 0) + 1
            self.failed |= status != "returned"
        elif row["event"] == "unmatched_result":
            self.invalid = True

    def _get_action_event(self, call, *, llm_response_id, **_):
        event = ActionEvent(
            tool_name=call.name, tool_call_id=call.id, tool_call=call,
            llm_response_id=llm_response_id, thought=[],
            action=ProjectAction(arguments=json.loads(call.arguments)),
        )
        self.ledger(event)
        return event

    def _emit(self, event):
        if isinstance(event, AgentErrorEvent):
            self.invalid = True
        self.ledger(event)

    def begin(self, calls, generation):
        """Return the executable prefix. Preserve identity for prefetched reads."""
        if self.pending:
            raise RuntimeError("Unsettled H166 batch")
        self.sequence += 1
        self.state = State()
        self.failed = self.invalid = False
        self.receipts = {}
        batch_id = f"web-{generation}-{self.sequence}"
        converted = [
            MessageToolCall(
                id=c.get("id", f"{batch_id}-{i}"), origin="completion",
                name=c["name"], arguments=json.dumps(c.get("arguments") or {}, ensure_ascii=False),
            )
            for i, c in enumerate(calls)
        ]
        message = Message(role="assistant", content=[], tool_calls=converted)
        if classify_response(message) != LLMResponseType.TOOL_CALLS:
            self.invalid = True
            return []
        actions = self._action_events(
            message, SimpleNamespace(id=batch_id), None, self.state, self._emit, None
        )
        if not actions or len(actions) != len(calls):
            # A terminal action mixed with trailing writes is invalid on this
            # transport. Do not silently run any suffix, even after resumption.
            self.invalid = True
            return []
        self.batch, self.actions = _ActionBatch._plan(actions, self.state)
        if self.batch.blocked_reasons:
            self.invalid = True
            return []
        self.pending = {id(c): a for c, a in zip(calls, self.actions, strict=True)}
        self.open_batch = True
        return list(calls)

    def observe(self, call, step, *, receipt=None):
        event = self.pending.pop(id(call), None)
        if event is None or event.tool_name != step.tool:
            self.invalid = True
            return
        guidance = ""
        if step.decision not in ("allow", "confirmed"):
            outcome = UserRejectObservation(
                tool_name=event.tool_name, tool_call_id=event.tool_call_id,
                action_id=event.id, rejection_source="hook", rejection_reason="Policy denied",
            )
        else:
            evidence = assess(step.tool, receipt, extended=self.extended)
            guidance = evidence.guidance
            outcome = ObservationEvent(
                tool_name=event.tool_name, tool_call_id=event.tool_call_id, action_id=event.id,
                observation=ProjectObservation(
                    is_error=bool(step.error or step.flags or evidence.failed),
                    timeout=evidence.timeout, incomplete=evidence.incomplete, exit_code=evidence.code,
                ),
            )
        self.receipts[event.id] = [outcome]
        return guidance

    def after_browser(self, generation, head, page, words):
        """One decision on another requested check before retrying this revision.

        Do not invent a command, change a gate, replay a tool or persist user text.
        A new browser check remains available on the following decision.
        """
        if (not self.extended or not head or head == self._reviewed or page.get("head") != head
                or not page.get("checked") or page.get("ok") or not isinstance(words, str)):
            return
        import re
        if not re.search(r"\b(?:terminal|project_run|shell|ligne de commande|command line)\b", words, re.I):
            return
        if not re.search(r"\b(?:ex[ée]cute[rz]?|lance[rz]?|run|execute|invoke)\b", words, re.I):
            return
        if re.search(r"\b(?:never|not|no|don't|don’t|without|avoid|sans|pas|jamais|interdit)\b", words, re.I):
            return
        self._reviewed, self._review_generation = head, generation

    def next_tools(self, tools, generation, head, last_run):
        """Do not modify the approved tool set. Adjust one model view only."""
        if (not self.extended or not head or self._reviewed != head or generation != self._review_generation
                or (last_run or {}).get("head") == head):
            return tools
        names = [entry.get("function", {}).get("name") for entry in tools]
        if "project_run" not in names or "check_page" not in names:
            return tools
        return [entry for entry, name in zip(tools, names, strict=True) if name != "check_page"]

    def skipped(self, call):
        # An explicit refusal in the host loop is a terminal observation too.
        if id(call) in self.pending:
            self.observe(call, SimpleNamespace(tool=call["name"], decision="rejected"))

    @staticmethod
    def _mark_conversation_finished(state):
        state.finished = True

    @staticmethod
    def _check_iterative_refinement(conversation, event):
        # The versioned page/command gates are applied later by Loop._gate.
        return False, None

    def commit(self):
        self.batch._collect(self.actions, [self.receipts.get(a.id, []) for a in self.actions])
        Agent._commit_batch(self, self, self.actions, self.batch, self._emit)
        self.open_batch = False
        if self.pending or self.invalid:
            self.counts["unmatched"] = self.counts.get("unmatched", 0) + 1
            return False
        return True

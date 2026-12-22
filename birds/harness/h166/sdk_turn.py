"""One real synchronous SDK step, with Bird's model transport and signed executor.

Only data crosses this boundary. No local SDK workspace, shell, token, MCP
server or user-configured plugin is created. The step can propose actions,
never execute them. The host can suspend the proposal for approval and drop
this entire object before another worker resumes the signed queue.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

# First imports may come from tool-free chat before the project adapter.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from openhands.sdk.context.view import View
from openhands.sdk.conversation.secret_registry import SecretRegistry
from openhands.sdk.event import ActionEvent, MessageEvent
from openhands.sdk.llm import LLM, Message, MessageToolCall, TextContent
from openhands.sdk.llm.call_context import LLMCallContext
from pydantic import PrivateAttr

from .agent import Agent
from .decision import decode, project_request
from .host import ProjectAction


class _Row(Message):
    # Reconnect the SDK projection to the original, host-private attachment,
    # observation and call-id fields without passing them through a text codec.
    _index: int = PrivateAttr()


class _Conversation:
    on_stream = None

    def __init__(self, rows):
        self.rows = rows
        self.events = []
        self.state = self
        self.secret_registry = SecretRegistry()
        self.security_analyzer = None
        self.last_user_message_id = None
        for index, row in enumerate(rows):
            role, text = row["role"], row.get("content")
            message = _Row(role=role, content=[TextContent(text=text if isinstance(text, str) else "")])
            message._index = index
            if role == "user" and (set(row) - {"role", "content"} or not isinstance(text, str)):
                message.name = "attached"  # never combine an attachment with an adjacent user turn
            event = MessageEvent(source="agent" if role == "assistant" else "user", llm_message=message)
            self.events.append(event)
            if role == "user":
                self.last_user_message_id = event.id
        self.view = View(events=self.events)

    def active_branch(self):
        # Pending capabilities never come from the transcript. The signed
        # queue is checked and drained by Cycle before this view is built.
        return self.events

    def pop_blocked_message(self, user):
        return None  # a blocked turn is not admitted by the host

    def get_llm_call_context(self):
        return LLMCallContext()

    def project(self, messages):
        for msg in messages:
            text = "\n".join(part.text for part in msg.content)
            if isinstance(msg, _Row):
                row = self.rows[msg._index]
                yield {**row, "content": text} if isinstance(row.get("content"), str) else row
            else:
                # The SDK can append a trailing-user nudge. Never grant a
                # generated message authority to add a capability or tool.
                if msg.role != "user" or msg.tool_calls:
                    raise RuntimeError("Unexpected SDK history event")
                yield {"role": "user", "content": text}


class _Transport(LLM):
    _send = PrivateAttr(default=None)

    def resolve_runtime_metadata(self, *args, **kwargs):
        # Already resolved by the authenticated host. No provider discovery.
        return None

    def generate(self, *, messages, tools, **kwargs):
        return self._send(messages, tools)


class _Agent(Agent):
    """Use Agent.step, its native preparation, dispatch and completion handlers."""
    _offered: dict = PrivateAttr(default_factory=dict)
    _proposed: list = PrivateAttr(default_factory=list)

    @property
    def tools_map(self):
        return self._offered

    def _get_action_event(self, call, *, llm_response_id, **kwargs):
        return ActionEvent(tool_name=call.name, tool_call_id=call.id, tool_call=call, thought=[],
                           llm_response_id=llm_response_id,
                           action=ProjectAction(arguments=json.loads(call.arguments)))

    def _requires_user_confirmation(self, state, action_events, on_event=None):
        # Always stop here. Bird's approval layer is authoritative even for
        # reads. The exact proposed batch goes through the normal validator.
        self._proposed.extend(action_events)
        return True

    def _execute_actions(self, *args, **kwargs):
        raise RuntimeError("Only the signed Bird executor may perform actions")


class Driver:
    def __init__(self):
        self.engine = _Agent(llm=_Transport(usage_id="agent", model="openai/bird"), tools=[])
        self.steps = 0

    def step(self, agent, rows, tools, render, think, *, send_chat=None, **options):
        convo = _Conversation(rows)
        engine = self.engine
        engine._offered = {t["function"]["name"]: t for t in tools or ()}
        if len(engine._offered) != len(tools or ()):
            raise ValueError("Duplicate tool schema")
        emitted = []
        result = None

        def send(messages, offered):
            nonlocal result
            if result is not None:
                raise RuntimeError("Duplicate generation in a single SDK step")
            view = list(convo.project(messages))
            if send_chat is None:
                prompt = render(agent.tok, view, offered, think)
                out, stream = project_request(agent, prompt, think, **options)
            else:
                out, stream = send_chat(view, offered)
            decision = decode(out, think, agent.cfg.max_calls_per_step)
            raw_calls = decision.parsed.get("tool_calls") or []
            if any(not isinstance(item, dict) or not isinstance(item.get("name"), str)
                   or not item["name"].strip() or not isinstance(item.get("arguments", {}), dict)
                   or ("id" in item and not isinstance(item["id"], str)) for item in raw_calls):
                decision = replace(decision, broken=True, parse_error=True, native=None,
                                   parsed={"content": "", "reasoning": "", "tool_calls": []})
            result = out, stream, decision
            response_id = uuid4().hex
            calls = []
            if not (decision.broken or decision.parse_error):
                for i, call in enumerate(decision.parsed.get("tool_calls") or []):
                    calls.append(MessageToolCall(
                        id=call.get("id", f"{response_id}-{i}"), origin="completion", name=call["name"],
                        arguments=json.dumps(call.get("arguments") or {}, ensure_ascii=False),
                    ))
            text = decision.parsed.get("content") or ""
            return SimpleNamespace(id=response_id, message=Message(
                role="assistant", content=[TextContent(text=text)] if text else [], tool_calls=calls or None))

        engine.llm._send = send
        try:
            engine.step(convo, emitted.append)
            if result is None:
                raise RuntimeError("SDK returned without a decision")
            out, stream, decision = result
            original = decision.parsed.get("tool_calls") or []
            if original:
                actions = engine._proposed
                if len(actions) != len(original) or any(
                    a.tool_name != c["name"] or a.action.arguments != (c.get("arguments") or {})
                    for a, c in zip(actions, original, strict=True)
                ):
                    decision = replace(decision, broken=True, parse_error=True, native=None,
                                       parsed={"content": "", "reasoning": "", "tool_calls": []})
                else:
                    decision = replace(decision, parsed={**decision.parsed, "tool_calls": [
                        {**c, "name": a.tool_name, "arguments": a.action.arguments}
                        for a, c in zip(actions, original, strict=True)
                    ]})
            elif not any(isinstance(ev, MessageEvent) and ev.source == "agent" for ev in emitted):
                raise RuntimeError("SDK did not accept the provider response")
            self.steps += 1
            return out, stream, decision
        finally:
            engine.llm._send = None
            engine._offered.clear()
            engine._proposed.clear()

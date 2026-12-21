"""Matched single-tool chat for an isolated, metered host.

The host binds a single provider, enforces spend and network permissions, and
grades the result. No API key, automatic retry or alternative model here.
"""
import time
from dataclasses import dataclass

from birds.harness.terminal_agent import solve


@dataclass(frozen=True)
class ChatRoute:
    """One model and optional explicit output allowance for BOTH sides of a comparison."""

    model: str
    max_tokens: int | None = None

    def __post_init__(self):
        if (type(self.model) is not str or not self.model.strip() or not self.model.isprintable()
                or (self.max_tokens is not None and (type(self.max_tokens) is not int or self.max_tokens < 1))):
            raise ValueError("Invalid host model or output allowance")

    def project(self, request, *, alias):
        """Apply the shared model route. Fail on sampling or output-budget drift."""
        allowed = {"model", "messages", "tools", "reasoning_effort", "max_tokens", "max_completion_tokens"}
        if (set(request) - allowed or request.get("model") != alias
                or request.get("reasoning_effort") != "high"
                or not isinstance(request.get("messages"), list) or not request["messages"]
                or not isinstance(request.get("tools"), list) or len(request["tools"]) != 1):
            raise ValueError("Unmatched chat settings")
        for key in ("max_tokens", "max_completion_tokens"):
            if key in request and (type(request[key]) is not int or request[key] != self.max_tokens):
                raise ValueError("Unmatched output allowance")
        body = dict(model=self.model, messages=request["messages"], tools=request["tools"],
                    reasoning_effort="high")
        if self.max_tokens is not None:
            body["max_tokens"] = self.max_tokens
        return body


class Usage:
    """Non-overlapping 20-call intervals, including rejected and final turns."""

    def __init__(self):
        self.blocks = []
        self.calls = 0

    def add(self, response):
        usage = response.get("usage")
        if not isinstance(usage, dict):
            raise ValueError("Missing usage")
        inp, out = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if any(type(n) is not int or n < 0 for n in (inp, out)):
            raise ValueError("Invalid usage")
        if self.calls % 20 == 0:
            self.blocks.append(dict(first=self.calls + 1, calls=0, input=0, output=0,
                                    reasoning=0, detailed_calls=0, longest=0))
        b = self.blocks[-1]
        b["calls"] += 1
        self.calls += 1
        b["input"] += inp
        b["output"] += out
        b["longest"] = max(out, b["longest"])
        parts = usage.get("completion_tokens_details")
        value = parts.get("reasoning_tokens") if isinstance(parts, dict) else None
        if type(value) is int and 0 <= value <= out:
            b["reasoning"] += value
            b["detailed_calls"] += 1


def solve_matched(task, *, route, send, execute, sandbox_platform, seconds, max_steps,
                  window_chars, timeout_guidance, review_checks=None):
    """Run Bird with the mini 2.4.6 Linux profile and no implicit output cap.

    send(body, seconds_left) returns a single *metered* Chat Completions
    response. Reserve/settle in the host, including rejected responses.
    execute must always run in the target sandbox and enforce its permissions.
    """
    if type(route) is not ChatRoute or not callable(send) or not callable(execute):
        raise ValueError("Missing host capabilities")
    if type(seconds) not in (int, float) or not 0 < seconds < float("inf"):
        raise ValueError("Invalid deadline")
    end = time.monotonic() + seconds
    totals = Usage()

    def query(messages, tools):
        # Projection from a fresh Window copy. Never forward provider metadata
        # from a response. Reproduce LiteLLM's empty placeholder only.
        for m in messages:
            if m["role"] == "assistant":
                m["provider_specific_fields"] = {"refusal": None}
        body = route.project(dict(model=route.model, messages=messages, tools=tools,
                                  reasoning_effort="high"),
                             alias=route.model)
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Chat deadline expired")
        response = send(body, remaining)
        if not isinstance(response, dict):
            raise ValueError("Missing provider response")
        totals.add(response)
        if str(response.get("model", "")).casefold() not in (
            route.model.casefold(), route.model.split(":", 1)[0].casefold()
        ):
            raise ValueError("Provider model changed")
        choices = response.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise ValueError("Expected one provider choice")
        message = choices[0].get("message")
        if isinstance(message, dict) and message.get("refusal"):
            raise ValueError("Provider refused the request")
        return choices[0]

    result = solve(task, query=query, execute=execute, profile="mini-2.4.6",
                   sandbox_platform=sandbox_platform, max_steps=max_steps,
                   seconds=seconds, window_chars=window_chars, continuation="reasoning_content",
                   timeout_guidance=timeout_guidance, review_checks=review_checks)
    if result["calls"] != totals.calls:
        raise RuntimeError("Request accounting mismatch")
    result["usage_blocks"] = totals.blocks
    return result

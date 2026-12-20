"""Matched transport for the isolated Qwen4 trial, both arms use this code.

No model output or private context is logged. Preserve per-call token counts,
never pass arbitrary provider metadata into the controller. A non-tool turn
does not participate in the experiment. No retry or model routing here.
"""

MODEL = "Qwen/Qwen4-35B-A3B:pearl-research"
REVISION = "dfc4e673af6b2fa6427795b2d4f55891f87a3bfc"


def response(d):
    if str(d.get("model", "")).lower() != MODEL.split(":")[0].lower():
        raise ValueError("model mismatch")
    (c,) = d["choices"]
    m = c["message"]
    keys = {"role", "content", "tool_calls"}
    if c["finish_reason"] == "tool_calls":
        keys.update(("reasoning", "reasoning_content"))
    msg = {k: m[k] for k in keys if k in m}
    u = d["usage"]
    usage = {
        k: u[k]
        for k in ("prompt_tokens", "completion_tokens", "cached_tokens")
        if type(u.get(k)) is int and u[k] >= 0
    }
    detail = u.get("prompt_tokens_details")
    if isinstance(detail, dict) and type(detail.get("cached_tokens")) is int:
        usage["prompt_tokens_details"] = {"cached_tokens": detail["cached_tokens"]}
    return {
        "model": d["model"],
        "usage": usage,
        "choices": [{"message": msg, "finish_reason": c["finish_reason"]}],
    }


def observe(counters, payload):
    if payload.get("model") != MODEL or payload.get("reasoning_effort") != "high":
        raise ValueError("different route")
    rows = [r for r in payload["messages"] if "reasoning_content" in r]
    if not all(r.get("role") == "assistant" and r.get("tool_calls") for r in rows):
        raise ValueError("state not bound to tool")
    if rows:
        counters["linked_requests"] += 1
        counters["linked_turns"] += len(rows)

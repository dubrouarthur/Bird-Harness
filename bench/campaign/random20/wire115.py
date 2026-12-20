"""Host-only diagnostic ablation. Nothing here changes the agent or grader.

Freeze the model route, effort, hard alarm, snapshot and network in both arms.
Pass the host's monotonic deadline and numeric usage together in the wired arm.
Never substitute either arm for a scheduled first attempt.
"""
WIRE_ROUTE = "Qwen/Qwen4-35B-A3B:pearl-research"


def trial_reply(response, *, wired):
    if str(response.get("model", "")).lower() != WIRE_ROUTE.split(":")[0].lower():
        raise ValueError("model mismatch")
    (choice,) = response["choices"]
    message = {k: v for k, v in choice["message"].items() if k in ("role", "content", "tool_calls")}
    reply = {"choices": [{"finish_reason": choice["finish_reason"], "message": message}]}
    if not wired:
        return reply
    source = response["usage"]
    usage = {k: source[k] for k in ("prompt_tokens", "completion_tokens")}
    if any(type(n) is not int or n < 0 for n in usage.values()):
        raise ValueError("bad token counter")
    nested = source.get("prompt_tokens_details")
    cached = [source.get("cached_tokens"), nested.get("cached_tokens") if isinstance(nested, dict) else None]
    valid = {n for n in cached if type(n) is int and 0 <= n <= usage["prompt_tokens"]}
    if len(valid) == 1:
        usage["cached_tokens"] = valid.pop()
    reply["usage"] = usage
    return reply


def trial_options(now, seconds, *, wired):
    from math import isfinite
    if not (type(now) in (float, int) and isfinite(now) and now >= 0
            and type(seconds) is int and 0 < seconds and now + seconds < 1e15):
        raise ValueError("bad host clock")
    return {"delivery_deadline": now + seconds} if wired else {}

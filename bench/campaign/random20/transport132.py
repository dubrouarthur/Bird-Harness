"""Install a strict response projection in the internal Qwen launcher, with no execution.

Instrument only new pairs. This fixes neither old grades nor missing trials.
The original alarm, endpoint, inference parameters, worker and grader stay intact.
"""

import inspect
import textwrap

HISTORICAL = (
    "   c=d['choices'][0]\n"
    "   return {'choices':[{'finish_reason':c['finish_reason'],'message':"
    "{k:x for k,x in c['message'].items() if k in ('role','content','tool_calls')}}]}"
)


def project132(response, counters):
    # The HF parent already checks route, cost and model. Keep the controller's
    # decoding decisions without forwarding any legacy function arguments.
    if type(counters) is not bool:
        raise ValueError("specify the measurement arm")
    (choice,) = response["choices"]
    message = choice["message"]
    outgoing = {
        k: message[k] for k in ("role", "content", "tool_calls") if k in message
    }
    if message.get("function_call") is not None:
        outgoing["function_call"] = bool(message["function_call"])
    result = {
        "choices": [{"finish_reason": choice.get("finish_reason"), "message": outgoing}]
    }
    if counters:
        usage = response["usage"]
        totals = {k: usage[k] for k in ("prompt_tokens", "completion_tokens")}
        if any(type(n) is not int or n < 0 for n in totals.values()):
            raise ValueError("unexpected counter")
        nested = usage.get("prompt_tokens_details")
        both = [
            usage.get("cached_tokens"),
            nested.get("cached_tokens") if isinstance(nested, dict) else None,
        ]
        valid = {
            n for n in both if type(n) is int and 0 <= n <= totals["prompt_tokens"]
        }
        if len(valid) == 1:
            totals["cached_tokens"] = valid.pop()
        result["usage"] = totals
    return result


def install(source, *, counters):
    """Match one exact legacy tail. Refuse duplicates, partial matches and re-installation."""
    if type(counters) is not bool:
        raise ValueError("explicit counters arm required")
    before, marker, after = source.partition(HISTORICAL)
    if (
        not marker
        or not before.endswith("\n")
        or (after and not after.startswith("\n"))
    ):
        raise ValueError("unrecognized projection")
    if HISTORICAL in after or "project132" in source:
        raise ValueError("ambiguous projection")
    definition = textwrap.indent(inspect.getsource(project132), "   ")
    return before + definition + f"   return project132(d, {counters})" + after


def trace_counts132(path):
    """Count observed dispatches including errors. No text, command, argument or ID is returned."""
    import json

    try:
        with path.open("rb") as stream:
            raw = stream.read(16_000_001)
        if len(raw) > 16_000_000:
            return {"trace_counts_unavailable": 1}
        trace = json.loads(raw)
        if trace["schema_version"] != "ATIF-v1.8":
            return {"trace_counts_unavailable": 1}
        counts = {"trace_output_calls": 0, "trace_plan_calls": 0, "trace_run_calls": 0}
        for step in trace["steps"]:
            actions = step.get("tool_calls", [])
            results = step.get("observation", {}).get("results", [])
            if len(actions) != len(results):
                raise ValueError("unmatched observation")
            for action, observation in zip(actions, results, strict=True):
                if (
                    not action["tool_call_id"]
                    or action["tool_call_id"] != observation["source_call_id"]
                ):
                    raise ValueError("unmatched action")
                key = {
                    "project_output": "trace_output_calls",
                    "todo_write": "trace_plan_calls",
                    "project_run": "trace_run_calls",
                }.get(action["function_name"])
                if key:
                    counts[key] += 1
        return counts
    except (OSError, KeyError, ValueError, TypeError, RecursionError, AttributeError):
        return {"trace_counts_unavailable": 1}


def instrument(source):
    """Read the ATIF file before it expires. Do not mix host counters with grading or tool RPC."""
    done = "    m['counters']=outcome['work_counters']\n"
    trigger = "   if any(x.get('function',{}).get('name')=='project_commit' for x in data.get('tools',[])):m['submit_offered']=1\n"
    path = "trajectory=P(d)/'t.json'"
    if (
        source.count(done) != 1
        or source.count(trigger) != 1
        or source.count(path) != 1
        or source.count("return project132(d, ") != 1
        or "trace_counts132" in source
    ):
        raise ValueError("unexpected launcher")
    definition = textwrap.indent(inspect.getsource(trace_counts132), "    ")
    source = source.replace(
        done, done + definition + "    m.update(trace_counts132(P(d)/'t.json'))\n"
    )
    return source.replace(
        trigger,
        trigger
        + (
            "   if any(x.get('function',{}).get('name')=='project_output' for x in data.get('tools',[])):\n"
            "    m['requests_offering_output']=m.get('requests_offering_output',0)+1\n"
        ),
    )

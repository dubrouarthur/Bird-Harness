"""Aggregate observed actions at host shutdown, before the ephemeral ATIF is deleted.
Missing observations are not imputed. No commands, arguments, source lines or IDs leave the host.
"""

import inspect
import textwrap


def phase_counts134(trace):
    import re
    from collections import Counter

    unknown = {"phase_unavailable": 1}
    try:
        # Count tool-bearing turns, including errors, as in the public action study.
        # Edits use native proposals with a matched observation. Do not infer writes
        # through arbitrary shell commands or interpret success from stdout.
        rows = []
        seen = set()
        for step in trace["steps"]:
            actions = step.get("tool_calls", [])
            results = step.get("observation", {}).get("results", [])
            if len(actions) != len(results):
                return unknown
            if not actions:
                continue
            turn = Counter(turns=1)
            for act, obs in zip(actions, results, strict=True):
                key = act["tool_call_id"]
                if not isinstance(key, str) or not key or key in seen or key != obs["source_call_id"]:
                    return unknown
                seen.add(key)
                name = act["function_name"]
                text = obs["content"]
                if not isinstance(text, str) or not isinstance(name, str):
                    return unknown
                turn["actions"] += 1
                turn["error"] += text.startswith("Error: ")
                if name in ("project_edit", "project_write"):
                    turn["edit"] += 1
                elif name == "project_read":
                    turn["read"] += 1
                    # Count only complete, consistent numbering. A clipped first
                    # line or invalid receipt is not a full page.
                    match = re.fullmatch(r"Total lines: ([1-9][0-9]{0,6})", text.partition("\n")[0])
                    args = act.get("arguments")
                    if not match or not isinstance(args, dict) or "[line clipped" in text:
                        continue
                    first = args.get("start", 1)
                    total = int(match[1])
                    last = args.get("to_line", total)
                    if type(first) is not int or type(last) is not int or not 1 <= first <= min(total, last):
                        continue
                    lines = text.split("\n")[1:]
                    if not 1 <= len(lines) <= 384:
                        continue
                    more = lines[-1].startswith("Next page: project_read start=")
                    if more or lines[-1].startswith("Range complete."):
                        lines.pop()
                    if not lines or any(not s.startswith(f"{n}: ") for n, s in enumerate(lines, first)):
                        continue
                    end = first + len(lines) - 1
                    if end > min(total, last) or more != (end < min(total, last)):
                        continue
                    turn["page"] += 1
                    turn["more"] += more
                    turn["wide"] += len(lines) > 199
                elif name == "project_run":
                    turn["shell"] += 1
            rows.append(turn)
        if not rows:
            return unknown
        edits = [i for i, t in enumerate(rows) if t["edit"]]
        result = {"phase_no_edit": int(not edits)}
        groups = [("all", rows)]
        if edits:
            groups.extend([("before", rows[:edits[0]]), ("between", rows[edits[0]:edits[-1]+1]),
                           ("after", rows[edits[-1]+1:])])
        for group, turns in groups:
            result["phase_" + group] = {
                k: sum(t[k] for t in turns)
                for k in ("turns", "actions", "read", "edit", "shell", "error", "page", "more", "wide")
            }
        return result
    except (ValueError, KeyError, TypeError, RecursionError, AttributeError):
        return unknown


def instrument(source):
    """Call after transport132.instrument. This does not start or fund a job."""
    start = "    def trace_counts132(path):"
    if source.count(start) != 1 or "phase_counts134" in source:
        raise ValueError("unexpected launcher")
    pre, tail = source.split(start)
    # Only the existing projection is eligible, never a second JSON load or a second score.
    needle = "            return counts\n        except (OSError, KeyError, ValueError, TypeError, RecursionError, AttributeError):"
    if tail.count(needle) != 1:
        raise ValueError("unrecognized projection")
    definition = textwrap.indent(inspect.getsource(phase_counts134), "    ")
    return pre + definition + start + tail.replace(needle, "            counts.update(phase_counts134(trace))\n" + needle)

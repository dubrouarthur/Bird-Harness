"""Compare first test markers, never store model text, commands or outputs."""
import csv
import inspect
import json
import re
import sys
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor

from random20 import events121, phase134, signals121, study121

# Exactly the historical host's looks_test / first_test_like marker. This is
# intentionally a mention detector, even for grep, source strings or help.
MENTION = re.compile(r"\b(?:go test|pytest|vitest|npm test|pnpm test|jest|cargo test)\b")
FIELDS = ["sha256", "turns", "mentions", "commands", "first_mention", "first_command",
          "last_mention", "last_command", "mention_only", "command_only"]


def _counts(steps, shells, mention_pattern, suite_pattern):
    counts = dict.fromkeys(("turns", "mentions", "commands", "first_mention", "first_command",
                            "last_mention", "last_command", "mention_only", "command_only"), 0)
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        counts["turns"] += 1
        for tool in tools:
            name = str(tool.get("function_name", "")).lower()
            args = tool.get("arguments")
            if name not in shells or not isinstance(args, dict):
                continue
            cmd = args.get("cmd", args.get("command"))
            if not isinstance(cmd, str):
                continue
            mention = bool(mention_pattern.search(cmd))
            command = bool(suite_pattern.search(cmd))
            counts["mention_only"] += mention and not command
            counts["command_only"] += command and not mention
            for key, found in (("mention", mention), ("command", command)):
                if found:
                    counts[key + "s"] += 1
                    counts["first_" + key] = counts["first_" + key] or counts["turns"]
                    counts["last_" + key] = counts["turns"]
    return counts


def measure(steps):
    return _counts(steps, events121.SHELLS, MENTION, signals121.SUITE)


def instrument(source):
    """Add two comparable counters at shutdown, never change the verifier or model input."""
    anchor = "    def trace_counts132(path):"
    call = "            counts.update(phase_counts134(trace))\n"
    if (source.count(anchor) != 1 or source.count(call) != 1
            or "_markers136" in source or "test_markers136" in source):
        raise ValueError("unexpected observer")
    helper = inspect.getsource(_counts).replace("def _counts(", "def _markers136(")
    source = source.replace(anchor, textwrap.indent(helper, "    ") + anchor)
    # Never reinterpret a rejected, mismatched or unavailable trace as zero tests.
    return source.replace(call, call + (
        "            if 'phase_all' in counts:\n"
        "                import re\n"
        "                counts['test_markers136'] = _markers136(\n"
        "                    trace['steps'], {'project_run'}, "
        f"re.compile({MENTION.pattern!r}), re.compile({signals121.SUITE.pattern!r}))\n"
    ))


def fetch(item):
    row, trial = item
    for attempt in range(3):
        try:
            raw = events121.a.fetch(trial)
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if events121.HASH(raw) != row["sha256"]:
        raise ValueError("unmatched trajectory")
    counts = measure(json.loads(raw)["steps"])
    if counts["turns"] != row["turns"]:
        raise ValueError("turn mismatch")
    return dict(sha256=row["sha256"], **counts)


def panel():
    return {(r["harness"], r["slot"], r["attempt"]): r for r in study121.load()
            if r["harness"] in phase134.PEERS and r["slot"] in phase134.SLOTS}


def entries():
    expected = panel()
    pairs = {}
    for slot, trial in events121.rows():
        key = trial["harness"], slot, int(trial["attempt"])
        if key not in expected:
            continue
        if key in pairs or trial["benchmark"] != "deep-swe" or (
                trial["verdict"] == "pass") != bool(expected[key]["passed"]):
            raise ValueError("trial identity")
        pairs[key] = expected[key], trial
    if set(pairs) != set(expected) or len(pairs) != 165:
        raise ValueError("incomplete panel")
    return [pairs[k] for k in sorted(pairs)]


if __name__ == "__main__":
    items = entries()
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    with ThreadPoolExecutor(5) as pool:
        for row in pool.map(fetch, items):
            writer.writerow(row)
            sys.stdout.flush()

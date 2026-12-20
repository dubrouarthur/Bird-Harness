"""Public action order after the last edit. No text, shell commands or solutions exported."""
import csv
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from random20 import events121 as events
from random20 import signals121 as signals
from random20 import study121

FIELDS = ["edited", "selected", "filtered", "direct", "mixed", "filtered_green", "direct_green",
          "seen_failure", "unclassified", "direct_after_filter", "selectors", "unfiltered_same"]
# Conservative display-only classification. No inference about pipefail, exit codes or coverage.
PLAIN = re.compile(r"[a-zA-Z0-9_./:=,+@% \t-]+")
FILTER = re.compile(r"[ \t]*\|[ \t]*(?:head|tail|grep|rg|awk|sed)\b")


def measure(steps):
    checks = []
    edited = False
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        classified = [events.classify(t) for t in tools]
        if any("edit" in tags for tags, _ in classified):
            edited = True
            checks.clear()
            continue
        if not edited:
            continue
        obs = (step.get("observation") or {}).get("results") or []
        mapping = {o["source_call_id"]: o for o in obs if o.get("source_call_id")}
        for t, (_, cmd) in zip(tools, classified, strict=True):
            matches = list(signals.SUITE.finditer(cmd))
            if len(matches) != 1:
                continue
            match = matches[0]
            line = cmd[match.start():match.end()].strip()
            rest = cmd[match.end():]
            # SUITE stops at '&' in a common stderr redirect.
            if line.endswith(" 2>") and rest.startswith("&1"):
                line, rest = line[:-3], rest[2:]
            style = "filtered" if FILTER.match(rest) else (
                "direct" if match.start() == 0 and not rest.strip() and PLAIN.fullmatch(line) else "unclassified")
            result = mapping.get(t.get("tool_call_id"))
            if not result and len(tools) == len(obs) == 1 and not obs[0].get("source_call_id"):
                result = obs[0]
            text = (result or {}).get("content")
            text = text if isinstance(text, str) else ""
            failure = bool(signals.FAILED.search(text))
            green = not failure and bool(signals.OK.search(text))
            selector = " ".join(line.split()) if match.start() == 0 and PLAIN.fullmatch(line) else ""
            checks.append((style, selector, failure, green))
    seen = set()
    flags = set()
    for style, key, bad, good in checks:
        if style == "direct" and "filtered" in flags:
            flags.add("direct_after_filter")
            if key and key in seen:
                flags.add("unfiltered_same")
        if style == "filtered" and key:
            seen.add(key)
        flags.add(style)
        if bad:
            flags.add("seen_failure")
        if good:
            flags.add(style + "_green")
    out = {k: int(k in flags) for k in FIELDS}
    out.update(edited=int(edited), selected=int(bool(checks)), mixed=int({"direct","filtered"} <= flags),
               selectors=len({k for _, k, _, _ in checks if k}))
    return out


def fetch(pair):
    digest, trial = pair
    for attempt in range(3):
        try:
            raw = events.a.fetch(trial)
            break
        except (ValueError, OSError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if events.HASH(raw) != digest:
        raise ValueError("unmatched trajectory")
    return dict(sha256=digest, **measure(json.loads(raw)["steps"]))


if __name__ == "__main__":
    table = {(r["harness"], r["slot"], r["attempt"]): r["sha256"] for r in study121.load()}
    selected = [(table[t["harness"], i, int(t["attempt"])], t) for i, t in events.rows()
                if t["benchmark"] == "deep-swe"]
    if len(selected) != 396:
        raise ValueError("incomplete")
    out = csv.DictWriter(sys.stdout, fieldnames=["sha256", *FIELDS], lineterminator="\n")
    out.writeheader()
    with ThreadPoolExecutor(5) as pool:
        for record in pool.map(fetch, selected):
            out.writerow(record)
            sys.stdout.flush()

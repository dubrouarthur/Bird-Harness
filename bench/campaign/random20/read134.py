"""Count complete numbered rows in public DeepSeek read observations only.

From the repository root with PYTHONPATH=bench:bench/campaign, run this script
to regenerate read134.csv on stdout. Only pinned public files are requested.
Neither model text nor tool arguments, file names or observations are exported.
"""

import csv
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from random20 import events121 as events
from random20 import study121

FIELDS = (
    "reads",
    "linked",
    "numbered",
    "default_limit",
    "chars_8192",
    "rows",
    "max_rows",
    "over_199",
    "over_199_default",
    "over_199_closed",
    "over_199_chars_8192",
    "over_256",
    "over_300",
    "over_384",
)
ROW = re.compile(r"(?m)^([1-9][0-9]{0,9}): [^\n]*\n")


def measure(steps):
    """Exclude a final partial row. Require one contiguous, numbered range."""
    counts = Counter()
    for step in steps:
        results = (step.get("observation") or {}).get("results") or []
        by_id = {}
        for result in results:
            source = result.get("source_call_id")
            if source:
                by_id[source] = None if source in by_id else result.get("content")
        for call in step.get("tool_calls") or []:
            if call.get("function_name") != "read":
                continue
            counts["reads"] += 1
            args = call.get("arguments")
            default = isinstance(args, dict) and "limit" not in args
            counts["default_limit"] += default
            content = by_id.get(call.get("tool_call_id"))
            if not isinstance(content, str):
                continue
            counts["linked"] += 1
            counts["chars_8192"] += len(content) == 8192
            lines = list(ROW.finditer(content))
            if not lines or any(
                left.end() != right.start() or int(left[1]) + 1 != int(right[1])
                for left, right in zip(lines, lines[1:])
            ):
                continue
            n = len(lines)
            counts["numbered"] += 1
            counts["rows"] += n
            counts["max_rows"] = max(n, counts["max_rows"])
            for cap in (199, 256, 300, 384):
                counts[f"over_{cap}"] += n > cap
            if n > 199:
                counts["over_199_default"] += default
                counts["over_199_closed"] += content.rstrip().endswith("</content>")
                counts["over_199_chars_8192"] += len(content) == 8192
    return {field: counts[field] for field in FIELDS}


def selected():
    """Fetch one public index and one trial table, then verify every selected row."""
    panel = {
        row["task"]: int(row["slot"])
        for row in events.table(events.checked_read_panel())
        if row["benchmark"] == "deep-swe" and row["attempt"] == "1"
    }
    name = "deepseek-harness"
    expected = {
        (r["slot"], r["attempt"]): r
        for r in study121.load()
        if r["harness"] == name and r["slot"] in panel.values()
    }
    index = json.loads(events.checked_read(events.INDEX, events.SHA, 1_000_000))
    (cell,) = [
        c
        for c in index["cells"]
        if c["harness"] == name
        and c["benchmark"] == "deep-swe"
        and c["effort"] == "high"
        and c["model"] == events.MODEL
    ]
    path = cell["path"] + "trials.csv"
    meta = index["files"][path]
    trials = events.table(events.checked_read(path, meta["sha256"], meta["bytes"]))
    pairs = []
    for trial in trials:
        slot = panel.get(trial["task"])
        if slot is None or trial["attempt"] not in ("1", "2", "3"):
            continue
        row = expected[slot, int(trial["attempt"])]
        if (
            any(trial[k] != cell[k] for k in ("harness", "model", "effort", "benchmark"))
            or trial["provider"] != "hf-endpoint"
            or trial["verdict"] != ("pass" if row["passed"] else "fail")
        ):
            raise ValueError("unmatched trial")
        pairs.append((row, trial))
    if len(pairs) != 33 or len({r["sha256"] for r, _ in pairs}) != 33:
        raise ValueError("incomplete panel")
    return sorted(pairs, key=lambda x: (x[0]["attempt"], x[0]["slot"]))


def fetch(pair):
    row, trial = pair
    for attempt in range(3):
        try:
            raw = events.a.fetch(trial)
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise ValueError("public file unavailable") from None
            time.sleep(2**attempt)
    if events.HASH(raw) != row["sha256"]:
        raise ValueError("unmatched trajectory")
    measured = measure(json.loads(raw)["steps"])
    return {"sha256": row["sha256"], **measured}


def main():
    pairs = selected()
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(fetch, pairs))
    writer = csv.DictWriter(sys.stdout, fieldnames=["sha256", *FIELDS], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()

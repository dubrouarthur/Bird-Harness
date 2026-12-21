"""Count public search *actions* only. No command, query, output, or task text is exported."""

import csv
import json
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from random20 import events121, markers136, paired88

FIELDS = [
    "sha256",
    "native_grep",
    "native_alternation_or_group",
    "shell_search_prefix",
    "shell_simple",
    "shell_quoted_addition",
    "pipes",
    "headtail",
    "redirections",
    "joined",
    "output_chars_8192",
    "output_chars_over_12000",
    "unsupported",
]
PREFIX = re.compile(r"[ \t]*(?:grep|rg|git[ \t]+grep)[ \t]")
REJECT = re.compile(r"[\r\n|&;$\x60<>()]")
LITERAL = re.compile(
    r"(?:grep|rg|git[ \t]+grep)(?:[ \t]+(?:[-\w./:=+%,]+|'[^'\r\n&;$\x60<>]*'))+"
)


def measure(steps):
    counts = dict.fromkeys(FIELDS[1:], 0)
    for step in steps:
        for tool in step.get("tool_calls") or []:
            name = str(tool.get("function_name", "")).lower()
            args = tool.get("arguments")
            if not isinstance(args, dict):
                continue
            if name == "grep":
                counts["native_grep"] += 1
                pattern = args.get("pattern")
                if isinstance(pattern, str) and re.search(r"[|()]", pattern):
                    counts["native_alternation_or_group"] += 1
            if name not in events121.SHELLS:
                continue
            command = args.get("cmd", args.get("command"))
            if not isinstance(command, str) or not PREFIX.match(command):
                continue
            counts["shell_search_prefix"] += 1
            obs = (step.get("observation") or {}).get("results") or []
            source = tool.get("tool_call_id")
            linked = [r for r in obs if source and r.get("source_call_id") == source]
            if len(linked) == 1 and isinstance(linked[0].get("content"), str):
                size = len(linked[0]["content"])
                counts["joined"] += 1
                counts["output_chars_8192"] += size == 8192
                counts["output_chars_over_12000"] += size > 12000
            plain = re.sub(
                r"""'(?:[^'\r\n]*)'|"(?:[^"\r\n]*)" """.strip(), " ", command
            )
            counts["pipes"] += bool(re.search(r"(?<!\|)\|(?!\|)", plain))
            counts["headtail"] += bool(re.search(r"\|\s*(?:head|tail)\b", plain))
            counts["redirections"] += bool(re.search(r"[<>]", plain))
            if not REJECT.search(command):
                counts["shell_simple"] += 1
            elif LITERAL.fullmatch(command.strip(" \t")):
                counts["shell_quoted_addition"] += 1
            else:
                counts["unsupported"] += 1
    return counts


def fetch(pair):
    row, trial = pair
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
    return {"sha256": row["sha256"], **measure(json.loads(raw)["steps"])}


def audit():
    rows = paired88.pinned(
        "shapes139.csv",
        "0105487d0861a4231e1a34fd5952ffa70a959ddf1cb809851da599f903b15ce2",
    )
    expected = {r["sha256"]: r["harness"] for r in markers136.panel().values()}
    totals = defaultdict(Counter)
    paired88.require(len(rows) == len(expected) == 165, "wrong panel size")
    for row in rows:
        digest = row["sha256"]
        paired88.require(
            digest in expected and list(row) == FIELDS,
            "unexpected or repeated observation",
        )
        name = expected.pop(digest)
        n = {k: int(row[k]) for k in FIELDS[1:]}
        paired88.require(
            min(n.values()) >= 0
            and n["native_alternation_or_group"] <= n["native_grep"],
            "bad count",
        )
        searches = n["shell_search_prefix"]
        paired88.require(
            n["shell_simple"] + n["shell_quoted_addition"] + n["unsupported"]
            == searches,
            "missing classification",
        )
        paired88.require(
            n["joined"] <= searches
            and n["headtail"] <= searches
            and n["output_chars_8192"] + n["output_chars_over_12000"] <= n["joined"],
            "unmatched source",
        )
        for group in (name, "total"):
            totals[group].update(n)
            totals[group]["traces"] += 1
            totals[group]["traces_with_prefix"] += int(searches > 0)
    return dict(totals)


def main():
    if sys.argv[1:] == ["--refresh"]:
        writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, lineterminator="\\n")
        writer.writeheader()
        with ThreadPoolExecutor(5) as pool:
            for row in pool.map(fetch, markers136.entries()):
                writer.writerow(row)
                sys.stdout.flush()
    elif sys.argv[1:]:
        raise SystemExit("use --refresh to read public action traces")
    else:
        for name, counts in audit().items():
            print(name, dict(counts))


if __name__ == "__main__":
    main()

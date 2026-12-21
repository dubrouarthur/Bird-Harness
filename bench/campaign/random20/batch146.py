"""Public action shapes for six matched first-attempt losses. No command bodies are saved.

Run from repository root with PYTHONPATH=bench:bench/campaign. The --fetch option
reads public trajectory files in memory, retaining only action counts and digests.
Default execution validates the local aggregates against the pinned action panel.
"""

import csv
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from random20 import events121 as e
from random20 import paired88 as p
from random20 import study121 as st

HERE = Path(__file__).parent
HARNESS = "openhands-sdk"
PICKS = (4, 9, 10, 14, 17, 18)
ATTEMPTS = (1, 2, 3)
SHAPES = (
    "calls",
    "passed",
    "turns",
    "actions",
    "groups",
    "first_edit",
    "last_edit",
    "edits",
    "suites",
    "filtered",
    "native_edits",
    "edit_turns",
    "read_groups",
    "grouped_reads",
    "edit_groups",
    "grouped_edits",
    "other_groups",
    "grouped_other",
    "distinct_file_edit_groups",
    "same_file_edit_groups",
    "overlap_file_edit_groups",
    "unknown_file_edit_groups",
    "distinct_file_edits",
    "same_file_edits",
    "overlap_file_edits",
    "unknown_file_edits",
    "suite_only",
    "suite_only_filtered",
    "reads",
    "mixed_reads",
    "reads_pre",
    "reads_post",
    "reads_revisited",
    "reads_repeated",
    "bundled_reads",
    "sliced_reads",
    "filtered_reads",
    "native_views",
)
PIN = "aba92e69f0fe2b9735b5b2766af05619ffc28cd16431df231952ece55c6ec2d3"


def refs():
    base = p.experiments()[139]
    p.require(
        tuple(
            sorted(
                i
                for i, row in base.items()
                if row["benchmark"] == "deep-swe"
                and row["attempt"] == "1"
                and row["reward"] == 0
                and p.REFERENCE[HARNESS][i]
            )
        )
        == PICKS,
        "selection",
    )
    result = {
        (r["slot"], r["attempt"]): r
        for r in st.load()
        if r["harness"] == HARNESS and r["slot"] in PICKS
    }
    p.require(
        set(result) == {(s, a) for s in PICKS for a in ATTEMPTS}, "profile coverage"
    )
    return result


def metadata():
    ix = json.loads(e.checked_read(e.INDEX, e.SHA, 1000000))
    (cell,) = [
        c
        for c in ix["cells"]
        if c["benchmark"] == "deep-swe"
        and c["model"] == e.MODEL
        and c["effort"] == "high"
        and c["harness"] == HARNESS
    ]
    name = cell["path"] + "trials.csv"
    meta = ix["files"][name]
    panel = {
        (r["benchmark"], r["task"]): int(r["slot"])
        for r in e.table(e.checked_read_panel())
        if r["attempt"] == "1"
    }
    out = {}
    for row in e.table(e.checked_read(name, meta["sha256"], meta["bytes"])):
        slot = panel.get((row["benchmark"], row["task"]))
        if slot in PICKS and row["attempt"]:
            p.require(
                all(
                    cell[k] == row[k]
                    for k in ("benchmark", "harness", "effort", "model")
                ),
                "cell",
            )
            p.require(
                row["provider"] == "hf-endpoint"
                and row["verdict"] in ("pass", "fail")
                and row["attempt"] in ("1", "2", "3"),
                "reference",
            )
            key = (slot, int(row["attempt"]))
            p.require(key not in out, "duplicate")
            out[key] = row
    return out


def measure(steps):
    """Classify by tool names and action markers. No ordering within a batch."""
    tally = Counter()
    seen, since = set(), set()
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        tally["turns"] += 1
        tally["actions"] += len(tools)
        labels = [e.classify(tool) for tool in tools]
        edits = sum("edit" in tags for tags, _ in labels)
        if edits:
            tally["edit_turns"] += 1
            tally.setdefault("first_edit", tally["turns"])
            tally["last_edit"] = tally["turns"]
            since.clear()
        reads, paths, current = 0, [], set()
        for tool, (tags, cmd) in zip(tools, labels, strict=True):
            kind = str(tool.get("function_name", "")).lower()
            native = kind == "file_editor"
            args = tool.get("arguments") or {}
            path = args.get("path") if isinstance(args, dict) and native else None
            if "suite" in tags:
                tally["suites"] += 1
                tally["filtered"] += "filtered" in tags
                if "edit" not in tags:
                    tally["suite_only"] += 1
                    tally["suite_only_filtered"] += "filtered" in tags
            if "edit" in tags:
                tally["edits"] += 1
                if native and isinstance(path, str) and path:
                    tally["native_edits"] += 1
                    paths.append(e.HASH(path.encode("utf-8", "replace")))
            # This is an observed read marker, not a certificate that the command is read-only.
            if "view" not in tags or tags & {
                "edit",
                "suite",
                "review",
                "stage",
                "commit",
                "script",
                "example",
            }:
                continue
            reads += 1
            tally["reads"] += 1
            # Multiple apparent read commands, excluding pipe-only filters and cd prefixes.
            tally["native_views"] += int(native)
            tally["bundled_reads"] += (
                len(
                    re.findall(
                        r"(?:^|&&|;|\n)\s*(?:cat|rg|nl|grep|find|sed|ls|head|tail|wc)\b",
                        cmd,
                    )
                )
                >= 2
            )
            tally["sliced_reads"] += bool(re.search(r"\b(?:head|tail|sed\s+-n)\b", cmd))
            tally["filtered_reads"] += bool(e.PIPE.search(cmd))
            if edits:
                tally["mixed_reads"] += 1
                continue
            tally["reads_post" if tally["edits"] else "reads_pre"] += 1
            # Compare exact command text or the native path and range, ignoring commentary.
            if not (cmd or (native and path)):
                raise ValueError("unidentifiable read")
            token = cmd or [path, args.get("view_range")]
            key = e.HASH(json.dumps([kind, token], sort_keys=True).encode())
            if key in since:
                tally["reads_repeated"] += 1
            elif key in seen:
                tally["reads_revisited"] += 1
            current.add(key)
        since.update(current)
        seen.update(current)
        if len(tools) > 1:
            tally["groups"] += 1
            group = (
                "read"
                if reads == len(tools)
                else "edit"
                if edits == len(tools)
                else "other"
            )
            tally[group + "_groups"] += 1
            tally["grouped_" + group + ("s" if group != "other" else "")] += len(tools)
            if group == "edit":
                if len(paths) != edits:
                    kind = "unknown"
                elif len(set(paths)) == 1:
                    kind = "same"
                elif len(set(paths)) == edits:
                    kind = "distinct"
                else:
                    kind = "overlap"
                tally[f"{kind}_file_edit_groups"] += 1
                tally[f"{kind}_file_edits"] += edits
    return {k: tally[k] for k in SHAPES if k not in ("calls", "passed")}


def collect():
    records = refs()
    meta = metadata()
    p.require(set(meta) == set(records), "missing slot")

    def fetch(key):
        for retry in range(3):
            try:
                raw = e.a.fetch(meta[key])
                break
            except OSError:
                if retry == 2:
                    raise ValueError("trajectory unavailable") from None
                time.sleep(2**retry)
        digest = e.HASH(raw)
        p.require(digest == records[key]["sha256"], "trajectory changed")
        counts = measure(json.loads(raw)["steps"])
        return dict(
            slot=key[0],
            attempt=key[1],
            sha256=digest,
            calls=int(meta[key]["calls"]),
            passed=int(meta[key]["verdict"] == "pass"),
            **counts,
        )

    with ThreadPoolExecutor(4) as pool:
        return check(list(pool.map(fetch, sorted(meta))), records)


def check(rows, records):
    p.require([(r["slot"], r["attempt"]) for r in rows] == sorted(records), "panel")
    for row in rows:
        p.require(set(row) == {"slot", "attempt", "sha256", *SHAPES}, "fields")
        rec = records[row["slot"], row["attempt"]]
        p.require(all(type(row[k]) is int and row[k] >= 0 for k in SHAPES), "negative")
        p.require(all(row[k] == rec[k] for k in row if k in rec), "profile mismatch")
        p.require(
            row["groups"] == sum(row[k + "_groups"] for k in ("read", "edit", "other")),
            "groups",
        )
        p.require(
            row["actions"] - row["turns"]
            == row["grouped_reads"]
            + row["grouped_edits"]
            + row["grouped_other"]
            - row["groups"],
            "batches",
        )
        p.require(
            row["reads"] == row["mixed_reads"] + row["reads_pre"] + row["reads_post"],
            "reads",
        )
        p.require(
            row["reads_repeated"] + row["reads_revisited"]
            <= row["reads_pre"] + row["reads_post"],
            "repeats",
        )
        p.require(
            row["suite_only_filtered"] <= row["suite_only"] <= row["suites"], "suites"
        )
        p.require(
            row["grouped_reads"] <= row["reads"]
            and row["grouped_edits"] <= row["edits"],
            "action categories",
        )
        p.require(
            row["distinct_file_edit_groups"] <= row["edit_groups"], "distinct groups"
        )
        variants = ("same", "distinct", "overlap", "unknown")
        p.require(
            sum(row[f"{kind}_file_edit_groups"] for kind in variants)
            == row["edit_groups"],
            "file groups",
        )
        p.require(
            sum(row[f"{kind}_file_edits"] for kind in variants) == row["grouped_edits"],
            "file edits",
        )
    return rows


def load():
    data = p.pinned(HERE / "batch146.csv", PIN)
    return check(
        [{k: v if k == "sha256" else int(v) for k, v in row.items()} for row in data],
        refs(),
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["--fetch"]:
        writer = csv.DictWriter(
            sys.stdout,
            fieldnames=("slot", "attempt", "sha256", *SHAPES),
            lineterminator="\n",
        )
        rows = collect()
        writer.writeheader()
        writer.writerows(rows)
    elif not sys.argv[1:]:
        rows = load()
        for attempt in ATTEMPTS:
            subset = [r for r in rows if r["attempt"] == attempt]
            print(attempt, {k: sum(r[k] for r in subset) for k in SHAPES})
    else:
        raise SystemExit(
            "use --fetch for the public inputs or no arguments to verify the local file"
        )

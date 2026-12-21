"""Public Qwen action ordering. Persist only bounded counts, grades and file digests."""

import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Also support offline test discovery from bench/campaign.
BENCH = str(Path(__file__).resolve().parents[2])
if BENCH not in sys.path:
    sys.path.insert(0, BENCH)

from compare_hlb import INDEX as OLD  # noqa: E402
from compare_hlb import INDEX_SHA  # noqa: E402
from random20 import action_profile as a  # noqa: E402
from random20.frozen_hub import checked_read  # noqa: E402
from random20.deep_swe_usage import MODEL, table  # noqa: E402

INDEX = "releases/v0.1.20/20261220T075659Z/index.json"
SHA = "f0b94bacaa3d30db0e95e1cf373919962f5a6763a0e962e0c0eb36167e486a5f"
AGENTS = (
    "claude-code",
    "openhands-sdk",
    "deepseek-harness",
    "grok-build",
    "qwen-code",
    "codex",
    "copilot-cli",
    "fx",
    "mini-swe-agent",
    "goose",
    "pi",
    "oppi",
)
HERE = Path(__file__).parent
SHELLS = {
    "bash",
    "terminal",
    "run_terminal_command",
    "shell",
    "exec",
    "exec_command",
    "run_shell_command",
}
WRITE = re.compile(
    r"(?m)(?:^|[;&|\n])\s*(?:cat\s+>>?\s*[^>&]|sed\s+-i\b|apply_patch\b|patch\s|tee\s+(?!--help))"
    r"|(?:\.write_(?:text|bytes)|\.writeFileSync)\s*\(|open\([^()\n]{1,200},\s*['"
    + '"'
    + r"][wa]"
)
PROBE = re.compile(
    r"(?m)(?:^|[;&|\n])\s*(?:python[3]?\s+(?:-c|(?:-\s*)?<<)|node\s+(?:-e|(?:-\s*)?<<)|go\s+run\b|curl\s)"
)
TESTFILE = re.compile(
    r"(?i)(?:^|/)(?:tests?|__tests__)/|(?:test_|_test\.|\.test\.|\.spec\.)"
)
ASSERT = re.compile(
    r"(?m)^\s*(?:assert\s|assert\.\w+\s*\(|expect\(|\w+\.(?:assert|Equal|Fatal|Error))"
)
PIPE = re.compile(r"\|\s*(?:head|tail|grep|rg|sed|awk)\b")
FIELDS = [
    "turns",
    "actions",
    "groups",
    "shells",
    "edits",
    "first_edit",
    "last_edit",
    "test_edits",
    "suites",
    "filtered",
    "suite_pre",
    "suite_post",
    "suite_last",
    "examples",
    "asserts",
    "reviews",
    "review_last",
    "commits",
    "repeats",
    "repeat_result",
    "batch_writes",
    "probe_after",
    "checkpoints",
    "lost_after",
    "final_retest",
    "adjacent_repeat",
    "first_suite",
    "last_commit",
    "max_streak",
    "replayed_test",
    "final_replay",
    "linked_outputs",
]
HASH = lambda b: hashlib.sha256(b).hexdigest()


def classify(tool):
    key = str(tool.get("function_name", "")).lower()
    args = tool.get("arguments") or {}
    args = args if isinstance(args, dict) else {}
    cmd = args.get("cmd", args.get("command", "")) if key in SHELLS else ""
    if not isinstance(cmd, str):
        cmd = ""
    if key in SHELLS:
        tags = a.classify({"function_name": "bash", "arguments": {"command": cmd}})
        if WRITE.search(cmd):
            tags.add("edit")
        if "suite" in tags and PIPE.search(cmd):
            tags.add("filtered")
        if ASSERT.search(cmd):
            tags.add("assert")
        if "edit" not in tags and PROBE.search(cmd):
            tags.add("example")
    else:
        tags = a.classify(tool)
        if key in ("edit_file", "create", "replace_in_file"):
            tags.add("edit")
        if key in ("str_replace_editor", "text_editor") and args.get("command") in (
            "create",
            "str_replace",
            "insert",
        ):
            tags.add("edit")
        if "edit" in tags and TESTFILE.search(
            str(args.get("path") or args.get("file_path") or "")
        ):
            tags.add("test_edit")
    return tags, cmd.strip()


def measure(steps):
    stats = Counter()
    seen, since, prev = {}, [], None
    tests, streak = {}, 0
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        stats["turns"] += 1
        stats["actions"] += len(tools)
        stats["groups"] += len(tools) > 1
        turn = stats["turns"]
        obs = (step.get("observation") or {}).get("results") or []
        outputs = {o["source_call_id"]: o for o in obs if o.get("source_call_id")}
        events = [classify(t) for t in tools]
        edits = sum("edit" in tags for tags, _ in events)
        stats["batch_writes"] += edits > 0 and len(tools) > 1
        if edits:
            if stats["edits"] and since:
                stats["checkpoints"] += 1
            if stats["edits"] and not since:
                stats["lost_after"] += 1
            streak += 1
            stats["max_streak"] = max(streak, stats["max_streak"])
            stats["final_replay"] = 0
            stats["edits"] += edits
            stats.setdefault("first_edit", turn)
            stats["last_edit"] = turn
            since.clear()
            seen.clear()
            prev = None
        for tool, (tags, cmd) in zip(tools, events, strict=True):
            for tag, key in (
                ("suite", "suites"),
                ("commit", "commits"),
                ("review", "reviews"),
                ("test_edit", "test_edits"),
                ("assert", "asserts"),
                ("filtered", "filtered"),
                ("example", "examples"),
            ):
                stats[key] += tag in tags
            if "commit" in tags and not edits:
                stats["last_commit"] = turn
            if "suite" in tags and not edits:
                stats.setdefault("first_suite", turn)
                if cmd:
                    signature = HASH(cmd.encode("utf-8", "replace"))
                    if signature in tests and tests[signature] < stats["last_edit"]:
                        stats["replayed_test"] += 1
                        stats["final_replay"] = 1
                    tests[signature] = turn
                stats["suite_post" if stats["edits"] else "suite_pre"] += 1
            if cmd:
                stats["shells"] += 1
                kid = HASH(cmd.encode("utf-8", "replace"))
                result = outputs.get(tool.get("tool_call_id"))
                if (
                    not result
                    and len(tools) == len(obs) == 1
                    and not obs[0].get("source_call_id")
                ):
                    result = obs[0]
                content = (result or {}).get("content")
                fingerprint = (
                    HASH(json.dumps(content, sort_keys=True).encode())
                    if content
                    else None
                )
                stats["linked_outputs"] += fingerprint is not None
                if not edits and kid in seen:
                    stats["repeats"] += 1
                    stats["repeat_result"] += bool(
                        fingerprint and seen[kid] == fingerprint
                    )
                    stats["adjacent_repeat"] += prev == kid
                if not edits:
                    seen[kid] = fingerprint
                    prev = kid
        if (
            stats["edits"] and not edits
        ):  # no ordering inferred inside one provider turn
            if any("suite" in x or "example" in x for x, _ in events):
                since.append(turn)
                streak = 0
                stats["probe_after"] += 1
            if any("suite" in x for x, _ in events):
                stats["suite_last"] = turn
            if any("review" in x for x, _ in events):
                stats["review_last"] = turn
    stats["final_retest"] = int(bool(since))
    return {k: stats[k] for k in FIELDS}


def checked_read_panel():
    raw = (HERE / "schedule.csv").read_bytes()
    if HASH(raw) != "c7ba65ceaedb65e634118c07e929c14c8e994a8a69af84861be34fe6bc256070":
        raise ValueError("unexpected draw")
    return raw


def rows():
    ix = json.loads(checked_read(INDEX, SHA, 1000000))
    old = json.loads(checked_read(OLD, INDEX_SHA, 1000000))
    cells = [c for c in ix["cells"] if c["model"] == MODEL and c["effort"] == "high"]
    assert len(cells) == 50
    for c in cells:
        name = c["path"] + "trials.csv"
        assert ix["files"][name] == old["files"][name]
    panel = {
        (r["benchmark"], r["task"]): int(r["slot"])
        for r in table(checked_read_panel())
        if r["attempt"] == "1"
    }
    assert len(panel) == 20
    for c in cells:
        if c["harness"] not in AGENTS:
            continue
        name = c["path"] + "trials.csv"
        meta = ix["files"][name]
        for r in table(checked_read(name, meta["sha256"], meta["bytes"])):
            slot = panel.get((r["benchmark"], r["task"]))
            if not slot or not r["attempt"]:
                continue
            assert all(
                c[k] == r[k] for k in ("benchmark", "harness", "effort", "model")
            )
            assert (
                r["provider"] == "hf-endpoint"
                and r["verdict"] in ("pass", "fail")
                and r["attempt"] in ("1", "2", "3")
            )
            yield slot, r


def fetch(item):
    slot, r = item
    for attempt in range(3):
        try:
            raw = a.fetch(r)
            digest = HASH(raw)
            counts = measure(json.loads(raw)["steps"])
            return dict(
                slot=slot,
                harness=r["harness"],
                attempt=int(r["attempt"]),
                passed=int(r["verdict"] == "pass"),
                calls=int(r["calls"]),
                sha256=digest,
                **counts,
            )
        except (ValueError, OSError, TimeoutError) as e:
            if attempt == 2:
                print(
                    "unavailable",
                    slot,
                    r["harness"],
                    r["attempt"],
                    type(e).__name__,
                    file=sys.stderr,
                    flush=True,
                )
                return None
            time.sleep(2**attempt)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        out = None
        for row in pool.map(fetch, rows()):
            if row:
                if not out:
                    out = csv.DictWriter(
                        sys.stdout, fieldnames=row.keys(), lineterminator="\n"
                    )
                    out.writeheader()
                out.writerow(row)
                sys.stdout.flush()

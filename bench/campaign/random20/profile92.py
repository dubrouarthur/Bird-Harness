"""Public tool-call metadata only, Qwen4 high, Harness Hub v0.1.20.

From the repo root, PYTHONPATH=bench:bench/campaign python -B bench/campaign/random20/profile92.py
writes CSV. Use --verify to check the published CSV byte for byte.

Five diagnostic tasks common to the fixed panel. This is neither a fresh random
draw nor an estimate on the full benchmark. The regular expressions classify
requested commands. They do not prove execution, commit contents or test success.
Calls are ATIF tool calls, not model requests. Never write prompts, tool argument
values, responses, observations or solutions to the output or a cache.
"""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import urllib.request

from compare_hlb import BUCKET
from random20.action_profile import fetch


HERE = Path(__file__).parent
RELEASE = "releases/v0.1.20/20261220T075659Z/trials.csv.gz"
DIGEST = "c63b5d2e2ecf0be40b512981e3a3448843b146291535c667c966b4bca6ff7ba6"
TASKS = (
    "koota-pair-relation-tracking",
    "sqlite-utils-safe-import-checkpoints",
    "ofetch-per-origin-circuit-breaker",
    "fastapi-deprecation-response-headers",
    "clack-async-autocomplete-options",
)
HARNESS = ("fx", "goose", "cline")
GIT = re.compile(
    r"(?:^|[;&|\n])\s*(?:\w+=\S+\s+)*git\s+"
    r"""(?:(?:-c|-C)\s+(?:\S*?"[^"]*"|\S*?'[^']*'|\S+)\s+)*"""
    r"(commit|add|switch|branch|checkout|status|diff|config)\b"
)
SUITE = re.compile(
    r"\b(?:unittest|pytest|cargo\s+test|go\s+test|jest|vitest|mocha|node\s+--test|"
    r"(?:pnpm|npm|bun|yarn|make)\s+(?:run\s+)?test)\b"
)
FIELDS = (
    "harness", "task", "attempt", "verdict", "sha", "calls", "edits", "first_edit",
    "first_test", "test", "review", "checkout", "config", "stage", "commit",
    "first_commit", "last_commit", "combined", "same_tool", "test_before_commit",
    "last_test_after_commit", "later", "finish",
)


def commands(call):
    """Cline may encode its command list as a JSON string."""
    if call.get("function_name", "").lower() not in ("shell", "run_commands"):
        return []
    args = call.get("arguments") or {}
    if not isinstance(args, dict):
        return []
    items = args.get("commands") or [args.get("command")]
    if isinstance(items, str):
        try:
            parsed = json.loads(items)
        except ValueError:
            parsed = None
        items = parsed if isinstance(parsed, list) else [items]
    return [s for s in items if isinstance(s, str)] if isinstance(items, list) else []


def inspect(r, blob):
    out = dict.fromkeys(FIELDS, 0)
    out.update({k: r[k] for k in ("harness", "task", "attempt", "verdict")})
    out["sha"] = hashlib.sha256(blob).hexdigest()
    for step in json.loads(blob)["steps"]:
        for call in step.get("tool_calls") or []:
            out["calls"] += 1
            index = out["calls"]
            tool = call.get("function_name", "").lower()
            if tool in ("submit_and_exit", "finish", "attempt_completion"):
                out["finish"] += 1
            if tool in ("edit", "editor", "edit_file", "write_file", "write", "apply_patch"):
                out["edits"] += 1
                out["first_edit"] = out["first_edit"] or index
            per_tool = set()
            for cmd in commands(call):
                ops = set(GIT.findall(cmd))
                per_tool.update(ops)
                if "commit" in ops:
                    out["commit"] += 1
                    out["first_commit"] = out["first_commit"] or index
                    out["last_commit"] = index
                    out["combined"] += int("add" in ops)
                out["stage"] += int("add" in ops)
                out["config"] += int("config" in ops)
                out["review"] += int(bool(ops & {"status", "diff"}))
                out["checkout"] += int(bool(ops & {"switch", "checkout"}))
                if SUITE.search(cmd):
                    out["test"] += 1
                    out["first_test"] = out["first_test"] or index
                    out["last_test"] = index
            out["same_tool"] += int({"add", "commit"} <= per_tool)
    out["test_before_commit"] = int(0 < out["first_test"] < out["first_commit"])
    out["last_test_after_commit"] = int(0 < out["first_commit"] < out.get("last_test", 0))
    out["later"] = out["calls"] - out["last_commit"] if out["last_commit"] else -1
    return [out[k] for k in FIELDS]


def release_rows():
    with urllib.request.urlopen(BUCKET + RELEASE, timeout=40) as fp:
        raw = fp.read()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("release digest")
    expected = {(h, t, str(a)) for h in HARNESS for t in TASKS for a in range(1, 4)}
    with gzip.open(io.BytesIO(raw), "rt", encoding="utf-8") as fp:
        rows = [r for r in csv.DictReader(fp)
                if r["model"] == "Qwen/Qwen4-35B-A3B-FP8" and r["effort"] == "high"
                and r["task"] in TASKS and r["harness"] in HARNESS]
    def key(r):
        return r["harness"], r["task"], r["attempt"]
    if len(rows) != len(expected) or set(map(key, rows)) != expected:
        raise ValueError("unexpected panel")
    return sorted(rows, key=key)


def report(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    for r in rows:
        writer.writerow(inspect(r, fetch(r)))
    return out.getvalue()


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--verify"]):
        raise SystemExit("usage: profile92.py [--verify]")
    csv_text = report(release_rows())
    if sys.argv[1:]:
        if csv_text.encode() != (HERE / "profile92.csv").read_bytes():
            raise SystemExit("public control profile changed")
        print("Verified 45 public trajectories.")
    else:
        sys.stdout.write(csv_text)

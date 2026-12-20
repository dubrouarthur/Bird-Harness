"""Read-only cross-protocol replay. Run with an exact clean 99, 100 or 107 checkout.

PYTHONPATH=/path/to/revision:bench:bench/campaign python -B bench/campaign/random20/replay100.py
No tool is executed. Do not copy model messages, commands, replacement text or paths into output.
"""

import concurrent.futures as cf
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from random20 import sequence100 as seq, phases100 as panel
from birds import standalone as cli

REVISIONS = {
    "81c4a029d3c9694d92ef9defbf726e01bbb5bcc7": 107,
    "f4bca7d539e5dad64399cdb52cad5e0309eeab67": 99,
    "dc5f01d93907b690c97b99af37446b1877ea8c12": 100,
}


def convert(tool):
    key = tool["function_name"].lower()
    a = tool["arguments"]
    path = a.get("file_path") or a.get("path")
    old, new = (
        ("old_str", "new_str") if key == "file_editor" else ("old_string", "new_string")
    )
    if set(a) - {"path", "file_path", old, new, "replace_all", "command"}:
        return None
    if ("path" in a) == ("file_path" in a) or not all(
        isinstance(a.get(k), str) for k in (old, new)
    ):
        return None
    if "command" in a and not (key == "file_editor" and a["command"] == "str_replace"):
        return None
    if a.get("replace_all", False) is not False:
        return None
    return {"path": path, "edits": [{"old": a[old], "new": a[new]}]}


def project(pair, relative, *, attested=False):
    args = [convert(t) for t in pair]
    if not all(args):
        return "format"
    # For 107 the worker, not a harness-specific preprocessor, binds the root.
    # No command, tool or workspace from a public trace is executed.
    opts = {"worker_root_digest": hashlib.sha256(b"/app").hexdigest()} if attested else {}
    if relative and not attested:
        for a in args:
            if a["path"].startswith("/app/"):
                a["path"] = a["path"][5:]
    calls = [
        {
            "id": f"local_{i}",
            "type": "function",
            "function": {"name": "project_edit", "arguments": a},
        }
        for i, a in enumerate(args)
    ]
    reply = {
        "choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": calls}}]
    }
    meta = cli.decode_response(
        reply, native=True, repo_tools=True, commit_tool=True, diagnostics=True, **opts
    )[2]
    dispatched = meta.get("validated_calls")
    if not dispatched:
        issue = (meta.get("batch_issue") or {}).get("kind")
        return "group" if issue == "mixed_actions" else "schema"
    if len(dispatched.calls) != 1 or dispatched.calls[0]["name"] != "project_edit":
        raise ValueError("unexpected dispatch shape")
    expected = {"path": args[0]["path"], "edits": args[0]["edits"] + args[1]["edits"]}
    if attested and expected["path"].startswith("/app/"):
        expected["path"] = expected["path"][5:]
    if dispatched.calls[0]["arguments"] != expected:
        raise ValueError("proposal not preserved")
    return "admitted"


def extract(item):
    ref, expected, attested = item
    for attempt in range(3):
        try:
            blob = seq.ap.fetch(ref)
            break
        except (ValueError, OSError):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    if hashlib.sha256(blob).hexdigest() != expected["sha256"]:
        raise ValueError("trajectory changed")
    result = []
    for step in json.loads(blob)["steps"]:
        pair = step.get("tool_calls") or []
        if not seq.pair_counts([pair])["explicit_pairs"]:
            continue
        same = seq.pair_counts([pair])["same_file"]
        result.append((same, project(pair, False), project(pair, True, attested=attested)))
    if len(result) != int(expected["explicit_pairs"]):
        raise ValueError("pair count changed")
    return expected, result


def main():
    directory = Path(cli.__file__).resolve().parents[1]
    revision = subprocess.check_output(
        ["git", "-C", str(directory), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision not in REVISIONS:
        raise ValueError("use a pinned runtime")
    subprocess.run(
        ["git", "-C", str(directory), "diff", "--quiet", "HEAD", "--", "birds"],
        check=True,
    )
    by_key = {
        (r["harness"], int(r["slot"]), int(r["attempt"])): r for r in panel.read()
    }
    inputs = [
        (r, by_key[r["harness"], seq.TASKS[r["task"]], int(r["attempt"])], REVISIONS[revision] == 107)
        for r, _ in seq.sources()
    ]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["version", "harness", "slot", "attempt", "pair", "same", "literal", "relative"]
    )
    with cf.ThreadPoolExecutor(5) as pool:
        for r, result in pool.map(extract, inputs):
            for i, rec in enumerate(result, 1):
                writer.writerow(
                    [
                        REVISIONS[revision],
                        r["harness"],
                        r["slot"],
                        r["attempt"],
                        i,
                        *rec,
                    ]
                )
            sys.stdout.flush()


if __name__ == "__main__":
    main()

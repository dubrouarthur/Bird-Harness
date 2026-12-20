"""Recheck the public profile hashes before counting terminal and test actions.
Only fixed aggregate counters leave memory, never tool arguments, reasoning, code or test contents.
"""
from collections import Counter
import csv
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from random20 import action_profile as a
from random20.causes114 import actions


def measure(pair):
    row, trial = pair
    for attempt in range(3):
        try:
            raw = a.fetch(trial)
            break
        except (OSError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2)
    if hashlib.sha256(raw).hexdigest() != row["file_sha256"]:
        raise ValueError("unmatched trajectory")
    stats = Counter()
    seen, signatures = set(), set()
    changed = 0
    suites_after = []
    for step in json.loads(raw)["steps"]:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        tags = [a.classify(t) for t in tools]
        if len(tags) > 1:
            stats["groups"] += 1
            if any(t.get("function_name","").lower() in {"terminal","bash","run_terminal_command","shell"} for t in tools):
                stats["multiple_shells" if all(t.get("function_name","").lower() in {"terminal","bash","run_terminal_command","shell"} for t in tools) else "mixed_shell"] += 1
        for t,tag in zip(tools,tags):
            args = t.get("arguments") or {}
            cmd = args.get("command","") if isinstance(args,dict) else ""
            if not isinstance(cmd,str):
                continue
            if "edit" in tag:
                changed += 1
                stats["edits"] += 1
                if isinstance(args,dict):
                    path = args.get("path") or args.get("file_path") or args.get("target_file") or ""
                    if re.search(r"(?i)(?:^|/)(?:tests?|__tests__)/|(?:test_|_test\.|\.test\.|\.spec\.)",str(path)):
                        stats["test_edit"] += 1
            if "suite" in tag:
                stats["suite"] += 1
                if not changed:
                    stats["pre"] += 1
                if re.search(r"[|]\s*(?:tail|head|grep|rg|sed|awk)\b",cmd):
                    stats["piped"] += 1
                if re.search(r"(?:\s|^)(?:-k|-run|--filter|--testNamePattern)(?:[= ]|$)|::",cmd):
                    stats["select"] += 1
                if re.search(r"go\s+test\b[^\n;|]*\./\.\.\.",cmd):
                    stats["all_go"] += 1
                if re.search(r"(?:^|[\s;&])(?:go\s+(?:build|run)|python3?\s+-c|node\s+-e)\b",cmd):
                    stats["suite_and_example"] += 1
                # Approximate invocation diversity without retaining user strings.
                # This is deliberately not a shell parser or a coverage measure.
                fragment = re.split(r"[\n;|&<>]",cmd[a.TEST.search(cmd).start():], maxsplit=1)[0].strip()
                fragment = re.sub(r"\s+2$","",fragment)
                signatures.add(hashlib.sha256(fragment.encode()).digest())
                identity = hashlib.sha256(cmd.strip().encode()).digest()
                if identity not in seen:
                    seen.add(identity)
                    stats["distinct"] += 1
                if changed:
                    suites_after.append(changed)
            if tag & {"script","suite","review","view","edit"} or t.get("function_name","").lower() in {"terminal","bash","run_terminal_command","shell"}:
                if re.search(r"(?:^|[\s;&])go\s+(?:build|run)\b",cmd):
                    stats["go_build_run"] += 1
                if re.search(r"(?:^|[\s;&])(?:python3?|node)\s+(?:-c|-e|-?\s*<<)",cmd):
                    stats["script_example"] += 1
                if re.search(r"(?m)^\s*(?:assert\s|\w+\.(?:assert|Equal|Fatal|Error))",cmd):
                    stats["shell_assert"] += 1
                if re.search(r"(?:^|[;&\n])\s*git\s+(?:show|diff|status|log)\b",cmd):
                    stats["scope_review"] += 1
    stats["selections"] = len(signatures)
    stats["final"] = sum(x == changed for x in suites_after)
    stats["tested_revs"] = len(set(suites_after))
    return {k:row[k] for k in ("harness","task","attempt","verdict","calls","file_sha256")} | dict(stats)


if __name__ == "__main__":
    refs = {name:table for name,table,_,_ in a.references()}
    rows = sorted(actions(), key=lambda r: (not r["task"].startswith(("fastapi-", "task-task-")), r["attempt"], r["harness"]))
    pairs=[(r,refs[r["harness"]][r["task"],r["attempt"]]) for r in rows]
    with ThreadPoolExecutor(5) as pool:
        for record in pool.map(measure, pairs):
            print(json.dumps(record, sort_keys=True), flush=True)

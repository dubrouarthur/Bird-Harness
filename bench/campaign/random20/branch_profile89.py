"""Read only public Git command families for two known branch mismatches, without storing trace text.
From repository root, PYTHONPATH=bench:bench/campaign python -B bench/campaign/random20/branch_profile89.py
"""
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from random20.action_profile import fetch
from random20.paired88 import HERE, PLAN, require
from compare_hlb import BUCKET


def inspect(r):
    blob = fetch(r)
    require(hashlib.sha256(blob).hexdigest() == r["file_sha256"], "unexpected trajectory")
    tags = set()
    for step in json.loads(blob)["steps"]:
        for tc in step.get("tool_calls") or []:
            if tc.get("function_name", "").lower() not in ("terminal", "bash", "shell", "run_terminal_command"):
                continue
            args = tc.get("arguments") or {}
            cmd = args.get("command") if isinstance(args, dict) else None
            if not isinstance(cmd, str):
                continue
            # This is lexical telemetry. A command string is never a proof of execution or success.
            for m in re.finditer(r"(?:^|[;&|\n])\s*git\s+(?:-C\s+\S+\s+)?(branch|switch|checkout|commit)\b([^;&|\n]*)", cmd):
                op, tail = m.groups()
                if op == "commit":
                    tags.add("commit")
                if op == "branch" and re.match(r"\s+main(?:\s|$)", tail):
                    tags.add("main_ref")
                if op in ("switch", "checkout") and re.match(r"\s+-[cCbB]\s+\S+", tail):
                    tags.add("new_branch")
                    if re.search(r"\s+master\b", tail):
                        tags.add("master")
                    if re.search(r"\s+main\b", tail):
                        tags.add("main")
    return [r[k] for k in ("harness", "task", "attempt", "verdict", "file_sha256")] + [int(t in tags) for t in TAGS]


TAGS = ["main_ref", "new_branch", "master", "main", "commit"]


def main():
    key = lambda r: (r["harness"], r["task"], r["attempt"])
    with (HERE / "action-profile.csv").open() as fp:
        rows = {key(r): r for r in csv.DictReader(fp) if r["task"] in (PLAN[15]["task"], PLAN[17]["task"])}
    require(len(rows) == 30, "expected two tasks by three attempts by five harnesses")
    u = BUCKET + "releases/v0.1.20/20261220T075659Z/trials.csv.gz"
    with urllib.request.urlopen(u, timeout=40) as fp:
        b = fp.read()
    require(hashlib.sha256(b).hexdigest() == "c63b5d2e2ecf0be40b512981e3a3448843b146291535c667c966b4bca6ff7ba6", "release")
    for r in csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(b)))):
        if key(r) in rows and r["model"]=="Qwen/Qwen4-35B-A3B-FP8" and r["effort"]=="high":
            rec = rows[key(r)]
            require(rec["verdict"] == r["verdict"] and "trial_path" not in rec, "control")
            rec["trial_path"] = r["trial_path"]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["harness", "task", "attempt", "verdict", "file_sha256", *TAGS])
    with ThreadPoolExecutor(5) as pool:
        writer.writerows(pool.map(inspect, rows.values()))


if __name__ == "__main__":
    main()

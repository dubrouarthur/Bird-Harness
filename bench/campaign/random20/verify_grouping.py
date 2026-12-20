"""Summarize groups after checking all public trajectory digests. Run with PYTHONPATH=bench:bench/campaign."""

import collections
import csv
import hashlib
import json
import sys
import time

import action_profile as a


def one(r):
    for i in range(3):
        try:
            blob = a.fetch(tab[r["harness"]][r["task"], r["attempt"]])
            break
        except OSError:
            if i >= 2:
                raise
            time.sleep(2)
    assert hashlib.sha256(blob).hexdigest() == r["file_sha256"]
    count = collections.Counter()
    for b in json.loads(blob)["steps"]:
        calls = b.get("tool_calls") or []
        if not calls:
            continue
        tags = [a.classify(t) for t in calls]
        if len(calls) > 1 and any("review" in i for i in tags):
            count["with_git_review"] += 1
        if len(calls) > 1 and all(i == {"review"} for i in tags):
            count["just_git_review"] += 1
        if len(calls) > 1 and any("stage" in i or "commit" in i for i in tags):
            count["with_stage_or_commit"] += 1
        if any("commit" in i for i in tags) and any("suite" in i for i in tags):
            count["with_commit_suite"] += 1
        if (
            len(calls) > 1
            and all("view" in i or "review" in i for i in tags)
            and any("review" in i for i in tags)
        ):
            count["review_view"] += 1
        if len(calls) > 1 and any("suite" in i for i in tags):
            count["suite_in_group"] += 1
    return [r[k] for k in ("harness", "task", "attempt")] + [count[k] for k in labels]


labels = [
    "with_git_review",
    "just_git_review",
    "with_stage_or_commit",
    "with_commit_suite",
    "review_view",
    "suite_in_group",
]
rows = list(csv.DictReader((a.PANEL / "action-profile.csv").open()))
tab = {k: v for k, v, _, _ in a.references()}
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["harness", "task", "attempt"] + labels)
with a.ThreadPoolExecutor(max_workers=3) as pool:
    for row in pool.map(one, rows):
        writer.writerow(row)
        sys.stdout.flush()

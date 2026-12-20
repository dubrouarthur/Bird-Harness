"""Public DeepSWE leader traces across models. No inference and no tool execution."""

import json
import csv
import concurrent.futures as cf
import collections
import sys
import hashlib
import time
from random20 import sequence100 as seq, controls79 as hub


def cells():
    index = json.loads(hub.checked_read(hub.INDEX, hub.INDEX_SHA, 1000000))
    by_key = collections.defaultdict(list)
    for c in index["cells"]:
        if c["benchmark"] == "deep-swe":
            by_key[c["model"], c["effort"]].append(c)
    for key, group in sorted(by_key.items()):
        best = max(c["board"]["n_pass"] for c in group)
        for c in sorted(group, key=lambda c: c["harness"]):
            if c["board"]["n_pass"] != best:
                continue
            yield c, len(group), index["files"][c["path"] + "trials.csv"]


def rows(args):
    c, n, meta = args
    path = c["path"] + "trials.csv"
    hub.require(path.startswith("results/") and 0 < meta["bytes"] <= 500000, "cell")
    data = hub.table(hub.checked_read(path, meta["sha256"], meta["bytes"]))
    a = [
        r
        for r in data
        if r["verdict"] in ("pass", "fail") and r["attempt"] in ("1", "2", "3")
    ]
    hub.require(
        all(
            all(r[k] == c[k] for k in ("benchmark", "effort", "model", "harness"))
            for r in a
        ),
        "identity",
    )
    hub.require(
        sum(r["verdict"] == "pass" for r in a) == c["board"]["n_pass"]
        and len(a) == 324
        and len({(r["task"], r["attempt"]) for r in a}) == 324,
        "balance",
    )
    return [
        (c, n, r)
        for r in sorted(a, key=lambda r: (r["task"], r["attempt"]))
        if r["task"] in seq.TASKS
    ]


def trace(item):
    c, n, r = item
    row = dict(
        model=c["model"],
        effort=c["effort"],
        roster=n,
        harness=c["harness"],
        version=r["harness_version"],
        full_pass=c["board"]["n_pass"],
        slot=seq.TASKS[r["task"]],
        attempt=r["attempt"],
        verdict=r["verdict"],
        calls=r["calls"],
    )
    for retry in range(3):
        try:
            blob = seq.ap.fetch(r)
            steps = json.loads(blob)["steps"]
            groups = [s["tool_calls"] for s in steps if s.get("tool_calls")]
            seqs = [[seq.tags(t) for t in g] for g in groups]
            return dict(
                row,
                sha256=hashlib.sha256(blob).hexdigest(),
                **seq.describe(seqs),
                **seq.pair_counts(groups),
                **seq.go_counts(groups),
            )
        except (ValueError, TypeError, OSError, KeyError) as e:
            if retry == 2:
                print(
                    c["model"],
                    c["harness"],
                    row["slot"],
                    row["attempt"],
                    type(e).__name__,
                    file=sys.stderr,
                )
                raise
            time.sleep(2**retry)


def main():
    writer = None
    with cf.ThreadPoolExecutor(5) as pool:
        items = [r for subset in pool.map(rows, list(cells())) for r in subset]
        hub.require(len(items) == 264, "incomplete public panel")
        for record in pool.map(trace, items):
            if writer is None:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=list(record), lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(record)
            sys.stdout.flush()


if __name__ == "__main__":
    main()

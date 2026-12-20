"""Audit DeepSWE delivery and sample difficulty. Offline unless --refresh is given."""
import csv
import hashlib
import io
import json
import math
from collections import Counter
from pathlib import Path
import re
import sys

try:
    from . import controls79, draw, paired88
except ImportError:
    import controls79, draw, paired88

HERE = Path(__file__).parent
SLOTS = {i: r["task"] for i, r in paired88.PLAN.items()
         if r["benchmark"] == "deep-swe" and r["attempt"] == "1"}
PROBES = "b9608274502bf47659fc18a678e9de85a500a534fe33183d09c70e14f5aabe2a"
DIFFICULTY = "fba14b7d544950531e2af7910f1b60d9657672441e7d774de59a48003b928e00"
require = paired88.require


def roster():
    return sorted(name for suite, name in draw.inventory() if suite == "deep-swe")


def public_counts():
    """Fetch checksummed release files. Keep no traces or individual test cases."""
    names = roster()
    plan = {3*i+j: ("deep-swe", name, j)
            for i, name in enumerate(names) for j in (1, 2, 3)}
    buf = io.StringIO()
    controls79.reference(plan, buf, all_deep=True)
    wins = Counter(int(r["slot"]) for r in csv.DictReader(io.StringIO(buf.getvalue()))
                   if r["verdict"] == "pass")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["task", "first", "second", "third"])
    for i, name in enumerate(names):
        writer.writerow([name, *(wins[3*i+j] for j in (1, 2, 3))])
    return out.getvalue()


def difficulty():
    rows = paired88.pinned("difficulty99.csv", DIFFICULTY)
    counts = {r["task"]: tuple(int(r[k]) for k in ("first", "second", "third")) for r in rows}
    require(len(rows) == 108 and sorted(counts) == roster(), "task population")
    require(all(0 <= n <= 25 for v in counts.values() for n in v), "trial counts")
    for slot, name in SLOTS.items():
        require(counts[name] == tuple(sum(h[slot+offset] for h in paired88.REFERENCE.values())
                                      for offset in (0, 20, 40)), "public controls")
    return counts


def interval(scores, size):
    """Exact central 95% of sums for uniform size-k samples without replacement."""
    require(0 < size <= len(scores), "sample size")
    ways = [Counter() for _ in range(size+1)]
    ways[0][0] = 1
    for value in scores:
        for i in range(size, 0, -1):
            ways[i].update({s+value: n for s, n in ways[i-1].items()})
    total = math.comb(len(scores), size)
    require(sum(ways[size].values()) == total, "combinations")
    def quantile(k):
        n = 0
        for s, freq in sorted(ways[size].items()):
            n += freq
            if 40*n >= k*total:
                return s
    return quantile(1), quantile(39)


def validate(rows):
    seen = set()
    for r in rows:
        native, copy = r["native"], r["copy"]
        i = copy["slot"]
        require(i in SLOTS and i not in seen and native["slot"] == i and r["task"] == SLOTS[i], "slot")
        seen.add(i)
        require(native["nonroot"] and not native["git"] and not native["rev"], "native")
        require(all(copy[k] is True for k in ("root", "clean", "unstaged_empty", "staged_empty",
                                             "collected", "collect_match")), "collection")
        require(re.fullmatch("[a-f0-9]{64}", copy["diff_sha256"]), "patch hash")
        require(copy["main"] == (i not in {12, 15, 17}), "branch")
        if i in {7, 10, 15, 17}:
            expected = "absent" if i == 10 else "image"
            require(copy["script"] == expected and copy["python_c"] == copy["script_path"] == "copy", "script")
            if i != 7:
                require(copy["pytest"] == expected and copy["pytest_module"] == copy["pytest_path"] == "copy",
                        "pytest")
    require(seen == set(SLOTS), "missing probes")


def report():
    draw.check()
    raw = (HERE / "probes99.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PROBES, "probes")
    validate(json.loads(raw))
    dist = difficulty()
    low, high = interval([sum(v) for v in dist.values()], len(SLOTS))
    print("All controls", sum(map(sum, dist.values())), "/", len(dist)*75)
    print("Draw", sum(sum(dist[n]) for n in SLOTS.values()), "/", len(SLOTS)*75,
          "central 95% of draws", low, "to", high)
    baseline = paired88.group(paired88.read())[0][86]
    subset = [baseline[i] for i in SLOTS]
    empty = [r for r in subset if r["patch"] == 0]
    print("Empty patches", len(empty), "dirty", sum(r.get("dirty") is True for r in empty),
          "calls", sum(r["calls"] for r in empty), "/", sum(r["calls"] for r in subset))
    print("slot | task | public /75 | Bird calls | patch bytes | pending | new | existing")
    for r in subset:
        print(r["slot"], r["task"], sum(dist[r["task"]]), r["calls"], r["patch"], r.get("dirty"),
              *(str(r[k+"_passed"])+"/"+str(r[k+"_total"]) for k in ("f2p", "p2p")), sep=" | ")


if __name__ == "__main__":
    if sys.argv[1:] == ["--refresh"]:
        require(public_counts() == (HERE / "difficulty99.csv").read_text(), "source mismatch")
    elif sys.argv[1:]:
        raise SystemExit("usage: python audit99.py [--refresh]")
    report()

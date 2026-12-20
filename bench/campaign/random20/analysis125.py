"""Reproduce the counts from pinned, public Qwen traces after the last visible edit."""
from statistics import median

from random20.analysis124 import observations, compare
from random20 import paired88, verification125 as check

DIGEST = "302576be2bffcd13c967431bac528e0d2776b2ec987cd583ffafb54882aef274"


def sample():
    attempts = observations()
    source = paired88.pinned("verification125.csv", DIGEST)
    data = {x["sha256"]: x for x in source}
    paired88.require(len(attempts) == len(data) == len(source) == 396, "missing or repeated trajectory")
    for a in attempts:
        row = data[a["sha256"]]
        for k in check.FIELDS:
            a[k] = int(row[k])
            paired88.require(a[k] >= 0 and (k == "selectors" or a[k] <= 1), k)
        paired88.require(a["selected"] <= a["edited"], "order")
        paired88.require(a["direct_green"] <= a["direct"] <= a["selected"], "direct")
        paired88.require(a["filtered_green"] <= a["filtered"] <= a["selected"], "filter")
        paired88.require(a["unfiltered_same"] <= a["direct_after_filter"] <= a["mixed"], "rerun")
    return attempts


def report(rows):
    for name, group in [("All", rows), ("Bandit", [a for a in rows if a["slot"] == 7]),
                        ("Boa", [a for a in rows if a["slot"] == 3])]:
        wins = [a for a in group if a["passed"]]
        print(name, "successful attempts, median calls, maximum, commit visible",
              len(wins), median(a["calls"] for a in wins), max(a["calls"] for a in wins),
              sum(a["commits"] > 0 for a in wins))
        for label, fn in [
            ("All", lambda a: True),
            ("One identifiable suite after last edit", lambda a: a["selected"]),
            ("Filtered, no plain direct", lambda a: a["filtered"] and not a["direct"]),
            ("Plain direct, no filter", lambda a: a["direct"] and not a["filtered"]),
            ("Both", lambda a: a["mixed"]),
            ("Plain direct after filter", lambda a: a["direct_after_filter"]),
            ("Same literal command", lambda a: a["unfiltered_same"]),
            ("Filtered green, no direct green", lambda a: a["filtered_green"] and not a["direct_green"]),
            ("Plain direct green, no filtered green", lambda a: a["direct_green"] and not a["filtered_green"]),
        ]:
            subset = [a for a in group if fn(a)]
            print(label, sum(a["passed"] for a in subset), len(subset))
    for k in ["filtered", "direct", "mixed", "direct_after_filter", "unfiltered_same", "direct_green"]:
        for ratio in [None, 1.25]:
            n, yes, no, delta = compare([a for a in rows if a["selected"]], k, ratio)
            print(k, ratio, n, f"{yes:.2%}", f"{no:.2%}", f"{delta:+.2%}")


if __name__ == "__main__":
    report(sample())

"""Offline paired comparisons. Only compare trials within a (harness, task) cell."""

from collections import defaultdict
from statistics import mean, median
import re

try:
    from . import paired88 as p
except ImportError:
    import paired88 as p

DIGEST = "5eb87478675f64ac718f176d0f2feccd29077cd0796a7b902ccc9a9eb6eb8f9b"


def groups(rows):
    by_key = defaultdict(dict)
    hashes = set()
    for r in rows:
        h, slot, attempt = r["harness"], int(r["slot"]), int(r["attempt"])
        p.require(
            slot in p.PLAN
            and p.PLAN[slot]["attempt"] == "1"
            and p.PLAN[slot]["benchmark"] == "deep-swe",
            "first slot",
        )
        p.require(attempt in (1, 2, 3) and attempt not in by_key[h, slot], "attempt")
        p.require(
            h in p.REFERENCE
            and r["verdict"] in ("pass", "fail")
            and (r["verdict"] == "pass") == p.REFERENCE[h][slot + (attempt - 1) * 20],
            "reference",
        )
        p.require(
            re.fullmatch(r"[a-f0-9]{64}", r["sha256"]) and r["sha256"] not in hashes,
            "trace",
        )
        hashes.add(r["sha256"])
        p.require(
            int(r["explicit_pairs"]) == int(r["same_file"]) + int(r["distinct_files"]),
            "pairs",
        )
        p.require(
            all(
                0 <= int(r[k]) <= int(r["turns"])
                for k in (
                    "first_edit",
                    "first_test",
                    "last_edit",
                    "last_test",
                    "last_commit",
                    "batches",
                )
            ),
            "turns",
        )
        by_key[h, slot][attempt] = r
    p.require(
        len(by_key) == 99
        and len({h for h, _ in by_key}) == 9
        and all(len(v) == 3 for v in by_key.values()),
        "incomplete panel",
    )
    return [list(v.values()) for v in by_key.values()]


def paired(rows, field):
    differences = []
    for group in groups(rows):
        good = [int(r[field]) for r in group if r["verdict"] == "pass"]
        bad = [int(r[field]) for r in group if r["verdict"] == "fail"]
        if good and bad:
            differences.append(mean(good) - mean(bad))
    return (
        sum(x > 0 for x in differences),
        differences.count(0),
        sum(x < 0 for x in differences),
        median(differences),
    )


def read():
    return p.pinned("sequence100.csv", DIGEST)


if __name__ == "__main__":
    rows = read()
    for h in dict.fromkeys(r["harness"] for r in rows):
        a = [r for r in rows if r["harness"] == h]
        print(
            h,
            a[0]["full_pass"],
            sum(r["verdict"] == "pass" for r in a),
            median(int(r["calls"]) for r in a),
            *(
                sum(int(r[k]) > 0 for r in a)
                for k in ("same_file", "checks_after_edit", "background")
            ),
        )
    for name in (
        "calls",
        "first_edit",
        "first_test",
        "same_file",
        "tests",
        "test_to_edit",
        "background",
    ):
        print(name, paired(rows, name))
    for k in ("go_test", "focus", "go_build"):
        a = [int(r[k]) for r in rows if r["slot"] == "19" and r["verdict"] == "pass"]
        print(k, sum(x > 0 for x in a), len(a), median(a))

"""Within-task contrasts on the six OpenHands tasks pinned in batch146.

Offline, no commands or generated text. Every mixed task contributes equally.
A read is a marked tool action. Multiple apparent reads in one shell action
and multiple tool actions in one turn are different levels of grouping.
"""

import json
from statistics import mean

from random20 import batch146 as batch
from random20.paired88 import require


def observations():
    rows = batch.load()
    return {r["slot"]: [row for row in rows if row["slot"] == r["slot"]] for r in rows}


def features(r):
    n = r["turns"]
    first, last = r["first_edit"], r["last_edit"]
    require(1 <= first <= last <= n and first < n, "edit window")
    reads, bundles = r["reads"], r["bundled_reads"]
    require(reads > 0 and reads >= bundles + r["native_views"], "read types")
    require(r["reads_pre"] + r["reads_post"] + r["mixed_reads"] == reads, "read phases")
    return {
        **{
            k: r[k]
            for k in (
                "calls",
                "turns",
                "actions",
                "reads",
                "reads_pre",
                "reads_post",
                "mixed_reads",
                "native_views",
                "bundled_reads",
                "groups",
                "edit_groups",
                "read_groups",
                "edits",
                "edit_turns",
                "suites",
                "reads_revisited",
                "reads_repeated",
            )
        },
        "before": first - 1,
        "during": last - first + 1,
        "after": n - last,
        "other_reads": reads - bundles - r["native_views"],
        "without_bundle": reads - bundles,
        "bundled_pct": 100 * bundles / reads,
        "read_share_pct": 100 * reads / r["actions"],
        "read_tools_grouped_pct": 100 * r["grouped_reads"] / reads,
        "post_reads_per_100_turns": 100 * r["reads_post"] / (n - first),
        "edit_turn_pct": 100 * r["edit_turns"] / n,
        "edit_turns_per_100_from_first": 100 * r["edit_turns"] / (n - first + 1),
        "extra_read_tools": r["grouped_reads"] - r["read_groups"],
        "extra_edit_tools": r["grouped_edits"] - r["edit_groups"],
        "extra_tools": r["actions"] - n,
        "two_markers_per_bundle_sensitivity": reads + bundles,
    }


def pairs(rows):
    require(set(rows) == set(batch.PICKS), "tasks")
    result = {}
    for s, group in sorted(rows.items()):
        require(
            len(group) == 3
            and {r["attempt"] for r in group} == {1, 2, 3}
            and all(
                r["slot"] == s and type(r["passed"]) is int and r["passed"] in (0, 1)
                for r in group
            ),
            "attempts",
        )
        wins = [features(r) for r in group if r["passed"]]
        misses = [features(r) for r in group if not r["passed"]]
        require(len(wins) == (3 if s == 18 else 2), "outcomes")
        if not misses:
            continue
        result[s] = {
            key: (mean(w[key] for w in wins), misses[0][key]) for key in misses[0]
        }
    return result


def summarize(by_task):
    result = {}
    for metric in next(iter(by_task.values())):
        cells = [row[metric] for row in by_task.values()]
        win, miss = map(mean, zip(*cells))
        gaps = [b - a for a, b in cells]
        leave_one_out = [mean(gaps[:i] + gaps[i + 1 :]) for i in range(len(gaps))]
        result[metric] = {
            "pass": round(win, 3),
            "fail": round(miss, 3),
            "fail_minus_pass": round(miss - win, 3),
            "positive": sum(d > 0 for d in gaps),
            "loo_range": [round(f(leave_one_out), 3) for f in (min, max)],
        }
    return result


if __name__ == "__main__":
    table = pairs(observations())
    print(
        json.dumps(
            {"per_slot_pass_then_fail": table, "means": summarize(table)},
            sort_keys=True,
            indent=2,
        )
    )

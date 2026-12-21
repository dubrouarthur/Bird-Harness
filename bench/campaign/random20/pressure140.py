"""Count how often microcompaction could matter on recorded first attempts.

Only the original 11 DeepSWE slots are eligible. Missing slots stay missing,
and a recorded compaction is necessary but insufficient for a retention fix.
Calls, native reads and cost cover the whole trial. None is a saving estimate.
"""

import csv
import sys

from random20 import paired88, phase134

VERSIONS = (117, 118, 119, 120, 124, 126)
COLUMNS = (
    "arm",
    "condition",
    "trials",
    "failed",
    "micro_events",
    "full_events",
    "native_reads",
    "calls",
    "inference_nano_usd",
    "maxctx",
)


def observations(arms):
    require = paired88.require
    for v in VERSIONS:
        for slot in sorted(phase134.SLOTS & arms[v].keys()):
            r = arms[v][slot]
            require(
                (
                    r["slot"],
                    r["v"],
                    r["attempt"],
                    r["task"],
                    r["revision"],
                    r["benchmark"],
                )
                == (
                    slot,
                    v,
                    "1",
                    paired88.PLAN[slot]["task"],
                    paired88.PILOTS[v],
                    "deep-swe",
                )
                and r["local_loopback"] is True
                and r["submit_offered"] == 1,
                "wrong task or profile",
            )
            require(r["reward"] in (0, 1), "missing verdict")
            c = r["counters"]
            # The tools map is sparse, compaction counters are explicit.
            values = (
                c.get("microcompactions"),
                c.get("compactions"),
                r["tools"].get("project_read", 0),
                r["calls"],
                r["nano"],
                r["maxctx"],
            )
            require(
                all(type(x) is int and x >= 0 for x in values)
                and r["calls"] > 0
                and r["maxctx"] > 0,
                "invalid counters",
            )
            yield v, slot, 1 - r["reward"], *values


def summary(arms):
    obs = list(observations(arms))
    for v in (*VERSIONS, "all"):
        arm = [r for r in obs if v == "all" or r[0] == v]
        if not arm:
            continue
        for cond, pred in (
            ("all", lambda r: True),
            ("no_micro", lambda r: r[3] == 0),
            ("micro", lambda r: r[3] > 0),
        ):
            data = [r for r in arm if pred(r)]
            yield (
                v,
                cond,
                len(data),
                *(sum(r[i] for r in data) for i in range(2, 8)),
                max((r[8] for r in data), default=""),
            )


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(summary(paired88.experiments()))

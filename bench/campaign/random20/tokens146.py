"""Reported token volume per call. Counters do not identify generation settings."""

from random20 import count146, map138
from random20 import paired88 as p


def usage():
    peers = p.pinned("public110.csv", map138.PUBLIC)
    r = count146.unique(
        [
            x
            for x in peers
            if x["harness"] == count146.PEER and int(x["slot"]) in count146.MATCHED
        ]
    )
    inputs = count146.load()
    summary = count146.pairs(*inputs)
    birds = count146.unique(inputs[0])
    for s, row in summary.items():
        p.require(
            int(r[s]["calls"]) == row["peer"]
            and int(r[s]["solved"]) == row["peer_solved"],
            "usage mismatch",
        )
        for field in ("input", "output"):
            row["bird_" + field] = birds[s][field]
            row["peer_" + field] = int(r[s][field])
    return summary


def describe(rows):
    for name in ("bird", "peer"):
        calls = rows[name]
        output = rows[name + "_output"]
        yield (name, calls, rows[name + "_input"], output, round(output / calls, 1))


if __name__ == "__main__":
    rows = usage()
    for slot in count146.MATCHED:
        print(slot, *describe(rows[slot]))
    for slots in (count146.LOST, count146.MATCHED):
        print(len(slots), "slots", *describe(count146.totals(rows, slots)))

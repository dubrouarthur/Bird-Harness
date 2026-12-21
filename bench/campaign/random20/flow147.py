"""Transition counts only. No raw action, argument, path or output leaves memory."""

import csv
import itertools
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from random20 import batch146 as b
from random20 import events121 as e
from random20 import paired88 as p

if __package__:
    from . import contrast147 as c
else:
    import contrast147 as c

PIN = "8f0a578b42a7e1f5e83e081e44042bcdfb007c1da0ca92fa4a39573e56b9b73a"
READ = re.compile(r"(?:^|&&|;|\n)\s*(?:cat|rg|nl|grep|find|sed|ls|head|tail|wc)\b")


def measure(steps):
    seq = []
    extra = 0
    for step in steps:
        tools = step.get("tool_calls")
        if not tools:
            continue
        labels = set()
        for tool in tools:
            tags, cmd = e.classify(tool)
            if "view" in tags and not tags & {
                "edit",
                "suite",
                "review",
                "stage",
                "commit",
                "script",
                "example",
            }:
                labels.add("read")
                extra += max(0, len(READ.findall(cmd)) - 1)
            labels.update(tags)
        # One label per turn, edit > suite or probe > read marker > other.
        seq.append(
            "E"
            if "edit" in labels
            else "P"
            if labels & {"suite", "example"}
            else "R"
            if "read" in labels
            else "O"
        )
    seq = "".join(seq)
    i, j = seq.index("E"), seq.rindex("E")
    mid = seq[i : j + 1]
    return {
        "turns": len(seq),
        "first_edit": i + 1,
        "last_edit": j + 1,
        "edit_turns": mid.count("E"),
        "extra_read_markers": extra,
        "interior_reads": mid.count("R"),
        "interior_probes": mid.count("P"),
        "edit_then_edit": sum(
            x == "E" and y == "E" for x, y in itertools.pairwise(mid)
        ),
        "edit_then_read": mid.count("ER"),
        "read_runs3": sum(map(len, re.findall("R{3,}", seq))),
    }


def collect():
    metadata = b.metadata()
    refs = b.refs()
    p.require(set(metadata) == set(refs), "coverage")

    def fetch(k):
        raw = e.a.fetch(metadata[k])
        p.require(e.HASH(raw) == refs[k]["sha256"], "trajectory changed")
        return {"slot": k[0], "attempt": k[1], **measure(json.loads(raw)["steps"])}

    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(fetch, sorted(refs)))


def analyze(rows):
    base = c.observations()
    p.require([(r["slot"], r["attempt"]) for r in rows] == sorted(b.refs()), "slots")
    result = {}
    for r in rows:
        s, a = r["slot"], r["attempt"]
        x = base[s][a - 1]
        p.require(
            all(type(v) is int and v >= 0 and x.get(k, v) == v for k, v in r.items()),
            "profile",
        )
        den = r["edit_turns"] - 1
        span = r["last_edit"] - r["first_edit"] + 1
        p.require(
            den > 0
            and r["edit_then_edit"] + r["edit_then_read"] <= den
            and r["interior_reads"] + r["interior_probes"] + r["edit_turns"] <= span
            and r["extra_read_markers"] >= x["bundled_reads"],
            "counts",
        )
        result[s, a] = {
            "adjacent_edit_pct": 100 * r["edit_then_edit"] / den,
            "next_read_pct": 100 * r["edit_then_read"] / den,
            "mid_read_pct": 100 * r["interior_reads"] / span,
            "mid_probe_pct": 100 * r["interior_probes"] / span,
            "mid_edit_pct": 100 * r["edit_turns"] / span,
            "read_runs3": r["read_runs3"],
            "unfolded_reads": x["reads"] + r["extra_read_markers"],
            "extra_read_markers": r["extra_read_markers"],
        }
    return c.summarize(
        {
            s: {
                metric: (
                    sum(result[s, r["attempt"]][metric] for r in base[s] if r["passed"])
                    / 2,
                    next(
                        result[s, r["attempt"]][metric]
                        for r in base[s]
                        if not r["passed"]
                    ),
                )
                for metric in result[s, 1]
            }
            for s in c.pairs(base)
        }
    )


def load():
    return [
        {k: int(v) for k, v in r.items()}
        for r in p.pinned(Path(__file__).parent / "flow147.csv", PIN)
    ]


if __name__ == "__main__":
    if sys.argv[1:] == ["--fetch"]:
        data = collect()
        analyze(data)
        writer = csv.DictWriter(sys.stdout, fieldnames=data[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    else:
        print(json.dumps(analyze(load()), indent=2))

"""Audit paired DeepSWE delivery and generation cost on the fixed draw.
Use --refresh to read the pinned public checksums, otherwise offline.
Measured token counts use different backends and are descriptive only.
"""

import csv
import io
import json
import sys
from pathlib import Path

try:
    from . import audit99
    from . import controls79 as hub
    from . import paired88 as p
except ImportError:
    import audit99
    import controls79 as hub
    import paired88 as p

HERE = Path(__file__).parent


def read_public():
    index = json.loads(hub.checked_read(hub.INDEX, hub.INDEX_SHA, 1_000_000))
    records = []
    for c in index["cells"]:
        if (c["model"], c["benchmark"], c["effort"]) != (hub.MODEL, "deep-swe", "high"):
            continue
        path = c["path"] + "trials.csv"
        meta = index["files"][path]
        hub.require(
            path.startswith("results/") and 0 < meta["bytes"] <= 200_000, "metadata"
        )
        rows = hub.table(hub.checked_read(path, meta["sha256"], meta["bytes"]))
        for i, task in audit99.SLOTS.items():
            (r,) = (r for r in rows if r["attempt"] == "1" and r["task"] == task)
            hub.require(
                all(r[k] == c[k] for k in ("harness", "model", "benchmark", "effort"))
                and r["provider"] == "hf-endpoint",
                "provider",
            )
            solved = p.REFERENCE[c["harness"]][i]
            hub.require(
                r["verdict"] in ("pass", "fail")
                and int(r["verdict"] == "pass") == solved,
                "verdict",
            )
            records.append(
                [
                    c["harness"],
                    i,
                    solved,
                    int(r["calls"]),
                    int(r["input_tokens"]),
                    int(r["output_tokens"]),
                ]
            )
    hub.require(len(records) == 275, "incomplete public panel")
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["harness", "slot", "solved", "calls", "input", "output"])
    out.writerows(sorted(records))
    return stream.getvalue()


def measure():
    rows = list(csv.DictReader((HERE / "public110.csv").read_text().splitlines()))
    first = {**p.group(p.read())[0], **p.experiments()}
    pilots = {
        s: r for s, r in first[107].items() if s in audit99.SLOTS and s not in (12, 18)
    }
    expected = {(h, s) for h in p.REFERENCE for s in audit99.SLOTS}
    hub.require(
        len(rows) == 275 and {(r["harness"], int(r["slot"])) for r in rows} == expected,
        "coverage",
    )
    for r in rows:
        hub.require(
            int(r["solved"]) == p.REFERENCE[r["harness"]][int(r["slot"])], "receipt"
        )
    totals = {}
    for h in p.REFERENCE:
        matched = [r for r in rows if r["harness"] == h and int(r["slot"]) in pilots]
        totals[h] = tuple(
            sum(int(r[k]) for r in matched)
            for k in ("solved", "calls", "input", "output")
        )
    for v in (86, 107):
        a = [first[v][s] for s in pilots]
        totals[f"Bird {v}"] = tuple(
            sum(r[k] for r in a) for k in ("reward", "calls", "input", "output")
        )
    lines = [
        "| Harnais | Tâches résolues | Appels | Jetons en entrée | Jetons générés | Jetons générés par appel |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for h, (solved, calls, inputs, outputs) in sorted(
        totals.items(), key=lambda z: (-z[1][0], z[0])
    ):
        lines.append(
            f"| {h} | {solved}/{len(pilots)} | {calls} | {inputs} | {outputs} | {round(outputs / calls)} |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(
        read_public() if sys.argv[1:] == ["--refresh"] else measure(),
        end="\n" if not sys.argv[1:] else "",
    )

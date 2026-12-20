"""Public token accounting on the diagnostic first attempts. No inference."""
import json
from pathlib import Path
import csv
import io
import sys

try:
    from . import audit99, controls79 as hub, paired88
except ImportError:
    import audit99
    import controls79 as hub
    import paired88


PANEL = (4, 9, 10)
HERE = Path(__file__).parent
HARNESS = ("openhands-sdk", "deepseek-harness", "mini-swe-agent", "claude-code")


def measure():
    index = json.loads(hub.checked_read(hub.INDEX, hub.INDEX_SHA, 1_000_000))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["harness", "slot", "solved", "calls", "input_tokens", "output_tokens"])
    for h in HARNESS:
        cell, = (c for c in index["cells"] if c["harness"] == h and c["model"] == hub.MODEL
                 and c["benchmark"] == "deep-swe" and c["effort"] == "high")
        path = cell["path"] + "trials.csv"
        meta = index["files"][path]
        hub.require(path.startswith("results/") and 0 < meta["bytes"] <= 200_000, "metadata")
        rows = hub.table(hub.checked_read(path, meta["sha256"], meta["bytes"]))
        for i in PANEL:
            r, = (r for r in rows if r["attempt"] == "1" and r["task"] == audit99.SLOTS[i])
            hub.require(all(r[k] == cell[k] for k in ("harness", "model", "benchmark", "effort"))
                        and r["provider"] == "hf-endpoint", "provider")
            hub.require(r["verdict"] in ("pass", "fail") and
                        int(r["verdict"] == "pass") == paired88.REFERENCE[h][i], "verdict")
            writer.writerow([h, i, paired88.REFERENCE[h][i], r["calls"], r["input_tokens"], r["output_tokens"]])
    for v in (96, 97):
        arm = paired88.experiments()[v]
        for i in PANEL:
            r = arm[i]
            writer.writerow([f"bird-{v}", i, r["reward"], r["calls"], r["input"], r["output"]])
    return out.getvalue()


def summary(data):
    rows = list(csv.DictReader(io.StringIO(data)))
    for h in (*HARNESS, "bird-96", "bird-97"):
        chosen = [r for r in rows if r["harness"] == h]
        hub.require(sorted(int(r["slot"]) for r in chosen) == list(PANEL), "slots")
        solved, calls, inputs, outputs = [sum(int(r[k]) for r in chosen)
                                         for k in ("solved", "calls", "input_tokens", "output_tokens")]
        yield h, solved, calls, inputs, outputs, round(outputs/calls)


if __name__ == "__main__":
    if sys.argv[1:] == ["--refresh"]:
        print(measure(), end="")
    else:
        for record in summary((HERE / "calls99.csv").read_text()):
            print(*record)

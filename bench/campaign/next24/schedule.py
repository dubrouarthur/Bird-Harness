"""Pure allocation only. No submissions, project files, network or model calls."""
import csv
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
INVENTORY = "f2fc2d94911c96da79db811953345737e5e982b543e6006afb6603f05d913df1"


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def allocation():
    manifest = HERE.parent / "doubling.csv"
    raw = (HERE / "inventory.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != INVENTORY:
        raise ValueError("Check task metadata")
    config = json.loads(raw)
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != config["source_panel_sha256"]:
        raise ValueError("Panel order changed")
    panel = [r for r in load(manifest) if int(r["first_panel_size"]) <= 24]
    old = [r for r in panel if r["benchmark"] == "terminal-bench-2.1"]
    new = [r for r in panel if r["benchmark"] == "deep-swe"]
    if len(old) != 12 or len(new) != 12 or len({r["task"] for r in panel}) != 24:
        raise ValueError("Invalid panel membership")
    if load(HERE / "selection.csv") != new or [r["task"] for r in new] != [t["task"] for t in config["tasks"]]:
        raise ValueError("DeepSWE additions changed")
    if load(HERE / "pricing" / "panel.csv") != [{k: r[k] for k in ("benchmark", "task")} for r in panel]:
        raise ValueError("Cost simulation used different tasks")
    result = []
    for attempt in (1, 2, 3):
        for pair in zip(old, new, strict=True):
            for r in pair if attempt % 2 == 1 else reversed(pair):
                result.append([len(result) + 1, r["benchmark"], r["task"], attempt])
    return result


def plan_csv():
    result = io.StringIO()
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow(["slot", "benchmark", "task", "attempt"])
    writer.writerows(allocation())
    return result.getvalue()


if __name__ == "__main__":
    if (HERE / "schedule.csv").read_bytes() != plan_csv().encode():
        raise ValueError("Panel positions changed")
    print("24 tasks, 72 planned attempts. No inference.")

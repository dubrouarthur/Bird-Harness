"""Print a pinned Qwen comparison, keeping Bird's partial trials separate.

Run with python -B feedback84/leaders87.py from bench/campaign/random20.
No model, secret, ticket, reference code or local production access needed.
"""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median
from urllib.request import urlopen


def local(name):
    with (Path(__file__).resolve().parents[1] / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    url = ("https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/"
           "releases/v0.1.20/20261220T075659Z/index.json")
    with urlopen(url, timeout=40) as r:
        raw = r.read()
    assert hashlib.sha256(raw).hexdigest() == "f0b94bacaa3d30db0e95e1cf373919962f5a6763a0e962e0c0eb36167e486a5f"
    public = [x for x in json.loads(raw)["setups"]
              if x["model"] == "Qwen/Qwen4-35B-A3B-FP8" and x["effort"] == "high"]
    assert len(public) == len({x["harness"] for x in public}) == 25
    assert all(x["n_scored"] == 585 and x["n_tasks3"] == 195 for x in public)
    print("Hub groups", Counter(x["group"] for x in public))
    print("Harness / macro / >=1 pass in 3 / 3 passes in 3 / USD per solve")
    for x in sorted(public, key=lambda x: -x["macro"]):
        print(x["harness"], x["macro"], x["pass_any3"], x["pass_all3"], x["cost_per_pass"])

    # This intersection is local and uses first attempts. Do not rank it with the table above.
    local79 = local("matched79.csv")
    deep = {x["slot"] for x in local79 if x["benchmark"] == "deep-swe" and x["attempt"] == "1"}
    assert len(deep) == 5
    rivals = [r for r in local("controls79.csv") if r["slot"] in deep]
    assert len({(r["slot"], r["harness"]) for r in rivals}) == len(rivals) == 125
    for name in ("Bird 79", "all public", "claude-code", "openhands-sdk", "deepseek-harness"):
        if name == "Bird 79":
            records = [dict(x, verdict=x["status"]) for x in local79 if x["slot"] in deep]
        else:
            records = [r for r in rivals if name == "all public" or r["harness"] == name]
        print("matched DeepSWE", name, sum(r["verdict"] == "pass" for r in records),
              len(records), "calls", sum(int(r["calls"]) for r in records))

    data = local("action-profile.csv")
    assert len(data) == len({(r["task"], r["attempt"], r["harness"]) for r in data}) == 165
    assert all(r["status"] == "ok" for r in data)
    for verdict in ("pass", "fail"):
        panel = [r for r in data if r["verdict"] == verdict]
        print(verdict, len(panel), "first edit", median(int(r["first_edit"]) for r in panel),
              "first suite", median(int(r["first_suite"]) for r in panel),
              "post-edit suite", sum(int(r["last_suite"]) > int(r["last_edit"]) > 0 for r in panel),
              "post-edit review", sum(int(r["last_review"]) > int(r["last_edit"]) > 0 for r in panel))


if __name__ == "__main__":
    main()

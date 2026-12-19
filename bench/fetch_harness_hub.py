"""Export public, aggregate HLB 0.1.19 scores. Offline Bird results do not belong here."""
import csv
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://harness-hub-harness-leaderboard.hf.space/api/index"
VERSION = "0.1.19"
COLUMNS = [
    "model", "effort", "harness", "versions", "rank", "overall_rank", "overall",
    "macro", "ci_low", "ci_high", "terminal-bench-2.1", "deep-swe", "pass_all3",
    "cost_per_trial", "n_scored", "n_infra",
]


def rows(index):
    for model, entry in sorted(index["leaderboard"].items()):
        if model == "ricursiveAI/Ripple-65B-Preview":
            continue  # deprecated, not pooled into the aggregate
        for effort, view in sorted(entry["stages"]["full"]["efforts"].items()):
            # Preserve the board's own all-model aggregate and the seven individual settings.
            if (model == "_all") != (effort == "_all"):
                continue
            for harness in view["ranking"]:
                data = view["harnesses"][harness]
                yield {
                    **{k: data[k] for k in COLUMNS if k in data},
                    "model": model,
                    "effort": effort,
                    "harness": harness,
                    "versions": "|".join(data["versions"]),
                    "ci_low": data["ci"][0],
                    "ci_high": data["ci"][1],
                    **{k: data["benchmarks"][k]["rate"] for k in ("terminal-bench-2.1", "deep-swe")},
                }


def main():
    with urllib.request.urlopen(URL, timeout=30) as reply:
        raw = reply.read(8_000_000)
    index = json.loads(raw)
    if index["version"] != VERSION:
        raise SystemExit("HLB version changed. Review the protocol before updating this reference.")
    table = list(rows(index))
    if len(table) != 8 * 25:
        raise SystemExit("Unexpected HLB panel size. No output written.")
    dest = Path(sys.argv[1] if len(sys.argv) > 1 else "harness-hub-0.1.19.csv")
    with dest.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    print("Source", URL, index["generated_at"], hashlib.sha256(raw).hexdigest())
    print("Data", dest, len(table), hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

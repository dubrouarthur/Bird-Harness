"""Read-only public scores from frozen HLB 0.1.19. No candidate, tasks, graders, or traces."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TASKS = (
    "cancel-async-tasks",
    "constraints-scheduling",
    "sparql-university",
    "sqlite-db-truncate",
    "regex-log",
    "log-summary-date-ranges",
    "raman-fitting",
    "merge-diff-arc-agi-task",
    "regex-chess",
    "overfull-hbox",
    "largest-eigenval",
    "polyglot-c-py",
)
MODEL = "Qwen/Qwen4-35B-A3B-FP8"
EFFORT = "high"
INDEX_SHA = "0e4bd31e5082709927fb2dcdc908fb1487aba0fe05b5179262ca09a04ad478b8"


def csvtext(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = next((p for p in HERE.parents if (p / "compare_hlb.py").is_file()), None)
    if default is None:
        default = HERE.parents[1] / "v012/public/bench"
    parser.add_argument("--bench", type=Path, default=default)
    parser.add_argument("--plan", type=Path, help="Optional check against the ordered local panel")
    parser.add_argument("--online", action="store_true", help="Verify public Hub hashes, 26 files only")
    parser.add_argument("--write", action="store_true", help="Write counts and source references alongside this script")
    args = parser.parse_args()
    if args.plan:
        trials = json.loads(args.plan.read_text(encoding="utf-8"))
        if [(e["task"], e["attempt"]) for e in trials] != [(t, n) for n in (1, 2, 3) for t in TASKS]:
            raise ValueError("Panel order or repetitions changed")
    helper = args.bench / "compare_hlb.py"
    source = args.bench / "campaign/qwen-terminal-bench-2.1.csv"
    for f, h in ((helper, "0e5caf51316748597ea8779995aed069c38f360e8bf732ecc898d7468f8df5fb"),
                 (source, "cc3f8e3def7e907bf387f5121de604754bd4596929529dc55092503abf08682f")):
        if hashlib.sha256(f.read_bytes()).hexdigest() != h:
            raise ValueError(f"Unexpected reference version {f.name}")
    with source.open(newline="") as fp:
        reader = csv.DictReader(fp)
        names = reader.fieldnames[1:]
        data = {row["task"]: row for row in reader if row["task"] in TASKS}
    if set(data) != set(TASKS) or len(names) != 25 or len(set(names)) != 25:
        raise ValueError("Missing or repeated names")
    local = {name: ({t: int(data[t][name]) for t in TASKS}, 3) for name in names}
    if any(v not in range(4) for counts, _ in local.values() for v in counts.values()):
        raise ValueError("Invalid pass count")
    files = [("url", "sha256", "bytes")]
    if args.online:
        spec = importlib.util.spec_from_file_location("compare_hlb", helper)
        hlb = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hlb)
        hlb.TASKS = TASKS
        if hlb.INDEX_SHA != INDEX_SHA:
            raise ValueError("Wrong pinned index")

        def fetch(path, digest, cap):
            if path != hlb.INDEX and not path.endswith("/trials.csv"):
                raise ValueError("Non-score request")
            raw = hlb.checked_read(path, digest, cap)
            files.append((hlb.BUCKET + path, digest, len(raw)))
            return raw

        remote = hlb.controls(MODEL, EFFORT, fetch)
        if len(files) != 27 or remote != local:
            raise ValueError("Public trial files differ from committed counts")
        print("Verified SHA-256 for 1 frozen index and 25 trials.csv files. All 300 cells match.")
    rows = sorted([(h, *[c[t] for t in TASKS], sum(c.values())) for h, (c, _) in local.items()],
                  key=lambda r: (-r[-1], r[0]))
    out = {"counts.csv": csvtext([("harness", *TASKS, "total"), *rows])}
    summaries = [("panel", "tasks", "harnesses", "trials_per_harness", "passes", "trials",
                  "mean_pct", "median_passes", "minimum", "maximum", "leaders", "claude_code")]
    for panel, tasks in (("original_6", TASKS[:6]), ("additional_6", TASKS[6:]), ("all_12", TASKS)):
        scores = {h: sum(c[t] for t in tasks) for h, (c, _) in local.items()}
        wins, n = sum(scores.values()), len(tasks) * 3
        high = max(scores.values())
        leaders = "|".join(sorted(h for h, v in scores.items() if v == high))
        summaries.append((panel, len(tasks), len(scores), n, wins, n * len(scores),
                          f"{100 * wins / (n * len(scores)):.6f}", statistics.median(scores.values()),
                          min(scores.values()), high, leaders, scores["claude-code"]))
    out["summary.csv"] = csvtext(summaries)
    if args.online:
        out["sources.csv"] = csvtext([files[0], *sorted(files[1:])])
    for name, body in out.items():
        dest = HERE / name
        if args.write:
            dest.write_text(body, encoding="utf-8")
        elif dest.read_text(encoding="utf-8") != body:
            raise ValueError("Result changed: " + name)
    print(out["summary.csv"], end="")
    print("Per task", {t: sum(c[t] for c, _ in local.values()) for t in TASKS})


if __name__ == "__main__":
    main()

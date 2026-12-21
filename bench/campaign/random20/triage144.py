"""Compare public action markers and Bird telemetry without reading any solution."""

from statistics import median

from random20 import paired88 as p
from random20 import study121


def public():
    traces = study121.load()
    rows = p.pinned(
        "go123.csv", "6681ffe4fa563975bc769c900b7bc8706cccb8107f7d68807f1d33e839dab5ca"
    )
    go = {r["sha256"]: r for r in rows}
    p.require(len(rows) == len(go), "duplicate Go trace")
    for h in ("deepseek-harness", "openhands-sdk"):
        group = [r for r in traces if r["harness"] == h and r["slot"] in (14, 19)]
        p.require(
            len(group) == 6 and all(r["sha256"] in go for r in group),
            "missing action profile",
        )
        markers = [go[r["sha256"]] for r in group]
        yield (
            h,
            {
                "graded": len(group),
                "passed": sum(r["passed"] for r in group),
                "retested": sum(r["final_retest"] for r in group),
                "both": sum(
                    int(r["failed"]) > 0 and int(r["ok_footer"]) > 0 for r in markers
                ),
                **{
                    k: sum(int(r[k]) for r in markers)
                    for k in ("n_go", "failed", "ok_footer")
                },
            },
        )
    for outcome in (1, 0):
        sub = [r for r in traces if r["slot"] == 18 and r["passed"] == outcome]
        yield (
            ("slot18-solved" if outcome else "slot18-unsolved"),
            {
                "n": len(sub),
                "retested": sum(r["final_retest"] for r in sub),
                **{
                    k: median(r[k] for r in sub)
                    for k in ("calls", "suites", "test_edits")
                },
            },
        )


def bird():
    """Both directions matter. A local mixed result is not a grading rule."""
    for v, arm in p.experiments().items():
        if not 117 <= v <= 139:
            continue
        rows = [
            r
            for r in arm.values()
            if r["attempt"] == "1" and r["benchmark"] == "deep-swe"
        ]
        if not rows:
            continue
        measured = [
            r
            for r in rows
            if {"stale_checks", "failed_here"} <= r.get("counters", {}).keys()
        ]
        mixed = [
            r
            for r in measured
            if r["counters"]["failed_here"] and r["counters"]["stale_checks"]
        ]
        yield (
            v,
            {
                "graded": len(rows),
                "observed": len(measured),
                "mixed": len(mixed),
                "solved_mixed": sum(r["reward"] for r in mixed),
                "later_green": [
                    r["slot"]
                    for r in sorted(mixed, key=lambda x: x["slot"])
                    if (r.get("last_direct_green") or 0)
                    > (r.get("last_suite_nonzero") or 0)
                    > 0
                ],
            },
        )


if __name__ == "__main__":
    for name, stats in [*public(), *bird()]:
        print(name, stats)

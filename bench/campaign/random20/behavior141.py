"""Public action shapes and historical Bird stops. No calls, prompts or outputs."""

import csv
from pathlib import Path

from random20 import paired88 as ledger
from random20 import phase134, pressure140

HERE = Path(__file__).parent
PEERS = {
    "openhands-sdk": "1.62.0",
    "deepseek-harness": "0.2.2-rc.1",
    "mini-swe-agent": "2.4.6",
    "claude-code": "2.1.300",
}
need = ledger.require


def index(path, key):
    with (HERE / path).open() as f:
        rows = list(csv.DictReader(f))
    out = {r[key]: r for r in rows}
    need(len(out) == len(rows) and all(len(k) == 64 for k in out), "trace identities")
    return out


def joined():
    counts = index("counts118.csv", "file_sha256")
    markers = index("markers136.csv", "sha256")
    for sha, row in index("sequence100.csv", "sha256").items():
        name = row["harness"]
        if name not in PEERS:
            continue
        slot, attempt = int(row["slot"]), int(row["attempt"])
        c, m = counts[sha], markers[sha]
        need(
            row["version"] == PEERS[name]
            and slot in phase134.SLOTS
            and ledger.PLAN[slot]["task"] == c["task"]
            and row["turns"] == m["turns"]
            and row["batches"] == c["groups"]
            and row["verdict"] in ("pass", "fail")
            and all(row[k] == c[k] for k in ("harness", "attempt", "verdict", "calls")),
            "public trace mismatch",
        )
        yield {
            "harness": name,
            "slot": slot,
            "attempt": attempt,
            "passed": row["verdict"] == "pass",
            "batches": int(row["batches"]),
            "mixed": int(c["mixed_shell"]),
            "shells": int(c["multiple_shells"]),
            "calls": int(row["calls"]),
            "late": int(m["last_command"]) > int(row["last_edit"]) > 0,
        }


def peers():
    data = list(joined())
    expected = {(s, a) for s in phase134.SLOTS for a in range(1, 4)}
    for h in PEERS:
        subset = [r for r in data if r["harness"] == h]
        need(
            len(subset) == len(expected)
            and {(r["slot"], r["attempt"]) for r in subset} == expected,
            "missing or repeated public slot",
        )
        for group in ("first", "all", "pass", "fail"):
            rows = [
                r
                for r in subset
                if group == "all"
                or (group == "first" and r["attempt"] == 1)
                or group == ("pass" if r["passed"] else "fail")
            ]
            yield {
                "harness": h,
                "subset": group,
                "n": len(rows),
                **{
                    k: sum(r[k] for r in rows)
                    for k in ("passed", "calls", "batches", "mixed", "shells", "late")
                },
            }


def history(arms):
    # Frozen historical panel. An absent counter block never becomes a negative.
    rows = [arms[v][slot] for v, slot, *_ in pressure140.observations(arms)]
    for reward in (1, 0):
        trial = [r for r in rows if r["reward"] == reward]
        logs = []
        for r in trial:
            c = r["counters"]
            fields = (
                "tracked_checks",
                "open_checks",
                "stale_checks",
                "failed_here",
                "check_overflow",
            )
            if not any(k in c for k in fields):
                continue
            need(
                all(type(c.get(k)) is int and c[k] >= 0 for k in fields)
                and c["stale_checks"] + c["failed_here"]
                <= c["open_checks"]
                <= c["tracked_checks"] + c["check_overflow"],
                "inconsistent test counters",
            )
            logs.append(c)
        yield {
            "outcome": "pass" if reward else "fail",
            "n": len(trial),
            "patch": sum(r["patch"] > 0 for r in trial),
            "old_failed": sum(r["p2p_passed"] < r["p2p_total"] for r in trial),
            "partial": sum(0 < r["f2p_passed"] < r["f2p_total"] for r in trial),
            "answer_assertion": sum(
                r["patch"] > 0
                and r["stop"] == "answer"
                and r["postgrade_classes"].get("assertion", 0) > 0
                for r in trial
            ),
            "calls": sum(r["calls"] for r in trial),
            "mixed_refusals": sum(
                r["tools"].get("invalid_mixed_actions", 0) for r in trial
            ),
            "answer": sum(r["stop"] == "answer" for r in trial),
            "open_issue": sum(r["open_issue"] is True for r in trial),
            "reported": len(logs),
            "open_checks": sum(c["open_checks"] for c in logs),
            "stale": sum(c["stale_checks"] for c in logs),
            "only_stale": sum(0 < c["open_checks"] == c["stale_checks"] for c in logs),
            "current_failure": sum(c["failed_here"] > 0 for c in logs),
            "no_micro": sum(c["counters"]["microcompactions"] == 0 for c in trial),
            **{
                k: sum(r["tools"].get(k, 0) > 0 for r in trial)
                for k in (
                    "invalid_mixed_actions",
                    "multiple_commands",
                    "invalid_edit",
                    "err_project_edit",
                    "invalid_read_cli",
                )
            },
        }


def within():
    """Equal weight per task × harness with both outcomes, intervals by task."""
    from statistics import mean

    from random20 import study121

    traces = study121.load()
    study121.enrich(traces)
    rows = [
        r
        for r in traces
        if r["slot"] in phase134.SLOTS
        and r["harness"] in ("openhands-sdk", "deepseek-harness")
    ]
    need(len(rows) == 66, "public panel")
    for label, measure in (
        *study121.measures(),
        ("Early test marker", lambda x: 100 * x["authored_early"]),
        ("Final green marker", lambda x: 100 * x["green_after_last"]),
    ):
        pairs = study121.contrast(rows, measure)
        success, failed = (mean(xs) for xs in zip(*pairs.values()))
        low, high = study121.interval(pairs)
        yield {
            "metric": label,
            "groups": len(pairs),
            "tasks": len({k[0] for k in pairs}),
            "pass": round(success, 2),
            "fail": round(failed, 2),
            "delta": round(success - failed, 2),
            "lo": round(low, 2),
            "hi": round(high, 2),
        }


def table(rows):
    rows = list(rows)
    return (
        "\n".join([",".join(rows[0]), *[",".join(map(str, r.values())) for r in rows]])
        + "\n"
    )


if __name__ == "__main__":
    print(
        table(peers())
        + "\n"
        + table(history(ledger.experiments()))
        + "\n"
        + table(within()),
        end="",
    )

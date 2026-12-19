"""Reconcile the diagnostic report with the paired receipts and Qwen panel, without inference."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    rows = read("paired.csv")
    assert len(rows) == len({(r["panel"], r["folder"], r["case"]) for r in rows}) == 28
    assert all(r["exits"].startswith("1 ") and r["exits"].endswith(" 0") for r in rows)
    assert sum(int(r["turns"]) for r in rows) == 222
    assert sum(int(r["tools"]) for r in rows) == 190
    for field, counts in [("published_hint", [0, 0]), ("initial_prototype_hint", [11, 5]),
                          ("revised_prototype_hint", [11, 0])]:
        assert all(r[field] in {"0", "1"} for r in rows)
        assert [sum(int(r[field]) for r in rows if r["expected_hint"] == s) for s in ("1", "0")] == counts
    local = read("../twelve/by_task.csv")
    refs = read("../twelve/references/task_metrics.csv")
    text = (HERE / "README.md").read_text(encoding="utf-8")
    for task in ("sqlite-db-truncate", "overfull-hbox", "regex-chess"):
        own, = [r for r in local if r["panel"] == task and r["version"] == "33"]
        selected = [own]
        for name in ("copilot-cli", "mini-swe-agent", "codex"):
            ref, = [r for r in refs if r["harness"] == name and r["task"] == task]
            selected.append(ref)
        line = " | ".join(f"{r['passes']}/3 · {r['calls']}" for r in selected)
        if line not in text:
            raise ValueError(f"Stale table for {task}")
    print("28 scripted cases and 12 task aggregates verified")


if __name__ == "__main__":
    main()

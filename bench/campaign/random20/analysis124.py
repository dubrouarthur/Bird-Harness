"""Reproduce the sensitivity checks on public action metadata, with no network calls."""
from collections import defaultdict
from statistics import mean

from random20 import study121 as study


def observations():
    rows = study.load()
    study.enrich(rows)
    return [r for r in rows if "authored_early" in r]


def paired(rows, field, ratio=None):
    """Match only different outcomes on the same task and harness, then average per cell."""
    groups = defaultdict(lambda: ([], []))
    for row in rows:
        groups[row["slot"], row["harness"]][row["passed"]].append(row)
    result = {}
    for key, (losses, wins) in groups.items():
        pairs = [(w[field], l[field]) for w in wins for l in losses
                 if ratio is None or max(w["calls"], l["calls"]) <= ratio * min(w["calls"], l["calls"])]
        if pairs:
            result[key] = tuple(mean(col) for col in zip(*pairs))
    return result


def compare(rows, field, ratio=None):
    cells = paired(rows, field, ratio)
    by_task = defaultdict(list)
    for (slot, _), (win, loss) in cells.items():
        by_task[slot].append(win - loss)
    return (len(cells), mean(a for a, _ in cells.values()), mean(b for _, b in cells.values()),
            mean(mean(values) for values in by_task.values()))


def report():
    rows = observations()
    no_path = {h for h in study.AGENTS if not any(r["test_edits"] for r in rows if r["harness"] == h)}
    print("No visible test-file edit", sorted(no_path))
    for name, group in [
        ("All", rows),
        ("At least one named test edit in harness", [r for r in rows if r["harness"] not in no_path]),
        ("Named test edit in both trials", [r for r in rows if r["test_edits"]]),
    ]:
        n, a, b, delta = compare(group, "authored_early")
        print(name, n, f"success {a:.2%}, failure {b:.2%}, task-weighted difference {delta:+.2%}")
    for field in ("suite_actions", "scopes"):
        n, a, b, _ = compare(rows, field, ratio=1.25)
        print(field, n, f"success {a:.2f}, failure {b:.2f}")


if __name__ == "__main__":
    report()

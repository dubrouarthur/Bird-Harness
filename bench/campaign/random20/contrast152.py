"""Offline audit of verified outcomes and public action counts. No task contents."""

from statistics import mean

from random20 import paired88 as p
from random20 import panel147, study121


def grouped(data):
    shared = {i for _, _, _, ids, _ in panel147.compare(data) for i in ids}
    p.require(shared == set(range(1, 21)) - {2, 3}, "H147 intersection changed")
    groups = {key: [] for key in ("empty", "submitted", "solved", "terminal")}
    for slot in sorted(shared):
        r = data[147][slot]
        if r["benchmark"] != "deep-swe":
            groups["terminal"].append(slot)
        elif r["reward"]:
            groups["solved"].append(slot)
        elif r["patch"]:
            groups["submitted"].append(slot)
        else:
            p.require(r.get("dirty") is True, "empty with unknown working tree")
            groups["empty"].append(slot)
    return groups


def paired(rows, indicator):
    pairs = study121.contrast(rows, indicator)
    if not pairs:
        return None
    win, lose = (mean(group) for group in zip(*pairs.values()))
    # Each retained harness/task cell contributes once, regardless of which
    # outcome has two attempts. Drop one entire task, never one attempt.
    slots = {s for s, _ in pairs}
    diffs = (
        [
            mean(a - b for (s, _), (a, b) in pairs.items() if s != excluded)
            for excluded in slots
        ]
        if len(slots) > 1
        else []
    )
    return len(pairs), win, lose, (min(diffs), max(diffs)) if diffs else None


def report():
    data = p.experiments()
    groups = grouped(data)
    rows = study121.load()
    study121.enrich(rows)
    for key, ids in groups.items():
        print(key, ids)
        for version in panel147.VERSIONS:
            items = [data[version][i] for i in ids]
            print(
                version,
                "wins, calls, nanoUSD",
                *(sum(x[f] for x in items) for f in ("reward", "calls", "nano")),
            )
        for name in ("openhands-sdk", "qwen-code", "deepseek-harness"):
            attempts = []
            for n in (1, 2, 3):
                selected = [
                    r
                    for r in rows
                    if r["slot"] in ids and r["harness"] == name and r["attempt"] == n
                ]
                p.require(len(selected) == len(ids), "missing public trial")
                for r in selected:
                    p.require(
                        r["calls"]
                        == p.PUBLIC_METERS[name][r["slot"] + (n - 1) * 20][0],
                        "calls",
                    )
                attempts.append(
                    (
                        sum(r["passed"] for r in selected),
                        sum(r["calls"] for r in selected),
                    )
                )
            print(name, attempts)
    partial = [data[147][i] for i in groups["submitted"]]
    for prefix in ("p2p", "f2p"):
        passed, total = (
            sum(r[f"{prefix}_{f}"] for r in partial) for f in ("passed", "total")
        )
        print(
            prefix,
            passed,
            total,
            "one short",
            sum(r[f"{prefix}_total"] - r[f"{prefix}_passed"] == 1 for r in partial),
        )
    panel = sorted(i for ids in groups.values() for i in ids)
    for label, delta in [("lost", -1), ("gained", 1)]:
        print(
            label,
            [
                s
                for s in panel
                if data[147][s]["reward"] - data[117][s]["reward"] == delta
            ],
        )
    ds = [r for r in rows if p.PLAN[r["slot"]]["benchmark"] == "deep-swe"]
    focus = [r for r in ds if r["slot"] in groups["submitted"]]
    for title, sample in [
        ("all", ds),
        ("submitted", focus),
        (
            "submitted with review and commit markers",
            [r for r in focus if study121.after(r)],
        ),
        *(
            (h, [r for r in focus if r["harness"] == h])
            for h in ("openhands-sdk", "qwen-code", "deepseek-harness")
        ),
    ]:
        print(title, len(sample))
        print(
            "recovered among observed failures",
            paired(
                [r for r in sample if r["failures"] > 0], lambda r: r["recovered_scope"]
            ),
        )
        for name, fn in (
            ("early assertion", lambda r: r["authored_early"]),
            ("multiple scopes", lambda r: int(r["scopes"] >= 2)),
            ("green after last edit", lambda r: r["green_after_last"]),
            ("recovered scope", lambda r: r["recovered_scope"]),
            ("calls", lambda r: r["calls"]),
        ):
            print(name, paired(sample, fn))


if __name__ == "__main__":
    report()

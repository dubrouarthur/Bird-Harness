"""Match two public feature sets and keep Bird's differently measured signals separate."""

from itertools import product

from random20 import analysis125, analysis136, ledger138, paired88, phase134


def join(markers, checks):
    require = paired88.require
    expected = set(product(phase134.PEERS, phase134.SLOTS, (1, 2, 3)))
    facts = {a["sha256"]: a for a in checks}
    require(len(facts) == len(checks) == 396, "duplicate or missing reference")
    require(
        len(markers) == len({r["sha256"] for r in markers}) == len(expected) == 165,
        "panel size",
    )
    public = []
    for m in markers:
        f = facts.get(m["sha256"])
        require(
            f is not None
            and all(
                f[k] == m[k]
                for k in ("harness", "slot", "attempt", "passed", "turns", "last_edit")
            ),
            "identity mismatch",
        )
        key = m["harness"], m["slot"], m["attempt"]
        require(
            key in expected and m["last_edit"] > 0 and f["edited"] == 1,
            "panel identity",
        )
        expected.remove(key)
        mention, command = (
            m["last_" + k] > m["last_edit"] for k in ("mention", "command")
        )
        require(not f["selected"] or command, "unexpected scope")
        require(f["seen_failure"] == f["local_failed_last"], "failure marker")
        require(
            not f["filtered_green"] or f["filtered"] and f["green_after_last"],
            "positive marker",
        )
        public.append(
            {
                "harness": m["harness"],
                "slot": m["slot"],
                "attempt": m["attempt"],
                "passed": m["passed"],
                "mention": mention,
                "command": command,
                "selected": f["selected"],
                "filtered": f["filtered"],
                "green": f["filtered_green"],
                "negative": f["seen_failure"],
            }
        )
    return public


def signals(rows):
    clear = [r for r in rows if r["green"] and not r["negative"]]
    return {
        "trials": len(rows),
        "both": sum(r["mention"] and r["command"] for r in rows),
        "mention_only": sum(r["mention"] and not r["command"] for r in rows),
        "command_only": sum(r["command"] and not r["mention"] for r in rows),
        "neither": sum(not r["command"] and not r["mention"] for r in rows),
        "selected": sum(r["selected"] for r in rows),
        "filtered": sum(r["filtered"] for r in rows),
        "favorable": sum(r["green"] for r in rows),
        "clear": len(clear),
        "failed_among_clear": sum(not r["passed"] for r in clear),
    }


def paired(rows, version):
    # An absent or earlier host marker says nothing about the outcome of a check.
    # Local signals and the public text detector use different units and definitions.
    arm = paired88.experiments()[version]
    bird = {i: t for i, t in arm.items() if i in phase134.SLOTS}
    slots = set(bird)
    paired88.require(
        all(
            t["attempt"] == "1"
            and t["revision"] == paired88.PILOTS[version]
            and t["benchmark"] == "deep-swe"
            and t["local_loopback"]
            for t in bird.values()
        ),
        "profile",
    )
    grades = {i: t["reward"] for i, t in bird.items()}
    tagged = [
        i
        for i, t in bird.items()
        if "last_direct_green" in t
        and "last_write_ok" in t
        and 0 < t["last_write_ok"] < t["last_direct_green"] <= t["calls"]
    ]
    totals = {"Bird": (sum(grades.values()), sum(t["calls"] for t in bird.values()))}
    for name in phase134.PEERS:
        trials = [
            r
            for r in rows
            if r["harness"] == name and r["slot"] in slots and r["attempt"] == 1
        ]
        paired88.require(
            len(trials) == len(slots) == len({r["slot"] for r in trials}),
            "first attempts",
        )
        paired88.require(
            all(paired88.REFERENCE[name][r["slot"]] == r["passed"] for r in trials),
            "grades",
        )
        totals[name] = (
            sum(r["passed"] for r in trials),
            sum(r["calls"] for r in trials),
        )
    return len(slots), totals, len(tagged), sum(not grades[i] for i in tagged)


def inference():
    older, missing = analysis136.audit()
    recovery = ledger138.audit()
    paired88.require(
        set(ledger138.JOBS).isdisjoint(job for v, job in analysis136.SCHEDULE),
        "overlap",
    )
    combined = {}
    for label, classes in (
        ("graded", ["restored", "repeated"]),
        ("partial", ["partial"]),
    ):
        combined[label] = {
            k: older[label, k] + sum(recovery[name][k] for name in classes)
            for k in ("slots", "calls", "nano")
        }
    return combined, len(missing)


if __name__ == "__main__":
    markers = analysis136.public()
    observations = join(markers, analysis125.sample())
    print("All", signals(observations))
    for harness in phase134.PEERS:
        print(
            harness, signals([row for row in observations if row["harness"] == harness])
        )
    for v in (117, 119, 120):
        print("H", v, paired(markers, v))
    print("14 jobs incl. repetitions, inference only", inference())

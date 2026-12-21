"""Reconcile the frozen H124 and H126 batches without crediting missing verdicts."""
from collections import Counter

from random20 import markers136, paired88

PEERS_SHA = "bf45870676026f9ff53f60c8a1b6fddceb97696f6b24b44cc7a3c69acf3cdcd5"
INCOMPLETE_SHA = "42cebff1ca90750cf4d759aa63575f8bb8a425f2ab0df288b789e7c61ddb3b54"
SCHEDULE = {
    (124, "6b286403b24e6835cb5caeeb"): [14, 19, 4, 10],
    (124, "6b286404b24e6835cb5caeed"): [7, 12, 17],
    (124, "6b2864051ba84414f288119b"): [9, 15, 18, 3],
    (124, "6b2864061ba84414f288119f"): [1, 6, 8, 13, 20],
    (124, "6b286407b24e6835cb5caeef"): [2, 5, 11, 16],
    (126, "6b2869d3b24e6835cb5cb33d"): [15, 7, 9, 12, 17],
    (126, "6b2869d4b24e6835cb5cb33f"): [14, 19, 4, 10, 18, 3],
    (126, "6b2869d5b24e6835cb5cb343"): [13, 2, 1, 6, 8, 5, 11, 16, 20],
}


def audit():
    trials = paired88.experiments()
    graded = [t for v in (124, 126) for t in trials[v].values() if (v, t.get("profile_job")) in SCHEDULE]
    partial = paired88.pinned("interruptions136.csv", INCOMPLETE_SHA)
    return ledger(graded, partial)


def ledger(graded, partial):
    slots = {(v, s): job for (v, job), batch in SCHEDULE.items() for s in batch}
    check = paired88.require
    check(set(slots) == {(v, s) for v in (124, 126) for s in range(1, 21)}, "draw")
    totals = Counter()
    seen = set()
    for kind, records, cash in (("graded", graded, "nano"), ("partial", partial, "nano_usd")):
        for r in records:
            key = v, slot = int(r["v"]), int(r["slot"])
            check(key in slots and key not in seen, "duplicate or unknown slot")
            check(r["profile_job"] == slots[key] and r["revision"] == paired88.PILOTS[v], "wrong launch")
            check(r["benchmark"] == paired88.PLAN[slot]["benchmark"], "wrong suite")
            if kind == "partial":
                check("reward" not in r and r["source"] in ("meter", "incident"), "ungraded")
                check(all(not r[field] or 0 < int(r[field]) < int(r["calls"]) for field in
                          ("first_write_request", "last_write_ok", "first_test_like", "last_test_like")), "phase")
            else:
                check(r["reward"] in (0, 1) and r["attempt"] == "1", "verdict")
            check(int(r["calls"]) > 0 and int(r[cash]) >= 0, "meter")
            seen.add(key)
            totals[kind, "slots"] += 1
            totals[kind, "calls"] += int(r["calls"])
            totals[kind, "nano"] += int(r[cash])
    # No summation or zero imputation for missing receipts.
    return totals, sorted(set(slots) - seen)


def public():
    data = paired88.pinned("markers136.csv", PEERS_SHA)
    known = {r["sha256"]: r for r in markers136.panel().values()}
    paired88.require(len(known) == len(data) == 165 and set(known) == {r["sha256"] for r in data}, "traces")
    rows = []
    for item in data:
        row = known[item["sha256"]]
        m = {k: int(item[k]) for k in markers136.FIELDS[1:]}
        paired88.require(row["turns"] == m["turns"] and min(m.values()) >= 0, "turn convention")
        paired88.require(0 <= m["mentions"] - m["mention_only"] == m["commands"] - m["command_only"], "join")
        for key in ("mention", "command"):
            first, last = m["first_" + key], m["last_" + key]
            paired88.require((1 <= first <= last <= row["turns"]) if m[key + "s"] else first == last == 0, "bounds")
        rows.append(row | m)
    return rows


def summary(rows):
    return (len(rows), *(sum(r[k] for r in rows) for k in ("mentions", "commands", "mention_only", "command_only")),
            *(sum(r[k + "_mention"] != r[k + "_command"] for r in rows) for k in ("first", "last")),
            *(sum(0 < r["first_" + k] < r["first_edit"] for r in rows) for k in ("mention", "command")),
            *(sum(r["last_" + k] > r["last_edit"] > 0 for r in rows) for k in ("mention", "command")))


if __name__ == "__main__":
    print("Metered totals and missing meters", audit())
    rows = public()
    print("harness, trials, mentions, commands, mention_only, command_only, first_changed, last_changed,"
          " early_mention, early_command, late_mention, late_command")
    print("All", *summary(rows))
    for name in markers136.phase134.PEERS:
        print(name, *summary([r for r in rows if r["harness"] == name]))
    for r in rows:
        if r["slot"] == 15 and r["attempt"] == 1:
            print("Slot 15", r["harness"], r["first_mention"], r["first_command"], r["last_edit"],
                  r["last_command"], r["turns"], r["passed"])

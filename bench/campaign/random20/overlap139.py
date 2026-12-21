"""Audit the fixed first attempts. Input costs are per whole trajectory only."""

from fractions import Fraction
from statistics import median

from random20 import paired88, phase134

FIELDS = ("reward", "calls", "nano", "observed", "overlap", "reads")


def samples(arms):
    require = paired88.require
    rows = {}
    for version in (119, 120):
        require(phase134.SLOTS <= set(arms[version]), "missing first attempt")
        for slot in sorted(phase134.SLOTS):
            r = arms[version][slot]
            require(
                (
                    r["slot"],
                    r["v"],
                    r["attempt"],
                    r["task"],
                    r["revision"],
                    r["benchmark"],
                )
                == (
                    slot,
                    version,
                    "1",
                    paired88.PLAN[slot]["task"],
                    paired88.PILOTS[version],
                    "deep-swe",
                )
                and r["local_loopback"] is True,
                "wrong task or profile",
            )
            c, t = r["counters"], r["tools"]
            seen, new = c["source_rows"], c["new_rows"]
            require(0 <= new <= seen and seen > 0, "missing or inconsistent coverage")
            values = (
                r["reward"],
                r["calls"],
                r["nano"],
                seen,
                seen - new,
                t["project_read"],
            )
            require(
                all(type(v) is int and v >= 0 for v in values), "invalid observation"
            )
            require(values[0] in (0, 1), "invalid report")
            rows[version, slot] = dict(zip(FIELDS, values, strict=True))
    return rows


def observed_pairs(arms, key, counter):
    # Sparse counters are not evidence of zero. Compare only observed pairs.
    slots = sorted(
        s for s in phase134.SLOTS if all(counter in arms[v][s][key] for v in (119, 120))
    )
    return slots, tuple(
        sum(arms[v][s][key][counter] for s in slots) for v in (119, 120)
    )


def summary(rows):
    panels = {}
    gaps = []
    for slot in sorted(phase134.SLOTS):
        before, after = [rows[v, slot] for v in (119, 120)]
        gaps.append(
            Fraction(after["overlap"], after["observed"])
            - Fraction(before["overlap"], before["observed"])
        )
        panels.setdefault((before["reward"], after["reward"]), []).append(slot)
    panels["all"] = sorted(phase134.SLOTS)
    report = {}
    for kind, slots in panels.items():
        report[kind] = (
            slots,
            {
                version: {k: sum(rows[version, i][k] for i in slots) for k in FIELDS}
                for version in (119, 120)
            },
        )
    return report, sum(g > 0 for g in gaps), median(gaps)


if __name__ == "__main__":
    report, higher, change = summary(samples(paired88.experiments()))
    print(
        "Higher overlap fraction",
        higher,
        "of",
        len(phase134.SLOTS),
        "median paired difference (pp)",
        round(float(100 * change), 3),
    )
    for label, (slots, arms) in report.items():
        print(label, slots)
        for version, totals in arms.items():
            print(version, totals)
    for key, counter in [
        ("counters", "revision_events"),
        ("counters", "revision_probes"),
        ("counters", "revision_reviews"),
        ("tools", "err_project_edit"),
    ]:
        print(counter, observed_pairs(paired88.experiments(), key, counter))

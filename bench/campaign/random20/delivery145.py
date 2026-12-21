"""Same-panel comparison and action contrasts. Offline, no task text or patches."""

from statistics import mean

from random20 import paired88 as p

VERSIONS = (117, 120, 139)
# Pin the observation set, so a missing receipt cannot improve the table.
SLOTS = tuple(i for i in range(1, 21) if i != 3)


def compare(data):
    records = []
    for s in SLOTS:
        plan = p.PLAN[s]
        counts = set()
        for v in VERSIONS:
            r = data.get(v, {}).get(s)
            p.require(
                r and r["v"] == v and r["slot"] == s and plan["attempt"] == "1",
                "missing or mismatched first attempt",
            )
            if plan["benchmark"] == "deep-swe":
                p.require(
                    r.get("local_loopback") is True
                    and r.get("host_pin_expanded") is (s == 12),
                    "network profile",
                )
                counts.add((r["f2p_total"], r["p2p_total"]))
            else:
                counts.add(r["ctrf"]["tests"])
            records.append(r)
        p.require(len(counts) == 1, "different test totals")
    arms, _ = p.group(records, versions={v: p.PILOTS[v] for v in VERSIONS})
    controls = {k: p.score(row, SLOTS) for k, row in p.REFERENCE.items()}
    p.require(len(controls) == 25, "reference size")
    best = max(controls, key=controls.get)
    p.require(
        best == "openhands-sdk" and list(controls.values()).count(controls[best]) == 1,
        "review best public label",
    )
    results = {}
    for v, arm in arms.items():
        rewards = {s: r["reward"] for s, r in arm.items()}
        macro = p.score(rewards, SLOTS)
        rank = 1 + sum(x > macro for x in controls.values())
        results[v] = {
            "macro": macro,
            "rank": ("=" if macro in controls.values() else "") + str(rank),
            "solved": sum(rewards.values()),
            "calls": sum(r["calls"] for r in arm.values()),
            "nano": sum(r["nano"] for r in arm.values()),
            "gains": [s for s in SLOTS if rewards[s] > arms[117][s]["reward"]],
            "losses": [s for s in SLOTS if rewards[s] < arms[117][s]["reward"]],
        }
    return results, controls[best]


def percent(value, en):
    return f"{float(value) * 100:.1f}".replace(".", "." if en else ",") + (
        "%" if en else " %"
    )


def panel(data, en, path):
    tr = lambda a, b: a if en else b
    scores, best = compare(data)
    lines = [
        tr(
            "### Qwen4-35B-A3B · High effort · 19 shared tasks",
            "### Qwen4-35B-A3B · Effort élevé · 19 tâches communes",
        ),
        "",
        tr(
            "Local comparison with 25 public harnesses. The draw covers 20/195 tasks (10.26%). "
            "19/195 (9.74%) have a first verdict for all three revisions. Slot 3 is excluded for everyone. "
            "DeepSWE (10 tasks) and Terminal-Bench (9) each weigh 50%.",
            "Comparaison locale avec 25 harnais publics. Sur les 20/195 tâches tirées (10,26 %), "
            "19/195 (9,74 %) ont un premier verdict pour les trois versions. La tâche 3 est exclue pour tous. "
            "DeepSWE (10 tâches) et Terminal-Bench (9) pèsent chacun 50 %.",
        ),
        "",
        tr(
            "| Bird | Solved | Macro | Local rank | Gains / losses vs H117 | Calls | Inference USD |",
            "| Bird | Résolues | Macro | Rang local | Gains / pertes face à H117 | Appels | Inférence USD |",
        ),
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for v, r in scores.items():
        change = "—" if v == 117 else f"{len(r['gains'])} / {len(r['losses'])}"
        cost = f"{r['nano'] / 1e9:.4f}".replace(".", "." if en else ",")
        lines.append(
            f"| H{v} | {r['solved']}/19 | {percent(r['macro'], en)} | {r['rank']}/26 "
            f"| {change} | {r['calls']} | {cost} |"
        )
    value = percent(best, en)
    return lines + [
        "",
        tr(
            f"**OpenHands SDK leads this sample at {value}.** Costs cover graded attempts only, excluding hosting. "
            f"Bird has no official rank. [H145 offline checks and public action study]({path}/audit145.md).",
            f"**OpenHands SDK arrive en tête de cet échantillon avec {value}.** Coûts des essais notés, hors hébergement. "
            f"Bird n’a pas de rang officiel. [Contrôles locaux H145 et analyse des actions publiques]({path}/audit145.md).",
        ),
        "",
    ]


def bird_review(data):
    """Positive observations only. An absent marker says nothing about shell commands."""
    compare(data)
    failures = {}
    for s in SLOTS:
        row = data[139][s]
        if row["benchmark"] != "deep-swe" or row["reward"]:
            continue
        write = row["last_write_ok"]
        review = row.get("last_diff_or_status")
        green = row.get("last_direct_green")
        p.require(
            type(write) is int
            and 0 < write <= row["calls"]
            and type(row["dirty"]) is bool
            and all(
                n is None or (type(n) is int and 0 < n <= row["calls"])
                for n in (review, green)
            ),
            "invalid event sequence",
        )
        failures[s] = (
            (review or 0) > write and not row["dirty"],
            (green or 0) > write,
            row["postgrade_classes"].get("assertion", 0) > 0,
        )
    return failures


def review_study():
    from random20 import study121

    rows = [r for r in study121.load() if p.PLAN[r["slot"]]["benchmark"] == "deep-swe"]
    edits = [r for r in rows if r["edits"]]

    def both(r):
        return min(r["review_last"], r["last_commit"]) > r["last_edit"]

    marked = [r for r in edits if both(r)]
    after = lambda r: r["review_last"] > r["last_commit"]
    later = sum(map(after, marked))
    same = sum(r["review_last"] == r["last_commit"] for r in marked)

    def stats(sample, metric):
        cells = study121.contrast(sample, lambda r: 100 * metric(r))
        win, loss = map(mean, zip(*cells.values()))
        return (
            len(cells),
            len({k[0] for k in cells}),
            *(round(x, 1) for x in (win, loss, win - loss, *study121.interval(cells))),
        )

    return {
        "counts": (
            len(rows),
            len(edits),
            len(marked),
            sum(r["passed"] for r in marked),
        ),
        "order": (later, same, len(marked) - later - same),
        "both": stats(edits, both),
        "later": stats(marked, after),
    }


if __name__ == "__main__":
    print(compare(p.experiments()))
    print(review_study())
    print(bird_review(p.experiments()))

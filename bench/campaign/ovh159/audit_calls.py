"""Offline cross-check of two fixed H159 projections and twelve frozen Hub trials.

From bench/campaign, run PYTHONPATH=..:. python -BP -m ovh159.audit_calls
to reproduce the tables in calls.md. No trajectory, network or agent required.
"""

from hashlib import sha256
from pathlib import Path
from statistics import median

from ovh159 import public_replay, timing
from random20 import collect159, paired88, study121
from random20.paired88 import require

HERE = Path(__file__).parent
SLOTS = (14, 15)
ACTIONS_PIN = "7c00100f14075ac1ff2438f40df46647a49a505e59c47f15ed3a871e1d9657c8"
GRADES_PIN = "b8e4d39eb90ebedf5e1efdaae9677744bf173036f46829942434d9d1a4fbaa4a"
LABEL = {"mini-swe-agent": "mini", "openhands-sdk": "OpenHands"}


def phases(n, start, end):
    """Count both edit boundaries in the middle phase, including singleton edits."""
    require(1 <= start <= end <= n, "missing or unordered edit")
    return start - 1, end - start + 1, n - end


def bird(line, row):
    """Map request ordinals to tool-bearing turns, preserving grouped actions."""
    info = timing.decode(line, row)
    groups = line.split()[2].split(".")
    turns = {}
    edits = []
    actions = 0
    non_actions = str.maketrans("", "", "bd-")
    for call, group in enumerate(groups, 1):
        # A recorded tool error/denial (f) is an action. A format rejection
        # (b), repetition refusal (d) or empty response (-) is not.
        actual = group.translate(non_actions)
        if actual:
            turns[call] = len(turns) + 1
            actions += len(actual)
        if set(group) & set("AW"):
            edits.append(call)
    require(edits and edits[0] == info["first_saved_edit"], "missing saved edit")

    def suite_turn(field):
        i = row[field]
        require(i in turns and set(groups[i - 1].lower()) & set("xeut"), "suite index")
        return turns[i]

    first, last = edits[0], edits[-1]
    require(
        first == row["first_write_request"] and last == row["last_write_ok"],
        "write counters disagree on frozen trials",
    )
    require(len(turns) == row["tools"]["native_batches"], "batch mismatch")
    first_write = next((i for i, g in enumerate(groups, 1) if "W" in g), None)
    changes = [i for i, g in enumerate(groups, 1) if set("XETU") & set(g)]
    last_change = max([last, *changes])
    return dict(
        row,
        edits_before_suite=sum(i < row["first_test_command"] for i in edits),
        first_native_write=first_write,
        last_change=last_change,
        through_changes=phases(len(turns), turns[first], turns[last_change]),
        **info,
        turns=len(turns),
        actions=actions,
        first_edit=turns[first],
        last_edit=turns[last],
        last_saved_edit=last,
        first_suite=suite_turn("first_test_command"),
        suite_last=suite_turn("last_test_command"),
        request_phases=phases(row["calls"], first, last),
        revised_after=sum(i > last for i in changes),
        passed=row["reward"],
    )


def snapshot(raw, rows):
    """Bind the two vetted grades only. Later verdicts do not extend this audit."""
    require(sha256(raw).hexdigest() == ACTIONS_PIN, "changed projections")
    flows = collect159.base.parse(raw)
    require(set(flows) == set(map(str, SLOTS)), "missing projection")
    selected = sorted((r for r in rows if r["slot"] in SLOTS), key=lambda r: r["slot"])
    require([r["slot"] for r in selected] == list(SLOTS), "missing or duplicate grade")
    manifest = collect159.base.parse(
        (HERE.parent / "random20/run159.json").read_bytes()
    )
    collect159.collect({}, selected, manifest)
    require(
        sha256(collect159.base.canonical(selected).encode()).hexdigest() == GRADES_PIN,
        "changed graded snapshot",
    )
    return {r["slot"]: bird(flows[str(r["slot"])], r) for r in selected}


def public(rows):
    """One exact key per public attempt. Join stricter output signals by digest."""
    keys = {(s, h, a) for s in SLOTS for h in LABEL for a in (1, 2, 3)}
    cohort = {}
    for r in rows:
        s, h, a = r["slot"], r["harness"], r["attempt"]
        if s not in SLOTS:
            continue
        key = s, h, a
        require(key in keys and key not in cohort, "unexpected public key")
        meter = paired88.PUBLIC_METERS[h][s + (a - 1) * 20][0]
        require(meter == r["calls"], "public calls mismatch")
        phases(r["turns"], r["first_edit"], r["last_edit"])
        cohort[key] = r
    require(cohort.keys() == keys, "missing public trial")
    all_rows = study121.load()
    study121.enrich(all_rows)
    signals = {r["sha256"]: r for r in all_rows}
    for key, row in cohort.items():
        require(row["sha256"] in signals, "unknown public digest")
        enriched = signals[row["sha256"]]
        require(all(enriched[k] == v for k, v in row.items()), "public digest mismatch")
        cohort[key] = enriched
    return cohort


def load():
    grades = collect159.base.parse((HERE / "receipts.json").read_bytes())
    return snapshot((HERE / "actions.json").read_bytes(), grades), public(
        public_replay.panel()
    )


def vector(r):
    calls, turns = r["calls"], r["turns"]
    return calls, calls - turns, *phases(turns, r["first_edit"], r["last_edit"])


def table(headers, rows):
    return "\n".join(
        "| " + " | ".join(map(str, line)) + " |"
        for line in (headers, ["---"] + ["---:"] * (len(headers) - 1), *rows)
    )


def tables(local, hub):
    def trials(s, h):
        return [hub[s, h, a] for a in (1, 2, 3)]

    gaps, detail, checks, clocks, feedback = [], [], [], [], []
    for s, r in local.items():
        c, t = r["counters"], r["tools"]
        clocks.append(
            [
                s,
                r["first_saved_edit"],
                r["first_write_request"],
                r["first_native_write"],
                r["last_saved_edit"],
                *r["request_phases"],
                r["rejected"],
                r["no_action"],
                r["tool_error"],
            ]
        )
        checks.append(
            [
                s,
                r["first_test_command"],
                r["last_test_command"],
                r["last_suite_nonzero"],
                t["test_with_pipe"],
                t["tail_zero"] + t["tail_nonzero"],
                t["new_test_scope_after_write"],
                t["zero_on_stable_files"],
                t["test_changed_revision"],
                c["open_checks"],
                c["stale_checks"],
            ]
        )
        entries = [("Bird H159", r)]
        for h, label in LABEL.items():
            peers = trials(s, h)
            entries.extend((f"{label} {x['attempt']}", x) for x in peers)
            gaps.append(
                [
                    f"{s} · {label}",
                    f"{sum(x['passed'] for x in peers)}/3",
                    median(x["calls"] for x in peers),
                    *(
                        f"{a - b:+d}" if a != b else "0"
                        for a, b in zip(vector(r), vector(peers[0]), strict=True)
                    ),
                ]
            )
            feedback.append(
                [
                    f"{s} · {label}",
                    *(
                        sum(x[k] for x in peers)
                        for k in (
                            "suites",
                            "filtered",
                            "suite_actions",
                            "with_result",
                            "failures",
                            "greens",
                            "ambiguous",
                        )
                    ),
                ]
            )
        for name, row in entries:
            detail.append(
                [
                    f"{s} · {name}",
                    "oui" if row["passed"] else "non",
                    row["calls"],
                    row["turns"],
                    row["actions"],
                    *vector(row)[2:],
                    row["first_suite"],
                    row["suite_last"],
                ]
            )
    yield table(
        [
            "Tâche · référence",
            "Succès Hub",
            "Médiane appels Hub",
            "Δ appels",
            "Δ hors tours",
            "Δ avant",
            "Δ pendant",
            "Δ après",
        ],
        gaps,
    )
    yield table(
        [
            "Tâche · essai",
            "Résolu",
            "Appels",
            "Tours",
            "Actions",
            "Avant",
            "Pendant",
            "Après",
            "1er test",
            "Dernier test",
        ],
        detail,
    )
    yield table(
        [
            "Tâche",
            "1re édition",
            "1er envoi en écriture",
            "1er W",
            "Dernière édition",
            "Avant",
            "Pendant",
            "Après",
            "Rejets",
            "Sans action",
            "Erreurs ou refus d’outil",
        ],
        clocks,
    )
    yield table(
        [
            "Tâche",
            "1er test",
            "Dernier test",
            "Dernier non-zéro",
            "Barre verticale",
            "Tail attesté",
            "Nouvelles commandes",
            "Zéro stable",
            "Révision modifiée",
            "Ouverts",
            "Périmés",
        ],
        checks,
    )
    yield table(
        [
            "Tâche · référence",
            "Tests",
            "Filtrés",
            "Sélection unique",
            "Texte associé",
            "Négatif",
            "Positif",
            "Ambigu",
        ],
        feedback,
    )


if __name__ == "__main__":
    print("\n\n".join(tables(*load())))

"""Offline-only validation of the four frozen DeepSWE H161 runs.

From bench/campaign, PYTHONPATH=. python -BP -m ovh159.ds161
reads only the filtered snapshot and prints the French report.
"""

import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from random20.collect139 import EMPTY, canonical, need, number, parse

SOURCE = Path(__file__).with_name("ds161.json")
REVISION = "a76a7bd071f6c48a937df62a80d4ce456d86dab2"
MODEL = "DeepSeek-V4.1-Flash-1017"
ARMS = {"bird": "Bird H161", "mini": "mini-swe-agent"}
BATCH = (14, 7, 9, 10, 17, 19, 12, 4, 18, 3)
SLOTS = (15, *BATCH)
# SHA-256 of each exact shell program (bash -ce), generated separately for
# each arm. The two FastAPI pilots and the two batches use different caps.
JOBS = {
    "6b2977a51ba84414f2894e61": (
        "bird",
        (15,),
        "33a9350d8e3e5d7ef710933776000af7ee2be1fb36f7b1e7122cfed86c63d3de",
    ),
    "6b2977c3b24e6835cb5e1207": (
        "mini",
        (15,),
        "368bead82b55abfec884d6408bbac9a11152851fb4b11e25bbda08535899959b",
    ),
    "6b29784a1ba84414f2894f90": (
        "bird",
        BATCH,
        "a867e4b86e3240858c6e8c62b2f89166f73c46695dfcb76214ed94cb2ece7e99",
    ),
    "6b29784cb24e6835cb5e12d9": (
        "mini",
        BATCH,
        "bbed5aa3e339cc467dad67af8a4566e37457bb3bccfd0a432a3c5ba7cd30373d",
    ),
}
# The frozen H119 suite sizes in random20/receipts89.json, also used by collect159.
TOTALS = {
    15: (137, 3134),
    14: (2, 214),
    7: (69, 282),
    9: (82, 643),
    10: (60, 1038),
    17: (72, 1286),
    19: (20, 17),
    12: (14, 168),
    4: (38, 172),
    18: (47, 13),
    3: (17, 7),
}
STAGES = {"RUNNING", "SCHEDULING", "COMPLETED", "ERROR", "CANCELED", "DELETED"}
KEYS = {
    "calls",
    "input",
    "output",
    "history",
    "reasoning_tokens",
    "with_usage",
    "groups",
    "proposed",
    "runs",
    "nonzero",
    "cuts",
    "nano_est",
}
GRADE = {"reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total"}
BINDING = {
    "window": 1048576,
    "output_cap": 32768,
    "effort": "default",
    "model": MODEL,
    "revision": REVISION,
}
STOP = {
    "bird": ("answer", "timeout", "budget", "stuck"),
    "mini": (
        "Submitted",
        "LimitsExceeded",
        "RepeatedFormatError",
        "TimeExceeded",
        "timeout",
        "other",
    ),
}
RESERVE = 420_000_000


@dataclass
class Trial:
    version = 161
    revision = REVISION
    stops = STOP

    slot: int
    arm: str
    stage: str
    state: str = "waiting"
    latest: dict | None = None
    finished: dict | None = None
    patch: dict | None = None
    grade: dict | None = None

    def consume_extra(self, kind, body):
        """Extensions may validate profile-specific host events."""
        return False

    def check_controls(self, row):
        """H161 does not emit a separate controller receipt."""

    @property
    def tag(self):
        return f"{self.slot} {self.arm}"

    def status(self):
        if self.grade:
            return "Réussite" if self.grade["reward"] else "Échec"
        if self.state in ("error", "blocked", "incident") or self.stage in (
            "ERROR",
            "CANCELED",
            "DELETED",
        ):
            return "Sans verdict"
        if self.state == "waiting":
            return "En attente"
        if self.finished:
            return "Vérification en attente"
        return "En cours"


def identity(slot, arm, protocol=Trial):
    return {
        "slot": slot,
        "v": protocol.version,
        "arm": arm,
        "revision": protocol.revision,
        "model": MODEL,
        "host": 126,
        "network": "loopback",
    }


def read_record(body):
    obj = parse(body)
    need(type(obj) is dict, "record shape")
    return obj


def check_meter(trial, row, finish):
    """The host meters before dispatch and finishes after the last action."""
    previous = trial.latest or {}
    last = previous.get("calls", 0)
    target = 1 if not previous else (last // 20 + 1) * 20
    fields = KEYS.copy()
    if finish:
        fields |= BINDING.keys() | {"stop", "seconds", "timeouts"}
        if trial.arm == "bird" and (row.get("stop") != "timeout" or "review" in row):
            fields.add("review")
    need(row.keys() == fields, "meter fields")
    total = {k: number(row[k]) for k in KEYS}
    d = {k: v - previous.get(k, 0) for k, v in total.items()}
    n, calls = d["calls"], total["calls"]
    need(min(d.values()) >= 0 and calls <= 500, "decreasing or excessive counts")
    need(
        n <= d["input"] <= n * BINDING["window"]
        and d["reasoning_tokens"] <= d["output"] <= n * BINDING["output_cap"]
        and d["reasoning_tokens"] <= d["with_usage"] * BINDING["output_cap"]
        and d["nano_est"] == 310 * d["input"] + 1250 * d["output"]
        and d["nano_est"] <= n * RESERVE,
        "meter amounts",
    )
    need(
        max(d[k] for k in ("cuts", "history", "groups", "with_usage")) <= n
        and total["history"] <= max(0, calls - 1)
        and d["proposed"] >= 2 * d["groups"]
        and (d["groups"] or d["proposed"] <= n)
        and (n or not d["proposed"])
        and d["nonzero"] <= d["runs"]
        and total["runs"] <= total["proposed"],
        "meter actions",
    )
    if finish:
        need(previous and 0 < calls < target, "missing checkpoint")
        need(
            canonical({k: row[k] for k in BINDING})
            == canonical(dict(BINDING, revision=trial.revision)),
            "model or revision",
        )
        need(
            row["stop"] in trial.stops[trial.arm]
            and type(row["seconds"]) in (int, float)
            and 0 < row["seconds"] < 100000
            and number(row.get("review", 0)) <= 1
            and number(row["timeouts"]) <= row["nonzero"],
            "invalid finish",
        )
        trial.check_controls(row)
        trial.finished = row
        trial.state = "finished"
    else:
        need(
            calls <= target and (calls != 1 or previous or not total["runs"]),
            "missing or early checkpoint",
        )
        # A final exception or budget stop may emit one more (possibly
        # identical) partial checkpoint. It can never become a graded trial.
        trial.state = "running" if calls == target else "partial"
    trial.latest = total


def verdict(trial, row):
    slot = trial.slot
    expected = dict(
        trial.finished,
        **trial.patch,
        slot=slot,
        v=trial.version,
        arm=trial.arm,
        host_pin_expanded=slot == 12,
        local_loopback=True,
    )
    need(
        row.keys() - {"tree_counts", "apply_failed"}
        == expected.keys() | GRADE | {"diff_files", "diff_testlike"},
        "verdict fields",
    )
    need(
        canonical({k: row[k] for k in expected}) == canonical(expected),
        "finish or patch mismatch",
    )
    if "tree_counts" in row:
        counts = row["tree_counts"]
        need(
            type(counts) is dict
            and counts.keys() == {"untracked", "staged", "unstaged"}
            and bool(sum(number(v) for v in counts.values())) == row["dirty"],
            "tree metadata",
        )
    need(
        number(row["diff_testlike"]) <= number(row["diff_files"]) <= row["patch"],
        "file counts",
    )
    need(
        number(row["reward"]) in (0, 1)
        and type(row.get("apply_failed", False)) is bool,
        "reward",
    )
    complete = True
    for key, count in zip(("f2p", "p2p"), TOTALS[slot], strict=True):
        passed = number(row[key + "_passed"])
        need(passed <= number(row[key + "_total"]) == count, "changed test suite")
        complete &= passed == count
    need(
        not row["reward"]
        or (complete and row["patch"] and not row.get("apply_failed")),
        "unsupported pass",
    )
    trial.grade = row
    trial.state = "graded"


def job_rows(job, entry, *, jobs=JOBS, protocol=Trial):
    arm, slots, digest = jobs[job]
    version = protocol.version
    meter, finished = f"meter{version}", f"finished{version}"
    need(
        type(entry) is dict
        and entry.keys() == {"arm", "slots", "stage", "command_sha256", "lines"}
        and entry["arm"] == arm
        and canonical(entry["slots"]) == canonical(list(slots))
        and entry["command_sha256"] == digest
        and type(entry["stage"]) is str
        and entry["stage"] in STAGES
        and type(entry["lines"]) is list,
        "job binding",
    )
    stage = entry["stage"]
    trials = [protocol(n, arm, stage) for n in slots]
    failures = []
    pos, trial, ended = 0, None, False
    for line in entry["lines"]:
        need(
            not ended
            and type(line) is str
            and 0 < len(line) < 4096
            and line.isprintable(),
            "invalid line",
        )
        kind, _, body = line.partition(" ")
        if kind == f"profile{version}":
            need(
                pos < len(trials) and (not trial or trial.state in ("graded", "error")),
                "profile order",
            )
            trial = trials[pos]
            pos += 1
            need(
                canonical(read_record(body))
                == canonical(identity(trial.slot, arm, protocol)),
                "profile mismatch",
            )
            trial.state = "profile"
            continue
        need(trial is not None, "missing profile")
        s, tag, state = trial.slot, trial.tag, trial.state
        if kind == "invalid_trials":
            need(
                failures
                and pos == len(slots)
                and state in ("graded", "error")
                and body == " ".join(map(str, failures)),
                "invalid failure summary",
            )
            ended = True
            continue
        need(state not in ("error", "graded"), "duplicate terminal event")
        if trial.consume_extra(kind, body):
            continue
        if kind == "pinned":
            need(state == "profile" and body in (f"{s} True", f"{s} False"), "pin")
            trial.state = "pinned" if body.endswith("True") else "bad_pin"
        elif kind == "activated":
            need(state == "pinned" and body == f"{tag} {trial.revision}", "activation")
            trial.state = "running"
        elif kind in (meter, finished):
            need(
                (state == "running" or (state == "worker" and kind == finished))
                and body.startswith(tag + " "),
                "checkpoint identity",
            )
            obj = read_record(body[len(tag) + 1 :])
            need(state != "worker" or obj.get("stop") == "timeout", "worker failure")
            check_meter(trial, obj, kind == finished)
        elif kind == "patch":
            m = re.fullmatch(
                rf"{s} {version} ([0-9]+) (True|False) ([a-f0-9]{{64}})", body
            )
            need(
                state == "finished"
                and m
                and int(m[1]) < 20_000_000
                and (int(m[1]) == 0) == (m[3] == EMPTY),
                "patch receipt",
            )
            trial.patch = {"patch": int(m[1]), "dirty": m[2] == "True", "digest": m[3]}
            trial.state = "collected"
        elif kind == "verdict":
            need(state == "collected", "grade without patch")
            verdict(trial, read_record(body))
        elif kind == "error":
            need(
                state not in ("partial", "incident")
                and re.fullmatch(rf"{s} [A-Za-z][A-Za-z0-9_]{{0,79}}", body),
                "error shape",
            )
            failures.append(s)
            trial.state = "error"
        elif kind == "ungraded-worker":
            need(
                state == "running"
                and re.fullmatch(
                    rf"{s} {version} (?:git_receipt|project_run|other) [A-Za-z][A-Za-z0-9_]{{0,79}} [0-9]+(?:[.][0-9]+)?",
                    body,
                ),
                "worker fault",
            )
            trial.state = "worker"
        elif kind in ("provider_stop", "provider_unavailable"):
            stop = kind == "provider_stop"
            prefix = tag + " " if stop else ""
            need(
                state == ("running" if stop else "pinned")
                and re.fullmatch(prefix + r"[1-5][0-9]{2}", body)
                and body != prefix + "200",
                "provider fault",
            )
            trial.state = "incident"
        elif kind == "cost_or_provider_stop":
            need(
                state in ("incident", "partial", "running", "pinned")
                and body == str(s),
                "stop identity",
            )
            trial.state = "blocked"
            ended = True
        else:
            raise ValueError("unexpected record")
    if stage == "COMPLETED":
        need(all(t.grade for t in trials), "completed job lacks valid receipts")
    if stage == "SCHEDULING":
        need(not pos, "unexpected scheduling data")
    cap = 6_000_000_000 if slots == (15,) else 20_000_000_000
    need(
        sum(t.latest["nano_est"] for t in trials if t.latest) <= cap,
        "job cost exceeds cap",
    )
    return trials


def collect(data):
    need(
        type(data) is dict and data.keys() == JOBS.keys(), "missing or unregistered job"
    )
    return {(r.slot, r.arm): r for job in JOBS for r in job_rows(job, data[job])}


def fmt(n):
    return format(n, ",").replace(",", " ")


def usd(n):
    return f"{Decimal(n) / 10**9:.9f}".replace(".", ",")


def report(data):
    rows = collect(data)
    pairs = [s for s in SLOTS if all(rows[s, a].grade for a in ARMS)]
    graded = sum(t.grade is not None for t in rows.values())
    observed = [t.latest for t in rows.values() if t.latest]
    lines = [
        "# DeepSWE 1.1 · Bird H161 et mini-swe-agent sur OVHcloud",
        "",
        f"**Verdicts disponibles {graded}/22 · Paires complètes {len(pairs)}/11**",
        (
            "La comparaison retient le premier essai de chaque harnais sur les tâches où le correcteur indépendant a rendu les deux verdicts. "
            "Un essai sans verdict reste hors score, même si le harnais a livré un diff."
        ),
        "",
    ]

    def table(headers, values):
        lines.extend(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)])
        lines.extend("| " + " | ".join(map(str, r)) + " |" for r in values)
        lines.append("")

    def usage(keys):
        return [fmt(sum(t[k] for t in keys)) for k in ("calls", "input", "output")] + [
            usd(sum(t["nano_est"] for t in keys))
        ]

    if pairs:
        lines += [
            "## Essais appariés",
            "",
            "La comparaison porte sur les créneaux suivants ("
            + ", ".join(map(str, pairs))
            + ").",
            "",
        ]
        comparison = []
        for arm, name in ARMS.items():
            items = [rows[s, arm].grade for s in pairs]
            comparison.append(
                [name, f"{sum(x['reward'] for x in items)}/{len(pairs)}", *usage(items)]
            )
        table(
            ["Harnais", "Réussites", "Appels", "Entrée", "Sortie", "Estimation USD"],
            comparison,
        )
    else:
        lines += [
            "Aucune paire évaluée pour le moment. La comparaison attend les deux verdicts d’une même tâche.",
            "",
        ]

    if observed:
        total = sum(r["nano_est"] for r in observed)
        lines += [
            "## Consommation observée",
            "",
            (
                f"Les compteurs disponibles couvrent **{len(observed)}/22 essais** et représentent "
                f"**{fmt(sum(r['calls'] for r in observed))} appels et {usd(total)} USD** d’inférence estimée. "
                "Le calcul retient le dernier relevé de chaque essai, y compris les essais incomplets. "
                "Les appels postérieurs au dernier relevé restent inconnus."
            ),
            "",
        ]
        totals, activity = [], []
        for arm, name in ARMS.items():
            items = [rows[s, arm].latest for s in SLOTS if rows[s, arm].latest]
            if items:
                totals.append(
                    [
                        name,
                        len(items),
                        *usage(items),
                    ]
                )
                known = sum(x["with_usage"] for x in items)
                activity.append(
                    [
                        name,
                        fmt(sum(x["reasoning_tokens"] for x in items))
                        if known
                        else "—",
                        f"{fmt(known)}/{fmt(sum(x['calls'] for x in items))}",
                        fmt(sum(x["history"] for x in items)),
                        fmt(sum(x["proposed"] for x in items)),
                        fmt(sum(x["groups"] for x in items)),
                        fmt(sum(x["runs"] for x in items)),
                    ]
                )
        table(
            [
                "Harnais",
                "Relevés",
                "Appels",
                "Entrée",
                "Sortie",
                "Estimation USD",
            ],
            totals,
        )
        table(
            [
                "Harnais",
                "Jetons de raisonnement",
                "Appels renseignés",
                "Avec raisonnement antérieur",
                "Outils proposés",
                "Groupes proposés",
                "Commandes exécutées",
            ],
            activity,
        )
        lines += [
            (
                "Les jetons de raisonnement figurent déjà dans les jetons de sortie. Leur total couvre uniquement les appels renseignés. Un groupe réunit plusieurs outils proposés dans une réponse. "
                "La colonne « Avec raisonnement antérieur » compte les requêtes qui retransmettent un champ de raisonnement non vide. "
                "Le relevé initial et ceux effectués tous les vingt appels précèdent l’exécution des outils proposés."
            ),
            "",
        ]
    lines += [
        "## Détail par créneau",
        "",
        (
            "Les fractions indiquent les tests réussis parmi ceux à corriger et ceux à préserver. "
            "Un tiret indique une mesure absente."
        ),
        "",
    ]
    detail = []
    for (s, arm), t in sorted(
        rows.items(), key=lambda p: (SLOTS.index(p[0][0]), p[0][1])
    ):
        g = t.grade
        suites = [
            f"{g[k + '_passed']}/{g[k + '_total']}" if g else "—"
            for k in ("f2p", "p2p")
        ]
        detail.append(
            [
                s,
                ARMS[arm],
                t.status(),
                *suites,
                *(usage([t.latest]) if t.latest else ["—"] * 4),
            ]
        )
    table(
        [
            "Créneau",
            "Harnais",
            "État",
            "À corriger",
            "À préserver",
            "Appels",
            "Entrée",
            "Sortie",
            "Estimation USD",
        ],
        detail,
    )

    lines += [
        "## Conditions et vérification",
        "",
        (
            f"Les deux harnais utilisent `{MODEL}` à température zéro, avec l’effort par défaut du fournisseur. "
            "Chaque réponse peut produire jusqu’à 32 768 jetons. Les deux agents ont une limite de 500 appels et le délai propre à la tâche. "
            "Chaque commande passe par Bash dans un environnement isolé limité à la boucle locale. Le correcteur applique le diff dans un autre environnement."
        ),
        "",
        (
            f"[Bird H161](https://github.com/dubrouarthur/Bird-Harness/tree/{REVISION}) et "
            "[mini-swe-agent 2.4.6](https://github.com/SWE-agent/mini-swe-agent/tree/a83fcae82d2a08f0ee0c688f9d137b3566c097f8) "
            "interrogent le même service OVHcloud. Le témoin utilise `DefaultAgent` et un adaptateur local. "
            "Les onze créneaux proviennent du [calendrier figé](../random20/schedule.csv). "
            "Ce sous-ensemble ne permet pas de classer les harnais sur les 108 tâches du Hub."
        ),
        "",
        (
            "L’estimation utilise 0,31 USD par million de jetons d’entrée et 1,25 USD par million de jetons de sortie. "
            "Elle exclut les coûts des machines. Les plafonds par harnais sont de 6 USD pour le créneau 15 et de 20 USD pour les dix autres ensemble."
        ),
        "",
    ]
    table(
        ["Exécution HF", "Harnais", "Créneaux", "État HF"],
        [
            [
                f"[{job}](https://huggingface.co/jobs/adubrou/{job})",
                ARMS[a],
                ", ".join(map(str, slots)),
                data[job]["stage"],
            ]
            for job, (a, slots, _) in JOBS.items()
        ],
    )
    lines += [
        (
            "Le [collecteur hors ligne](ds161.py) vérifie les empreintes des commandes, l’ordre des relevés, les montants, "
            "la concordance des empreintes des diffs et les effectifs du correcteur dans le [relevé filtré](ds161.json)."
        ),
        "",
        "```sh",
        "cd bench/campaign",
        "PYTHONPATH=. python -BP -m ovh159.ds161",
        "PYTHONPATH=. python -BP -m unittest ovh159.test_ds161",
        "```",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(parse(SOURCE.read_bytes())))

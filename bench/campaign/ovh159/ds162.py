"""Verify the frozen H162 experiment and join only independently graded trials.

Run PYTHONPATH=. python -BP -m ovh159.ds162 from bench/campaign.
The only inputs are two filtered local snapshots. No external calls.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from ovh159 import ds161
from random20.collect139 import need, number, parse

SOURCE = Path(__file__).with_name("ds162.json")
REVISION = "e4f93d6e048391adc6149f0927c5285f693bcf51"
MINI = "a83fcae82d2a08f0ee0c688f9d137b3566c097f8"
SLOTS = ds161.SLOTS
JOBS = {
    "6b297d25b24e6835cb5e1995": (
        "bird",
        (15,),
        "561398f9e4e62c8a17b8d3436c5c5b19ebd42fecae06747933101b3eba43d70c",
    ),
    "6b297d561ba84414f2895648": (
        "bird",
        ds161.BATCH,
        "6842eaded2345315d011d1ea84aad156d04d81f4602530e28f8f67535d53978c",
    ),
}
CONTROLS = {
    "oversized": "Trop volumineux",
    "removed_extensions": "Champs retirés",
    "dropped_groups": "Tours retirés",
    "reduced_groups": "Tours réduits",
    "repeated": "Rappels de répétition",
    "cuts": "Sorties tronquées",
    "rejected": "Rejets",
    "review": "Rappel de livraison",
}


@dataclass
class Trial(ds161.Trial):
    version = 162
    revision = REVISION
    stops: ClassVar = {"bird": (*ds161.STOP["bird"], "unverified")}
    port: bool = False
    controls: dict | None = None

    def consume_extra(self, kind, body):
        if kind == "port162":
            need(
                self.state == "running"
                and not self.port
                and self.latest is None
                and body == f"{self.slot} {REVISION} single-bash fixture-only",
                "port identity",
            )
            self.port = True
            return True
        if self.state == "running" and not self.port:
            need(kind == "error", "missing port")
        if self.controls is not None and not self.finished:
            need(kind in ("finished162", "error"), "unexpected event after controls")
        if kind != "controls162":
            return False
        prefix = f"{self.slot} "
        need(
            self.state == "running"
            and self.port
            and self.latest
            and self.controls is None
            and body.startswith(prefix),
            "controller order",
        )
        values = ds161.read_record(body[len(prefix) :])
        need(
            values.keys() == CONTROLS.keys()
            and all(number(v) <= 500 for v in values.values()),
            "controller fields",
        )
        need(
            values["review"] <= 1
            and values["oversized"] <= values["rejected"]
            and values["cuts"] + 1 >= self.latest["cuts"],
            "controller bounds",
        )
        self.controls = values
        return True

    def check_controls(self, row):
        need(self.port, "missing port")
        c = self.controls
        if c is None:
            # SIGALRM can interrupt run() before it returns any of its counters.
            need(row["stop"] == "timeout" and "review" not in row, "missing controls")
            return
        n = row["calls"]
        # The provider records a length finish before the loop's deadline check.
        pending_cut = row["cuts"] - c["cuts"]
        need(
            (pending_cut == 0 or (row["stop"] == "timeout" and pending_cut == 1))
            and c["review"] == row.get("review")
            and c["rejected"] + c["cuts"] <= n
            and c["removed_extensions"] <= n
            and c["dropped_groups"] < n
            and c["reduced_groups"] <= n
            and 6 * c["repeated"] <= row["runs"]
            and c["review"] <= row["runs"]
            and (row["stop"] != "unverified" or (c["review"] and row["runs"] >= 2)),
            "controller totals",
        )


def collect(data):
    need(
        type(data) is dict and data.keys() == JOBS.keys(),
        "missing or unregistered H162 job",
    )
    return {
        (r.slot, r.arm): r
        for job in JOBS
        for r in ds161.job_rows(job, data[job], jobs=JOBS, protocol=Trial)
    }


def crossover(rows, prior):
    """Match three separately validated receipts on the same first-attempt slot."""
    shared = {}
    for slot in SLOTS:
        grades = (
            rows[slot, "bird"].grade,
            prior[slot, "bird"].grade,
            prior[slot, "mini"].grade,
        )
        if all(g is not None for g in grades):
            shared[slot] = grades
    return shared


def usage(items):
    return [
        ds161.fmt(sum(t[k] for t in items)) for k in ("calls", "input", "output")
    ] + [ds161.usd(sum(t["nano_est"] for t in items))]


def report(data, *, baseline=None):
    rows = collect(data)
    if baseline is None:
        baseline = parse(ds161.SOURCE.read_bytes())
    common = crossover(rows, ds161.collect(baseline))
    trials = [rows[s, "bird"] for s in SLOTS]
    graded = [t.grade for t in trials if t.grade]
    observed = [t.latest for t in trials if t.latest]
    confirmed = [t for t in trials if t.controls and t.finished]
    labels = ("Bird H162", "Bird H161", "mini-swe-agent")
    lines = [
        "# DeepSWE 1.1 · Bird H162 avec un seul outil Bash",
        "",
        f"**Verdicts H162 disponibles {len(graded)}/11 · Tâches évaluées pour les trois harnais {len(common)}/11**",
        "",
        (
            "Le test porte sur onze tâches du [calendrier figé](../random20/schedule.csv). "
            "H162 utilise les consignes et le schéma Bash de mini-swe-agent 2.4.6. Bird conserve sa boucle de décision, "
            "sa gestion de l’historique, ses contrôles et son mécanisme de fin de tâche."
        ),
        "",
    ]

    def table(headers, values):
        lines.extend(["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)])
        lines.extend("| " + " | ".join(map(str, r)) + " |" for r in values)
        lines.append("")

    if graded:
        lines += [
            f"Sur les seuls essais H162 évalués, le correcteur a accepté **{sum(g['reward'] for g in graded)}/{len(graded)}** correctifs.",
            "",
        ]
    lines += ["## Comparaison sur les mêmes tâches", ""]
    if common:
        lines += [
            (
                "Les trois colonnes de verdicts proviennent d’essais distincts sur les mêmes créneaux. "
                "Les essais absents ou sans verdict restent hors comparaison. Les compteurs de cette section couvrent uniquement ces tâches."
            ),
            "",
        ]
        comparison = []
        for i, name in enumerate(labels):
            items = [g[i] for g in common.values()]
            comparison.append(
                [name, f"{sum(x['reward'] for x in items)}/{len(items)}", *usage(items)]
            )
        table(
            ["Harnais", "Réussites", "Appels", "Entrée", "Sortie", "Estimation USD"],
            comparison,
        )
        table(
            ["Créneau", *labels],
            [
                [
                    slot,
                    *[
                        ("Réussite" if g["reward"] else "Échec")
                        + f" · {g['calls']} appels"
                        for g in grades
                    ],
                ]
                for slot, grades in common.items()
            ],
        )
    else:
        lines += [
            "Aucune tâche ne réunit encore les trois verdicts indépendants. Les essais incomplets restent hors score.",
            "",
        ]
    lines += ["## État des essais H162", ""]
    if observed:
        calls, inp, out, cost = usage(observed)
        lines += [
            (
                f"Les derniers compteurs disponibles couvrent **{len(observed)}/11 essais H162** et représentent "
                f"**{calls} appels et {cost} USD** d’inférence estimée, pour {inp} jetons d’entrée et {out} de sortie. "
                "Ce cumul retient une seule mesure par essai, y compris les essais incomplets. Les appels postérieurs au dernier relevé restent inconnus."
            ),
            "",
        ]
    lines += [
        "Les fractions indiquent les tests réussis parmi ceux à corriger et ceux à préserver. Un tiret indique une mesure absente.",
        "",
    ]
    table(
        [
            "Créneau",
            "État H162",
            "À corriger",
            "À préserver",
            "Appels",
            "Entrée",
            "Sortie",
            "Estimation USD",
        ],
        [
            [
                t.slot,
                t.status(),
                *[
                    f"{t.grade[k + '_passed']}/{t.grade[k + '_total']}"
                    if t.grade
                    else "—"
                    for k in ("f2p", "p2p")
                ],
                *(usage([t.latest]) if t.latest else ["—"] * 4),
            ]
            for t in trials
        ],
    )
    lines += [
        "## Contrôles de la boucle H162",
        "",
        (
            f"Le journal confirme l’activation du profil Bash pour **{sum(t.port for t in trials)}/11 essais**. "
            f"Les compteurs de contrôle concordent avec la fin de session pour **{len(confirmed)}/11 essais**. "
            "Une expiration du délai peut interrompre la boucle avant l’émission de ces compteurs. Seul le correcteur indépendant attribue un verdict."
        ),
        "",
    ]
    if confirmed:
        table(
            ["Créneau", *CONTROLS.values()],
            [[t.slot, *[t.controls[k] for k in CONTROLS]] for t in confirmed],
        )
        lines += [
            (
                "Les groupes trop volumineux figurent déjà dans les rejets. Les champs retirés correspondent au raisonnement antérieur "
                "supprimé de l’historique pour limiter sa taille. Un rappel de livraison indique que HEAD correspondait encore au point de départ."
            ),
            "",
        ]
    lines += [
        "## Protocole et sources",
        "",
        (
            f"Les trois harnais interrogent `{ds161.MODEL}` sur OVHcloud à température zéro, avec l’effort par défaut, "
            "une limite de 32 768 jetons par réponse et de 500 appels par essai. Les commandes Bash s’exécutent dans un environnement isolé. "
            "Le correcteur applique le diff dans un autre environnement. Le coût estimé utilise 0,31 USD par million de jetons d’entrée "
            "et 1,25 USD par million de jetons de sortie, hors machines."
        ),
        "",
        (
            f"Le lanceur vérifie les empreintes des [gabarits](https://github.com/SWE-agent/mini-swe-agent/blob/{MINI}/src/minisweagent/config/mini.yaml) "
            f"et du [schéma Bash](https://github.com/SWE-agent/mini-swe-agent/blob/{MINI}/src/minisweagent/models/utils/actions_toolcall.py). "
            f"[Bird H162](https://github.com/dubrouarthur/Bird-Harness/tree/{REVISION}) lit ces données sans importer mini-swe-agent. "
            "Les résultats [H161 et mini](ds161.md) proviennent de leurs propres exécutions. "
            "Cette comparaison ne permet pas d’isoler l’effet du seul gabarit ni de classer les harnais sur les 108 tâches du Hub."
        ),
        "",
    ]
    table(
        ["Exécution HF", "Créneaux", "État HF"],
        [
            [
                f"[{job}](https://huggingface.co/jobs/adubrou/{job})",
                ", ".join(map(str, slots)),
                data[job]["stage"],
            ]
            for job, (_, slots, _) in JOBS.items()
        ],
    )
    lines += [
        (
            "Le [collecteur hors ligne](ds162.py) vérifie séparément les [relevés H162](ds162.json) "
            "et les [relevés H161 et mini](ds161.json) avant de réunir les verdicts."
        ),
        "",
        "```sh",
        "cd bench/campaign",
        "PYTHONPATH=. python -BP -m ovh159.ds162",
        "PYTHONPATH=. python -BP -m unittest ovh159.test_ds161 ovh159.test_ds162",
        "```",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(parse(SOURCE.read_bytes())))

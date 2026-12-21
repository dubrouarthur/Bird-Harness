"""Offline checks for two native Pearl reruns. No agent, provider or trace access.

From bench/campaign, run PYTHONPATH=..:. python -BP -m ovh159.provider_check
to render the French report. Only sanitized cumulative counters are accepted.
"""

import ast
import math
import re
from decimal import Decimal
from hashlib import sha256

from ovh159 import audit_calls
from random20.collect139 import CLASS, EMPTY, MODEL, canonical, need, number, parse

HERE = audit_calls.HERE
SOURCE = HERE / "provider.json"
SLOTS = (15, 14)
LABELS = {"bird": "Bird H159", "mini": "mini-swe-agent", "oh": "OpenHands SDK"}
JOBS = {
    "mini": (
        "6b29686a1934d40f2283c5bd",
        "ab18c11ddad14b1fff41c05fe56c9997df90fc0597c50922ada7b13a0cd362c0",
        209083251,
    ),
    "oh": (
        "6b29688b1934d40f2283c5cd",
        "8ae3e882db202a30562b569b7850bd41ccb24991238e12beb8733b7d7446c052",
        189322099,
    ),
}
BIRD_PIN = "934014c7b3dd5c04c84da0c60e1bb8433c4f5beb8bf8371e66232896c55d7acf"
FIRST20 = {
    "mini": "c42144af2b33b80293f6a96863a0e03881314bb6e6cea84ed810e83161950378",
    "oh": "89fdb3f4f0d502b15643748ca718485dd95ceb257789c12ff8a85397a6589b01",
}
CAP = 800_000_000
COUNTERS = {
    "calls",
    "input",
    "output",
    "nano",
    "maxctx",
    "actions",
    "groups",
    "tool_turns",
    "cut",
}
TOOLS = {
    "bash",
    "terminal",
    "execute_bash",
    "file_editor",
    "finish",
    "think",
    "task_tracker",
    "read_file",
    "search_file",
    "apply_patch",
    "other",
}
GRADE = {"reward", "f2p_passed", "f2p_total", "p2p_passed", "p2p_total"}
HUB = "https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data"


def bird20(rows, local):
    """The two phase records use the host's Python-literal log format."""
    need(
        sha256(canonical(rows).encode()).hexdigest() == BIRD_PIN,
        "changed Bird checkpoints",
    )
    flow = parse((HERE / "actions.json").read_bytes())
    totals = {}
    for entry in rows:
        slot = entry["slot"]
        receipt = local[slot]
        need(entry["job"] == receipt["profile_job"], "Bird job")
        meter = re.fullmatch(rf"meter {slot} 159 20 (\d+) None (\d+)", entry["meter"])
        phases = entry["phases"].removeprefix(f"phases {slot} 159 ")
        need(meter and phases != entry["phases"], "Bird checkpoint")
        counts = ast.literal_eval(phases)
        data = {
            "input": counts["input"],
            "output": counts["output"],
            "nano": int(meter[1]),
            "maxctx": int(meter[2]),
        }
        need(all(0 < number(v) <= receipt[k] for k, v in data.items()), "Bird usage")
        need(
            receipt["first_saved_edit"] > 20 and receipt["first_test_command"] > 20,
            "Bird phases",
        )
        groups = flow[str(slot)].split()[2].split(".")[:20]
        # Rejections and no-action turns never count as dispatched actions.
        sizes = [len(g.translate(str.maketrans("", "", "bd-"))) for g in groups]
        totals[slot] = dict(
            data,
            calls=20,
            actions=sum(sizes),
            tool_turns=sum(map(bool, sizes)),
            groups=sum(n > 1 for n in sizes),
        )
    need(totals.keys() == set(SLOTS), "Bird slots")
    return totals


def meter(row, kind, slot, previous, *, finish=False):
    """Check totals and each increment between two cumulative checkpoints."""
    identity = {
        "harness": kind,
        "slot": slot,
        "attempt": 1,
        "network": "loopback",
        "effort": "high",
        "model": MODEL,
    }
    fields = COUNTERS | identity.keys() | {"tools"}
    if finish:
        fields |= {"stop", "elapsed"}
    need(type(row) is dict and row.keys() == fields, "meter fields")
    need(
        canonical({k: row[k] for k in identity}) == canonical(identity), "peer profile"
    )
    if finish:
        elapsed = row["elapsed"]
        need(
            row["stop"] in ("time", "limit", "answer")
            and type(elapsed) in (float, int)
            and 0 < elapsed < 1e7
            and math.isfinite(elapsed),
            "invalid finish",
        )
    tools = row["tools"]
    need(
        type(tools) is dict
        and tools.keys() <= TOOLS
        and all(number(n) > 0 for n in tools.values()),
        "tool counts",
    )
    delta = {k: number(row[k]) - previous.get(k, 0) for k in COUNTERS}
    n = delta["calls"]
    need(
        0 < row["maxctx"] <= 1_048_576
        and row["input"] >= row["maxctx"]
        and row["nano"] <= CAP
        and min(delta.values()) >= 0,
        "usage bounds",
    )
    need(
        n <= delta["input"] <= n * row["maxctx"]
        and delta["output"] <= n * 393_216
        and delta["input"] + delta["output"] <= n * 1_048_576
        and (not delta["maxctx"] or delta["input"] >= row["maxctx"])
        and delta["nano"] <= n * 170_000_000,
        "usage increment",
    )
    need(
        sum(tools.values()) == row["actions"]
        and all(tools.get(k, 0) >= v for k, v in previous.get("tools", {}).items()),
        "tool sum or decrease",
    )
    turns, groups, actions = (delta[k] for k in ("tool_turns", "groups", "actions"))
    need(
        groups <= turns <= n
        and actions >= turns + groups
        and (groups or actions == turns)
        and delta["cut"] <= n,
        "action counts",
    )
    last = previous.get("calls", 0)
    next_mark = 1 if not last else (last // 20 + 1) * 20
    if finish:
        need(last and row["calls"] < next_mark, "missing checkpoint")
    else:
        need(row["calls"] == next_mark, "checkpoint order")


def verdict(row, finished, patch, ref):
    """Require the independent test report for the exact metered, collected patch."""
    expected = {**finished, **patch}
    need(
        type(row) is dict and row.keys() - {"apply_failed"} == expected.keys() | GRADE,
        "verdict fields",
    )
    need(
        canonical({k: row[k] for k in expected}) == canonical(expected),
        "verdict conflict",
    )
    failed = row.get("apply_failed", False)
    need(type(failed) is bool and number(row["reward"]) in (0, 1), "reward")
    complete = True
    for suite in ("f2p", "p2p"):
        passed = number(row[f"{suite}_passed"])
        total = number(row[f"{suite}_total"])
        need(passed <= total == ref[f"{suite}_total"], "verifier counts")
        complete &= passed == total
    need(
        not row["reward"] or (complete and row["patch"] and not failed),
        "unsupported success",
    )


def postgrade(data, reference):
    """Optional independent breakdown. Never publish or reuse the test digests."""
    need(
        type(data) is dict
        and data.keys() - {"ids"} == {"total", "nonpassing", "classes"},
        "postgrade fields",
    )
    total = number(data["total"])
    missing = number(data["nonpassing"])
    classes = data["classes"]
    need(
        total == reference["f2p_total"] + reference["p2p_total"]
        and missing <= total
        and type(classes) is dict
        and classes.keys() <= CLASS
        and sum(number(n) for n in classes.values()) == missing,
        "postgrade counts",
    )
    if "ids" in data:
        ids = data["ids"]
        need(
            type(ids) is list
            and len(ids) == min(missing, 90)
            and all(type(v) is str and re.fullmatch("[a-f0-9]{14}", v) for v in ids)
            and ids == sorted(ids),
            "postgrade IDs",
        )
    return total - missing


def peer(kind, job, local):
    """Read an ordered prefix of one job. A prefix never earns a reward."""
    jid, digest, size = JOBS[kind]
    need(
        type(job) is dict
        and job.keys() == {"job", "command_sha256", "events"}
        and job["job"] == jid
        and job["command_sha256"] == digest,
        "job binding",
    )
    lines = job["events"]
    need(
        type(lines) is list
        and all(
            type(s) is str and 0 < len(s) <= 8192 and "\n" not in s and "\r" not in s
            for s in lines
        ),
        "event lines",
    )
    if lines and lines[-1].startswith("peer_incomplete "):
        # A terminal error can only truncate the observed prefix, never grade it.
        need(
            re.fullmatch(
                r"peer_incomplete [a-zA-Z0-9_]{1,64}(?: \[[a-zA-Z0-9_<>()', .]*\])?",
                lines[-1],
            ),
            "incident category",
        )
        lines = lines[:-1]
        need(not lines or not lines[-1].startswith("peer_done "), "conflicting end")
    events = iter(lines)
    results = {i: {} for i in SLOTS}
    budget = 0

    def take():
        return next(events, None)

    def match(expected):
        value = take()
        need(value is None or value == expected, "missing or out-of-order host event")
        return value is not None

    if not match(f"native_setup {kind} 15,14 {MODEL} high cap {CAP}"):
        return results
    if not match(f"package_ready {kind} {size}"):
        return results
    for slot, sample in results.items():
        key = f"{kind} {slot}"
        if not (match("workspace " + key) and match(f"pinned_peer {key} True")):
            return results
        line = take()
        if line is None:
            return results
        exit_code = r"(-?[1-9]\d*) [A-Za-z]+ (True|False)"
        if re.fullmatch(rf"peer_exit {key} dry {exit_code}", line):
            need(take() is None, "events after unsuccessful preflight")
            return results
        need(line == f"verified_native {key} mock_turn_complete", "missing preflight")
        sample["verified"] = True
        previous = {}
        line = take()
        prefix = f"peer_meter {key} "
        while line and line.startswith(prefix):
            row = parse(line[len(prefix) :])
            meter(row, kind, slot, previous)
            need(budget + row["nano"] <= CAP, "job cap")
            if row["calls"] == 20:
                if slot == 15:
                    need(
                        sha256(canonical(row).encode()).hexdigest() == FIRST20[kind],
                        "changed FastAPI checkpoint",
                    )
                sample["first20"] = row
            previous = sample["latest"] = row
            line = take()
        if line is None:
            return results
        stop = "answer"
        if line.startswith("peer_exit "):
            exit_match = re.fullmatch(rf"peer_exit {key} real {exit_code}", line)
            need(exit_match, "exit identity")
            line = take()
            if line is None:
                return results
            stop = "time" if exit_match[2] == "True" else "limit"
            need(stop == "time" or exit_match[1] == "3", "events after error")
        need(line.startswith("peer_finished "), "missing finish")
        finished = parse(line.removeprefix("peer_finished "))
        meter(finished, kind, slot, previous, finish=True)
        need(finished["stop"] == stop, "inconsistent exit")
        budget += finished["nano"]
        need(budget <= CAP, "job cap")
        sample.update(finished=True, latest=finished)
        line = take()
        if line is None:
            return results
        m = re.fullmatch(
            rf"peer_patch {key} (0|[1-9]\d{{0,7}}) (True|False) ([a-f0-9]{{64}})", line
        )
        need(
            m and int(m[1]) < 20_000_000 and (int(m[1]) == 0) == (m[3] == EMPTY),
            "invalid patch",
        )
        patch = {"patch": int(m[1]), "dirty": m[2] == "True", "digest": m[3]}
        line = take()
        passed = None
        prefix = f"postgrade {slot} "
        if line and line.startswith(prefix):
            passed = postgrade(parse(line[len(prefix) :]), local[slot])
            line = take()
        elif line and re.fullmatch(rf"no-postgrade {slot} [A-Za-z0-9_]+", line):
            line = take()
        if line is None:
            return results
        need(line.startswith("peer_verdict "), "missing independent verdict")
        row = parse(line.removeprefix("peer_verdict "))
        verdict(row, finished, patch, local[slot])
        need(
            passed is None or passed == row["f2p_passed"] + row["p2p_passed"],
            "postgrade disagrees with verdict",
        )
        sample["grade"] = row
    match(f"peer_done {kind}")
    need(take() is None, "events after final slot")
    return results


def validate(data):
    need(type(data) is dict and data.keys() == LABELS.keys(), "unexpected harness")
    local, hub = audit_calls.load()
    early = bird20(data["bird"], local)
    peers = {kind: peer(kind, data[kind], local) for kind in JOBS}
    return local, early, peers, hub


def fmt(value):
    return f"{value:,}".replace(",", " ")


def usd(row):
    return f"{Decimal(row['nano']) / 10**9:.9f}".replace(".", ",")


def label(slot, kind):
    return f"{slot} · {LABELS[kind]}"


def grade_line(slot, kind, row):
    ratios = [
        f"{fmt(row[k + '_passed'])}/{fmt(row[k + '_total'])}" for k in ("f2p", "p2p")
    ]
    return [
        label(slot, kind),
        "Réussite" if row["reward"] else "Échec",
        row["calls"],
        *ratios,
        fmt(row["patch"]),
        fmt(row["input"]),
        fmt(row["output"]),
        usd(row),
    ]


def report(data):
    local, early, peers, hub = validate(data)
    marks, grades, usage, paired, public = [], [], [], [], []
    for slot in SLOTS:
        for kind in LABELS:
            sample = (
                peers[kind][slot]
                if kind in peers
                else {
                    "first20": early[slot],
                    "grade": local[slot],
                    "latest": local[slot],
                }
            )
            name = label(slot, kind)
            if row := sample.get("first20"):
                marks.append(
                    [
                        name,
                        fmt(row["input"]),
                        fmt(row["output"]),
                        fmt(row["maxctx"]),
                        row["tool_turns"],
                        row["groups"],
                        row["actions"],
                        usd(row),
                    ]
                )
            else:
                marks.append([name, *(["—"] * 7)])
            if row := sample.get("grade"):
                grades.append(grade_line(slot, kind, row))
            else:
                grades.append([name, "Sans verdict", *(["—"] * 7)])
                if r := sample.get("latest"):
                    usage.append(
                        [
                            name,
                            "Terminé" if sample.get("finished") else "Partiel",
                            r["calls"],
                            fmt(r["input"]),
                            fmt(r["output"]),
                            usd(r),
                        ]
                    )
            if kind in peers:
                ref = "mini-swe-agent" if kind == "mini" else "openhands-sdk"
                trials = [hub[slot, ref, a] for a in range(1, 4)]
                public.append(
                    [
                        name,
                        "Réussite" if trials[0]["passed"] else "Échec",
                        trials[0]["calls"],
                        sum(t["passed"] for t in trials),
                    ]
                )
    for kind, samples in peers.items():
        ids = [s for s in SLOTS if "grade" in samples[s]]
        if not ids:
            continue
        bird = [local[s] for s in ids]
        other = [samples[s]["grade"] for s in ids]
        a, b = [sum(r["calls"] for r in rows) for rows in (bird, other)]
        paired.append(
            [
                LABELS[kind],
                ", ".join(map(str, ids)),
                *(
                    f"{sum(r['reward'] for r in rows)}/{len(ids)}"
                    for rows in (bird, other)
                ),
                a,
                b,
                f"{a - b:+d}",
            ]
        )
    table = audit_calls.table
    samples = [s for rows in peers.values() for s in rows.values()]
    count = sum("grade" in s for s in samples)
    bills = [s["latest"] for s in samples if "latest" in s]
    bill = {k: sum(row[k] for row in bills) for k in ("calls", "nano")}
    lines = [
        "# DeepSWE 1.1 · Bird, mini et OpenHands sur la même route Pearl",
        "",
        (
            f"**Le correcteur indépendant a évalué {count} des 4 nouveaux essais.** "
            f"Bird H159 a échoué sur les deux tâches en {sum(r['calls'] for r in local.values())} appels au total. "
            "Les créneaux 15 (FastAPI) et 14 (kgateway) ont été choisis après ces deux échecs. "
            "Cette comparaison ciblée couvre 2 des 108 tâches de DeepSWE. Elle ne donne aucun rang officiel."
        ),
    ]
    faster = []
    for kind, samples in peers.items():
        grade = samples[15].get("grade")
        if grade and grade["reward"] and grade["calls"] < local[15]["first_saved_edit"]:
            faster.append(f"{LABELS[kind]} en {grade['calls']} appels")
    if faster:
        lines += [
            "",
            (
                "**FastAPI** · " + " et ".join(faster)
                + f". Chaque témoin cité a réussi avant le rang du premier enregistrement par l’éditeur "
                f"de Bird ({local[15]['first_saved_edit']}ᵉ appel). "
                f"Bird termine au {local[15]['calls']}ᵉ appel avec "
                f"{local[15]['f2p_total'] - local[15]['f2p_passed']} tests encore en échec. "
                "La comparaison porte sur les requêtes au modèle, indépendamment de leur durée."
            ),
        ]
    lines += [
        "",
        "## Verdicts sur Pearl Research",
        "",
        table(
            [
                "Tâche · harnais",
                "Verdict",
                "Appels",
                "À corriger",
                "À préserver",
                "Octets du diff",
                "Entrée",
                "Sortie",
                "Inférence USD",
            ],
            grades,
        ),
        "",
        (
            "« À corriger » compte les tests initialement en échec qui passent. "
            "« À préserver » compte les tests déjà réussis qui passent encore. "
            "Le correcteur indépendant évalue le diff collecté dans un environnement séparé. "
            "Les colonnes d’entrée et de sortie comptent les jetons. Un tiret indique une donnée manquante."
        ),
        "",
        f"Les derniers relevés des deux nouveaux jobs cumulent **{bill['calls']} appels "
        f"et {usd(bill)} USD** pour mini et OpenHands ensemble, hors Bird et frais d’hébergement. "
        + (
            "Ce montant est un minimum tant que les relevés sont incomplets."
            if count < 4
            else "Chaque exécution est comptée une seule fois."
        ),
    ]
    if paired:
        lines += [
            "",
            (
                "Chaque ligne retient uniquement les tâches où les deux harnais ont reçu un verdict. "
                "Un écart positif indique davantage d’appels pour Bird."
            ),
            "",
            table(
                [
                    "Témoin",
                    "Tâches",
                    "Succès Bird",
                    "Succès témoin",
                    "Appels Bird",
                    "Appels témoin",
                    "Écart",
                ],
                paired,
            ),
        ]
    if usage:
        lines += [
            "",
            "### Consommation observée sans verdict",
            "",
            table(
                [
                    "Tâche · harnais",
                    "Relevé",
                    "Appels",
                    "Entrée",
                    "Sortie",
                    "Inférence USD",
                ],
                usage,
            ),
            "",
            (
                "Seul le dernier relevé cumulatif de chaque exécution figure ici. "
                "Les relevés partiels donnent un minimum. Une fin de session seule ne vaut aucun verdict."
            ),
        ]
    lines += [
        "",
        "## Les vingt premiers appels sur Pearl",
        "",
        table(
            [
                "Tâche · harnais",
                "Entrée",
                "Sortie",
                "Entrée max.",
                "Tours outils",
                "Groupes",
                "Actions",
                "Inférence USD",
            ],
            marks,
        ),
        "",
        (
            "Entrée et sortie cumulent les jetons sur exactement vingt réponses facturées. "
            "Le maximum porte sur une requête. Chaque groupe contient au moins deux actions dans un seul tour. "
            "Bird compte les actions enregistrées après validation. Les deux autres compteurs recensent "
            "les appels d’outil proposés par le modèle, y compris ceux dont l’exécution reste inconnue. "
            "Ces vingt appels sont déjà inclus dans les relevés plus longs."
        ),
    ]
    if all("first20" in peers[k][15] for k in peers):
        lines += [
            "",
            "Sur FastAPI, Bird ne consigne aucune édition pendant ces vingt appels et rejette trois lots. "
            + "La sortie cumulée de mini représente "
            + f"{peers['mini'][15]['first20']['output'] / early[15]['output']:.1f}".replace(
                ".", ","
            )
            + " fois celle de Bird, celle d’OpenHands "
            + f"{peers['oh'][15]['first20']['output'] / early[15]['output']:.1f}".replace(
                ".", ","
            )
            + " fois. Les compteurs ne distinguent pas le code des autres jetons produits. "
            "Ils ne prouvent ni une modification plus précoce ni sa qualité.",
        ]
    lines += [
        "",
        "## Premiers essais publiés par le Hub",
        "",
        table(
            [
                "Tâche · harnais",
                "Verdict essai 1",
                "Appels essai 1",
                "Succès sur 3 essais",
            ],
            public,
        ),
        "",
        (
            "Le [relevé public](public_replay.csv) et [l’analyse des appels](calls.md) portent sur des "
            "exécutions distinctes. Les chiffres du Hub restent hors des paires Pearl."
        ),
        "",
        "## Protocole et vérification",
        "",
        (
            "Les trois harnais passent par le [routeur Hugging Face](https://huggingface.co/docs/inference-providers/en/tasks/chat-completion) "
            "à l’adresse `https://router.huggingface.co/v1/chat/completions`, avec un effort élevé "
            "et le modèle `Qwen/Qwen4-35B-A3B:pearl-research`. Le proxy vérifie le nom retourné, "
            "`Qwen/Qwen4-35B-A3B`. Les environnements des agents et des correcteurs autorisent uniquement la boucle réseau locale. "
            "Les exécutions natives utilisent [mini-swe-agent 2.4.6](https://pypi.org/project/mini-swe-agent/2.4.6/) avec LiteLLM 1.103.5 et "
            f"[OpenHands SDK et outils 1.62.0]({HUB}/locks/openhands-sdk/requirements.txt) avec LiteLLM 1.105.7. "
            f"Le [lanceur OpenHands]({HUB}/openhands_run.py) utilise ses réglages natifs sans navigateur."
        ),
        "",
        (
            f"La [configuration du Hub]({HUB}/models.json#L2211-L2306) fixe "
            "[Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/7e689cc8aa1658cac9c3186dacd502852f312385) "
            "sur SGLang. Le nom FP8 présenté à mini et OpenHands sur Pearl sert d’alias local. La révision exacte des poids, "
            "la quantification, le cache et le traitement des outils sur Pearl restent à confirmer. "
            "La fenêtre de référence atteint 1 048 576 jetons, avec une limite de sortie de 393 216 jetons "
            "au plus par appel. Les gabarits et l’historique transmis varient selon le harnais."
        ),
        "",
        "Les [compteurs filtrés](provider.json) lient chaque job à l’empreinte de sa commande. "
        + " · ".join(
            f"[{LABELS[k]}](https://huggingface.co/jobs/adubrou/{j})"
            for k, (j, _, _) in JOBS.items()
        )
        + " · [Jobs H159](../random20/run159.json) · [Verdicts H159](receipts.json) · [Actions H159](actions.json)",
        "",
        (
            "Le [contrôle hors ligne](provider_check.py) vérifie les identités, le démarrage simulé, "
            "l’ordre des relevés, les sommes et la concordance entre fin de session, empreinte du diff et verdict. "
            "Le test simulé ne consomme aucun appel facturé. Depuis `bench/campaign`, exécuter"
        ),
        "",
        "```sh",
        "PYTHONPATH=..:. python -BP -m ovh159.provider_check",
        "PYTHONPATH=..:. python -BP -m unittest ovh159.test_provider_check",
        "```",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(report(parse(SOURCE.read_bytes())), end="")

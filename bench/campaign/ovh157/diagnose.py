"""Audit where each first action and delivery diverge. No task or model text."""

from collections import Counter, defaultdict
from . import summary as s

SIGNALS = "a5dde07fac263546fa38ba8d0ca6fdeed41def9eaef2f0609279a0517e76c18e"
REQUESTS = "3b6910b07607f98a345ba796fcd5495c5914a0b87aaa3c3ef658935e9486dfbd"


def load(name, digest):
    raw = (s.BASE / name).read_bytes()
    if s.hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unregistered telemetry")
    return list(s.csv.DictReader(s.io.StringIO(raw.decode())))


def audit(data, actions, signals):
    groups = defaultdict(list)
    flags = defaultdict(list)
    keys = {(h, t) for h in s.NEW for t in s.TASKS}
    seen = set()
    for r in actions:
        k = r["arm"], r["task"]
        if k not in keys or int(r["request"]) != len(groups[k]) + 1:
            raise ValueError("Missing or repeated request")
        if (
            not r["group"]
            or (r["group"] != "-" and set(r["group"]) - set("rwxeufo"))
            or min(int(r["input_tokens"]), int(r["output_tokens"])) < 0
        ):
            raise ValueError("Invalid request")
        groups[k].append(r)
    for r in signals:
        k = r["arm"], r["task"]
        i = int(r["request"])
        if (
            k not in keys
            or not 1 <= i <= len(groups[k])
            or (k, i) in seen
            or r["finish"] != groups[k][i - 1]["finish"]
            or r["delivered"] not in ("0", "1")
        ):
            raise ValueError("Unmatched graph signal")
        seen.add((k, i))
        if r["delivered"] == "1":
            if r["reason"] not in s.ROUTES:
                raise ValueError("Unknown advice")
            flags[k].append(r)
    summary = Counter()
    states = defaultdict(Counter)
    if set(groups) != keys:
        raise ValueError("Incomplete panel")
    for (arm, task), calls in groups.items():
        row = data["git8", task, arm, 1]
        notes = flags[arm, task]
        if (
            len(calls) != int(row["calls_metered"])
            or any(
                sum(int(r[m]) for r in calls) != int(row[m])
                for m in ["input_tokens", "output_tokens"]
            )
            or [r["reason"] for r in notes] != row["route"].split()
            or sum(r["finish"] == "length" for r in calls)
            != int(row["length_finishes"])
        ):
            raise ValueError("Transport mismatch")
        if row["verdict"] == "ungraded":
            continue
        win = row["verdict"] == "pass"
        summary["graded"] += 1
        summary["open_gap_success"] += int(win and row["outstanding"] == "1")
        summary["no_gap_failure"] += int(not win and row["outstanding"] == "0")
        summary["empty_no_edit"] += int(
            row["stop"] == "empty_output" and not any("w" in r["group"] for r in calls)
        )
        for r in notes:
            if r["reason"] == "slice":
                prev = tuple(x["group"] for x in calls[: int(r["request"]) - 1])
                states[prev][row["verdict"]] += 1
                summary["forecast_diff"] += int(r["table"] != r["hybrid"])
                summary["edit"] += int(r["hybrid"] == "edit")
                summary["direct_write"] += int(r["observed"] == "project_write")
                summary["truncated"] += int(r["finish"] == "length")
            if r["reason"] == "reproduce":
                summary["recover"] += 1
                summary["next_run"] += int(r["observed"] == "project_run")
                summary["recovered_delivery"] += int(win)
    return dict(summary), dict(states)


def frozen():
    return audit(
        s.frozen(), load("decisions.csv", REQUESTS), load("signals.csv", SIGNALS)
    )


def render():
    summary, states = frozen()
    arms = s.compare(s.frozen())
    text = [
        "# Détail des tâches",
        "",
        "Le symbole ✓ désigne une livraison validée, × un échec vérifié. Chaque cellule donne aussi le nombre d’appels, coupures comprises. Les colonnes reprennent les mêmes premiers essais.",
        "",
        "| Projet | H117 | H156 | H157 | H158 | mini adapté |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in zip(*arms.values(), strict=True):
        if len({r["task"] for r in row}) != 1:
            raise ValueError("Different tasks")
        line = [row[0]["task"]] + [
            ("✓" if c["verdict"] == "pass" else "×") + " " + c["calls_metered"]
            for c in row
        ]
        text.append("| " + " | ".join(line) + " |")
    text.extend(
        [
            "",
            "## Que voit le prédicteur avant la première modification ?",
            "",
            "Le prédicteur reçoit une suite de groupes d’actions. Chaque groupe correspond à un appel. Le code x indique une commande terminée avec un code de sortie nul, rr deux lectures groupées et f une demande rejetée ou en erreur. La colonne des issues donne le verdict final de chaque session.",
            "",
            "| Historique transmis | Sessions | Réussites | Échecs |",
            "|---|---:|---:|---:|",
        ]
    )
    for k, c in sorted(states.items()):
        text.append(f"| {' → '.join(k)} | {c.total()} | {c['pass']} | {c['fail']} |")
    text.extend(
        [
            "",
            f"Sur {summary['graded']} essais, le système prédit {summary['edit']} éditions et change {summary['forecast_diff']} choix de la table. "
            f"La réponse immédiate contient {summary['direct_write']} écritures complètes de fichier et {summary['truncated']} coupures. "
            f"Sur les {summary['recover']} conseils de reprise, {summary['next_run']} sont suivis d’une commande et {summary['recovered_delivery']} d’une réussite finale.",
            "",
            f"{summary['empty_no_edit']} essais se terminent sans édition par les outils d’écriture. "
            f"Dans {summary['no_gap_failure']} essais, Bird ne signale plus de vérification manquante alors que le contrôle indépendant échoue. "
            f"Dans {summary['open_gap_success']} essai, la livraison réussit malgré une réserve interne.",
            "",
            "Une session sans réserve ne prouve pas qu’un correctif fonctionne. Un appel tronqué ne prouve pas que le modèle a essayé d’écrire. Les deux versions réutilisent les mêmes projets, les observations ne sont donc pas indépendantes.",
            "",
        ]
    )
    return "\n".join(text)


if __name__ == "__main__":
    print(render(), end="")

"""Private, read-only log reduction. No provider, Git or evaluation calls.

From bench/campaign, run python -B -m ovh159.ovh161 --collect ../../../ovai153
to snapshot the local logs. Omit --collect for an offline rebuild from the
public aggregate CSV. --output selects a separate output directory.
"""

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).parent
MODEL = "DeepSeek-V4.1-Flash-1017"
LEGACY = ("117", "159", "160")
ARMS = {
    "git": ("bird-on", "bird-off", "mini-on", "mini-off", *LEGACY),
    "python": ("bird-on", "mini-on", "159"),
}
SIZE = {"git": 18, "python": 32}
WIDE = {
    "bird-on": "Bird native terminal",
    "mini-on": "mini 2.4.6",
    "159": "H159 runtime no Git",
}
PLANS = (
    (
        "git",
        "terminal160/panel.json",
        LEGACY,
        "4f068fd0d1de06b07df20744b9df430d30416542cb81eb568391de7e97a756bc",
    ),
    (
        "git",
        "terminal161/bird-plan.json",
        ARMS["git"][:2],
        "8201d153eed93c8283c4e2de94e7d8f5ffb7ead47ff78c2884acfbd7de3744ef",
    ),
    (
        "git",
        "terminal161/mini-plan.json",
        ARMS["git"][2:4],
        "9d6bd3b6b06aae81ed7ca794c9494410e1c36654ec131ab07f901dd53f50670f",
    ),
    (
        "python",
        "terminal161/wide-plan.json",
        ARMS["python"],
        "ecacb786cebc153c0d3a6de8e072b7a288b16c05e7c5fd8abe298232e9c90578",
    ),
)
GIT_PIN = "b12149f841bb99665b6df196b2db672f09194ea7beba927f8a01527371056f4a"
KEYS = ("panel", "scope", "arm", "peer")
SUMS = ("passed", "calls", "inputs", "outputs", "length_calls", "length_trials")
HISTORY = ("continued_trials", "resent_chars")
FIELDS = (*KEYS, "graded", *SUMS, *HISTORY, "infra", "only")


def check(ok):
    if not ok:
        raise ValueError("Invalid benchmark counters, pairing or provenance")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def number(x):
    check(type(x) is int and 0 <= x < 10**12)
    return x


def plans(root):
    jobs = {}
    slots = {}
    for suite, path, arms, pin in PLANS:
        source = root / path
        data = source.read_bytes()
        check(digest(data) == pin)
        plan = json.loads(data)
        names = sorted({n for n, _ in plan})
        check(len(names) == SIZE[suite] and len(plan) == len(names) * len(arms))
        check(sorted(plan) == sorted([n, a] for n in names for a in arms))
        check(names == slots.setdefault(suite, names))
        for name, arm in plan:
            jobs[suite, arm, name] = source.parent / f"{arm}-{name}.jsonl"
    check(not set(slots["git"]).intersection(slots["python"]))
    return jobs


def history_known(suite, arm):
    return suite == "python" or arm not in LEGACY


def project(records, suite, arm, name):
    """Extract one complete grade or an ungraded state, never text or partial spend."""
    if not records:
        return None, None
    header = records[0]
    check(
        (header.get("arm"), header.get("slot"), header.get("model"))
        == (arm, name, MODEL)
    )
    fixture = header.get("fixture")
    check(isinstance(fixture, str) and re.fullmatch("[0-9a-f]{64}", fixture))
    if suite == "python":
        check(header.get("panel") == "wide161" and header.get("profile") == WIDE[arm])
    else:
        check("panel" not in header and "profile" not in header)
    check(
        not any("pass_oracle" in row or "infrastructure" in row for row in records[:-1])
    )
    end = records[-1]
    if "infrastructure" in end:
        check("pass_oracle" not in end)
        return fixture, "infra"
    if "pass_oracle" not in end:
        return fixture, None
    check(
        type(end["pass_oracle"]) is bool
        and end["stop"] in ("answer", "stuck", "timeout", "budget", "other")
    )
    if suite == "git":
        flags = (
            "committed_ok",
            "delivered",
            "branch",
            "nonempty",
            "clean",
            "workspace_ok",
        )
        check(all(type(end[k]) is bool for k in flags))
        check(end["pass_oracle"] == (end["committed_ok"] and end["delivered"]))
        check(
            not end["delivered"] or all(end[k] for k in ("branch", "nonempty", "clean"))
        )
    check(1 <= number(end["calls"]) <= 40 and len(records) == end["calls"] + 3)
    check(number(records[1]["tools"]) > 0)
    inputs = outputs = length = sent = 0
    for i, r in enumerate(records[2:-1], 1):
        inputs += number(r["in_tokens"])
        outputs += number(r["out_tokens"])
        check(
            number(r["call"]) == i
            and number(r["inputs"]) == inputs
            and number(r["outputs"]) == outputs
        )
        check(r["finish"] in ("stop", "length", "tool_calls", "other"))
        length += r["finish"] == "length"
        if history_known(suite, arm):
            chars = number(r["reasoning_sent"])
            check(not chars or (i > 1 and arm.endswith("-on")))
            check(bool(chars) == bool(number(r["reasoning_messages"])))
            sent += chars
    check(number(end["inputs"]) == inputs and number(end["outputs"]) == outputs)
    return fixture, {
        "passed": int(end["pass_oracle"]),
        "calls": end["calls"],
        "inputs": inputs,
        "outputs": outputs,
        "length_calls": length,
        "length_trials": int(length > 0),
        "continued_trials": int(sent > 0),
        "resent_chars": sent,
    }


def read_log(path):
    if not path.exists():
        return []
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 256000)
    # A writer flushes each JSON object followed by a newline. A final fragment
    # (including a torn UTF-8 sequence) is not evidence of a complete verdict.
    return [json.loads(line) for line in path.read_bytes().split(b"\n")[:-1]]


def collect(root):
    results = {s: {a: {} for a in arms} for s, arms in ARMS.items()}
    infra = Counter()
    fixtures = {s: {} for s in ARMS}
    for (suite, arm, name), path in sorted(plans(root).items()):
        fixture, record = project(read_log(path), suite, arm, name)
        if fixture is not None:
            check(fixtures[suite].setdefault(name, fixture) == fixture)
        if record == "infra":
            infra[suite, arm] += 1
        elif record is not None:
            results[suite][arm][name] = record
    for suite, mapping in fixtures.items():
        check(len(set(mapping.values())) == len(mapping))
        if suite == "git" and len(mapping) == SIZE[suite]:
            check(digest(json.dumps(sorted(mapping.items())).encode()) == GIT_PIN)
    return aggregate(results, infra)


def layout():
    for suite, arms in ARMS.items():
        for scope in ("all", "common"):
            for arm in arms:
                yield suite, scope, arm, ""
        for a, b in combinations(arms, 2):
            yield suite, "pair", a, b
            yield suite, "pair", b, a


def aggregate(results, infra):
    rows = []
    for suite, scope, arm, peer in layout():
        groups = results[suite]
        cohort = groups if scope == "common" else [arm, peer] if peer else [arm]
        selected = sorted(set.intersection(*(set(groups[x]) for x in cohort)))
        row = {
            "panel": suite,
            "scope": scope,
            "arm": arm,
            "peer": peer,
            "graded": len(selected),
        }
        for key in (*SUMS, *HISTORY):
            row[key] = (
                None
                if key in HISTORY and not history_known(suite, arm)
                else sum(groups[arm][i][key] for i in selected)
            )
        row["infra"] = infra[suite, arm] if scope == "all" else None
        row["only"] = (
            sum(groups[arm][i]["passed"] > groups[peer][i]["passed"] for i in selected)
            if peer
            else None
        )
        rows.append(row)
    validate(rows)
    return rows


def validate(rows):
    index = {}
    for row, key in zip(rows, layout(), strict=True):
        check(tuple(row[k] for k in KEYS) == key)
        suite, scope, arm, peer = key
        index[key] = row
        for k in FIELDS[len(KEYS) :]:
            blank = (
                (k == "infra" and scope != "all")
                or (k == "only" and not peer)
                or (k in HISTORY and not history_known(suite, arm))
            )
            if blank:
                check(row[k] is None)
            else:
                number(row[k])
        n = row["graded"]
        check(
            n + (row["infra"] or 0) <= SIZE[suite]
            and row["passed"] <= n <= row["calls"] <= 40 * n
        )
        check(
            row["length_trials"] <= min(row["length_calls"], n)
            and row["length_calls"] <= row["calls"]
        )
        check(bool(row["length_trials"]) == bool(row["length_calls"]))
        check(not row["resent_chars"] or arm.endswith("-on"))
        check(
            bool(row["resent_chars"]) == bool(row["continued_trials"])
            and (row["continued_trials"] or 0) <= n
        )
        check(n or not any(row[k] for k in SUMS))
        if scope != "all":
            total = index[suite, "all", arm, ""]
            check(
                n <= total["graded"]
                and n - row["passed"] <= total["graded"] - total["passed"]
            )
            for k in (*SUMS, *HISTORY):
                check((row[k] or 0) <= (total[k] or 0))
                check(n != total["graded"] or row[k] == total[k])
    for suite, arms in ARMS.items():
        shared = {index[suite, "common", a, ""]["graded"] for a in arms}
        check(len(shared) == 1)
        common = shared.pop()
        check(
            common
            >= SIZE[suite]
            - sum(SIZE[suite] - index[suite, "all", a, ""]["graded"] for a in arms)
        )
        for x, y in combinations(arms, 2):
            a, b = index[suite, "pair", x, y], index[suite, "pair", y, x]
            n = a["graded"]
            check(common <= n == b["graded"])
            check(
                n
                >= sum(index[suite, "all", z, ""]["graded"] for z in (x, y))
                - SIZE[suite]
            )
            check(0 <= a["passed"] - a["only"] == b["passed"] - b["only"])
            check(a["passed"] + b["only"] <= n)
            for pair in (a, b):
                sub = index[suite, "common", pair["arm"], ""]
                for k in (*SUMS, *HISTORY):
                    check(
                        (sub[k] or 0) <= (pair[k] or 0)
                        and (n != common or sub[k] == pair[k])
                    )
    return index


def encode(rows):
    validate(rows)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("ascii")


def decode(data):
    reader = csv.DictReader(io.StringIO(data.decode("ascii")))
    check(tuple(reader.fieldnames or ()) == FIELDS)
    rows = []
    for row in reader:
        for k in FIELDS[len(KEYS) :]:
            row[k] = int(row[k]) if row[k] else None
        rows.append(row)
    check(encode(rows) == data)
    return rows


def n(x):
    return "—" if x is None else f"{x:,}".replace(",", " ")


def label(arm):
    return "H" + arm if arm in LEGACY else arm


def report(rows):
    index = validate(rows)
    total = sum(r["graded"] for r in rows if r["scope"] == "all")
    planned = sum(SIZE[s] * len(arms) for s, arms in ARMS.items())
    infra = sum(r["infra"] for r in rows if r["scope"] == "all")
    out = [
        "# DeepSeek · comparaison locale sur 18 tâches Git et 32 exercices Python",
        "",
        (
            f"**{total} verdicts sur {planned} essais prévus.** "
            f"Essais sans verdict · {planned - total} au total, dont {infra} avec erreur d’infrastructure "
            f"et {planned - total - infra} sans relevé complet.\n\n"
            "Seuls les essais avec verdict et compteurs concordants entrent dans les comparaisons."
        ),
        "",
    ]

    def table(*cells):
        line(*cells)
        line(*["---"] * len(cells))

    def line(*cells):
        out.append("| " + " | ".join(str(c) for c in cells) + " |")

    def sentence(suite):
        a, b = (
            index[suite, "pair", x, y]
            for x, y in (("bird-on", "mini-on"), ("mini-on", "bird-on"))
        )
        if not a["graded"]:
            return (
                "Aucune tâche avec verdict commun à bird-on et mini-on pour le moment."
            )
        tasks = (
            "la **seule tâche commune**"
            if a["graded"] == 1
            else f"les **{a['graded']} tâches communes**"
        )
        return (
            f"Sur {tasks}, bird-on obtient **{a['passed']} succès** en **{n(a['calls'])} appels** et "
            f"mini-on **{b['passed']} succès** en **{n(b['calls'])} appels**. "
            f"Succès propres à bird-on et à mini-on, respectivement **{a['only']} et {b['only']}**."
        )

    out.extend(
        [
            "Le même modèle déclaré, **"
            + MODEL
            + "**, reçoit des requêtes à température nulle. "
            "Les variantes `on` autorisent la retransmission du champ facultatif `reasoning` des réponses précédentes. "
            "Les variantes `off` l’enlèvent. Ce réglage ne désactive pas le raisonnement du modèle. "
            "Bird désigne la boucle de terminal H161 et mini l’adaptateur local de DefaultAgent 2.4.6.",
            "",
        ]
    )
    for suite, arms in ARMS.items():
        git = suite == "git"
        out.extend(
            [
                f"## {'Git · 18 tâches synthétiques' if git else 'Python · 32 exercices de la sélection Aider'}",
                "",
                sentence(suite),
                "",
            ]
        )
        if git:
            out.extend(
                [
                    (
                        "Le correcteur exige un commit sur la branche demandée et vérifie le fichier inclus dans ce commit. "
                        "H117, H159 et H160 proviennent de la série précédente. Les empreintes confirment que les sept variantes partent des mêmes fichiers."
                    ),
                    "",
                ]
            )
        else:
            out.extend(
                [
                    (
                        "[Aider Polyglot, sélection Python issue d’Exercism](https://github.com/Aider-AI/polyglot-benchmark/tree/7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f/python/exercises/practice). "
                        "Sur les 34 exercices, deux ont été écartés avant les essais. L’un porte sur le chiffrement et les tests de l’autre ne se chargent pas avec l’interface fournie. "
                        "Les 32 modules initiaux échouent aux contrôles. Les 557 tests restent hors de l’espace du modèle. "
                        "Le correcteur examine une soumission finale dans un environnement neuf. Aucun commit n’est requis. "
                        "H159 utilise son fonctionnement ordinaire sans activation du mode de livraison Git. "
                        "Ce protocole local diffère du benchmark Aider à deux tentatives."
                    ),
                    "",
                ]
            )
        out.extend(["### Couverture par variante", ""])
        table(
            "Variante",
            "Verdicts",
            "Sans verdict",
            "Dont erreurs",
            "Succès",
            "Appels",
            "Réponses coupées",
            "Essais avec coupure",
            "Essais avec renvoi",
        )
        for arm in arms:
            r = index[suite, "all", arm, ""]
            cnt = r["graded"]
            line(
                label(arm),
                f"{cnt}/{SIZE[suite]}",
                SIZE[suite] - cnt,
                r["infra"],
                *(
                    n(r[k]) if cnt else "—"
                    for k in (
                        "passed",
                        "calls",
                        "length_calls",
                        "length_trials",
                        "continued_trials",
                    )
                ),
            )
        shared = index[suite, "common", arms[0], ""]["graded"]
        out.extend(["", f"### Les {len(arms)} variantes sur les mêmes tâches", ""])
        if shared:
            out.extend(
                [
                    (
                        "Une seule tâche dispose d’un verdict pour chaque variante."
                        if shared == 1
                        else f"Les totaux portent sur les **{shared} tâches** avec un verdict pour chaque variante."
                    ),
                    "",
                ]
            )
            table(
                "Variante",
                "Succès",
                "Appels",
                "Jetons d’entrée",
                "Jetons de sortie",
                "Caractères renvoyés",
            )
            for arm in arms:
                r = index[suite, "common", arm, ""]
                line(
                    label(arm),
                    f"{r['passed']}/{shared}",
                    *(n(r[k]) for k in ("calls", "inputs", "outputs", "resent_chars")),
                )
        else:
            out.extend(
                ["Aucune tâche commune à toutes les variantes pour le moment.", ""]
            )
        out.extend(
            [
                "",
                "### Comparaisons par paire",
                "",
                (
                    "Chaque ligne garde les tâches terminées par les deux variantes. "
                    "Les valeurs séparées par une barre suivent l’ordre des variantes de gauche à droite. "
                    "La colonne « Succès propres » compte les tâches réussies par une seule des deux."
                ),
                "",
            ]
        )
        table(
            "Paire",
            "Tâches",
            "Succès",
            "Succès propres",
            "Appels",
            "Entrées en jetons",
            "Sorties en jetons",
        )
        for x, y in combinations(arms, 2):
            # All matched pairs are in the CSV. Keep the table focused on the
            # primary comparisons and on like-for-like continuation settings.
            if git and (x in ("bird-off", "mini-off") and y != "mini-off"):
                continue
            if git and (x, y) == ("bird-on", "mini-off"):
                continue
            a, b = index[suite, "pair", x, y], index[suite, "pair", y, x]
            line(
                label(x) + " / " + label(y),
                a["graded"],
                *(
                    f"{n(a[k])} / {n(b[k])}" if a["graded"] else "—"
                    for k in ("passed", "only", "calls", "inputs", "outputs")
                ),
            )
        out.append("")
    out.extend(
        [
            "## Lecture des compteurs",
            "",
            "- Un appel correspond à une requête au modèle. Une requête peut proposer plusieurs outils. Les jetons proviennent des compteurs du fournisseur. Les entrées recomptent l’historique à chaque appel.",
            "- Une coupure correspond au signal `finish_reason=length`. Le modèle peut poursuivre ensuite. Ce signal seul ne permet de déduire ni l’exécution d’une commande ni le verdict. Les sorties d’outils peuvent également être abrégées par le harnais.",
            "- Les renvois mesurent les caractères du champ facultatif réinséré dans les requêtes. Le même texte peut être compté plusieurs fois. Un tiret indique une mesure absente ou un ensemble vide. Les séries Git antérieures ne comptent pas ces renvois.",
            "- Le client reconstruit les messages à chaque appel. La boucle Bird H161 limite leur taille sérialisée à 140 000 caractères en retirant d’abord les anciens champs facultatifs, puis les tours complets les plus anciens. Mini réutilise son historique accepté. Les deux historiques disponibles pour un même rang d’appel peuvent donc différer.",
            "- Les garde-fous du transport contrôlent avant envoi 40 appels, 850 secondes, 16 384 jetons de sortie par appel et 145 000 caractères de requête JSON. Le seuil de dépenses de 0,80 USD utilise le barème interne antérieur de 0,31 USD par million de jetons d’entrée et 1,25 USD par million de jetons de sortie. Il ne constitue pas une facture. Une erreur d’infrastructure ne révèle pas à elle seule quelle limite a été atteinte.",
            "- Un essai par tâche et variante. Les groupes disponibles peuvent dépendre de la durée, des interruptions et de l’ordre d’exécution. Les écarts observés ne permettent ni attribution causale ni classement officiel. Aucune valeur manquante n’est imputée.",
            "",
            "## Reproduction hors ligne",
            "",
            (
                "Depuis `bench/campaign`, `python -B -m ovh159.ovh161` vérifie la structure, les totaux et les paires du [CSV agrégé](ovh161.csv), puis régénère cette page. "
                "La collecte privée vérifie les quatre plans, les empreintes des tâches, les numéros d’appel et les cumuls. Elle exclut les réponses et le contenu des tâches du CSV. [Calcul](ovh161.py) · [Tests](test_ovh161.py)"
            ),
            "",
            "SHA-256 du CSV `" + digest(encode(rows)) + "`",
            "",
        ]
    )
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args(argv)
    path = args.output / "ovh161.csv"
    md = args.output / "ovh161.md"
    if args.collect:
        rows = collect(args.collect)
        data = encode(rows)
    else:
        data = path.read_bytes()
        rows = decode(data)
        if md.exists():
            check(
                md.read_text(encoding="utf-8").endswith(
                    "SHA-256 du CSV `" + digest(data) + "`\n"
                )
            )
    rendered = report(rows)
    if args.collect:
        args.output.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    md.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()

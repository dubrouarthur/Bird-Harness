"""Paired DeepSWE 1.1 tool activity for the first scored attempt.

Run with PYTHONPATH=bench:bench/campaign. Offline reporting is the default.
--refresh retrieves public ATIFs in memory, verifies the release and recorded
trajectory digests, and compares only numeric counts and identifiers. Never run
recorded commands or inspect prompts, messages, reasoning or tool output.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

from random20 import events121, frozen_hub as hub, signals121
from random20.deep_swe_usage import table


AGENTS = {"openhands-sdk": "1.62.0", "mini-swe-agent": "2.4.6"}
HERE = Path(__file__).parent
CSV = HERE / "peer_phases.csv"
PIN = "af593f7a1324c77064884b7953338df63c725b5449de2cb2a1ef30f73b429b14"
FIELDS = (
    "turns actions groups read_groups edit_groups shell shell_commits commit_turns "
    "first_commit last_commit edit_turns first_edit last_edit suite_turns first_suite "
    "filtered_suite_turns early_actions early_groups early_edits early_suites "
    "before between after checks_between checks_after reviews_after commits_after repairs "
    "same_turn_commit_edit simple_commits simple_after commit_first_word check_then_commit "
    "commit_with_stage commit_with_cd commit_with_config"
).split()
KEYS = ["pair", "harness", "passed", "calls", "sha256", *FIELDS]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sources(archive):
    blob = (
        hub.verify(archive.read_bytes(), hub.DIGEST, hub.SIZE)
        if archive else hub.read_public(hub.ARCHIVE, hub.DIGEST, hub.SIZE)
    )
    cells = hub.split_cells(blob)
    by_task = {}
    for agent, version in AGENTS.items():
        name = f"results/{agent}/Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv"
        for r in table(cells[name]):
            if r["attempt"] != "1":
                continue
            pair = by_task.setdefault(r["task"], {})
            require(agent not in pair and r["harness"] == agent and r["harness_version"] == version
                    and r["model"] == hub.MODEL and r["effort"] == "high"
                    and r["provider"] == "hf-endpoint" and r["verdict"] in ("pass", "fail")
                    and int(r["calls"]) > 0, "source identity")
            pair[agent] = r
    require(len(by_task) == 108 and all(row.keys() == AGENTS.keys() for row in by_task.values()),
            "incomplete paired population")
    for number, name in enumerate(sorted(by_task), 1):
        for agent in AGENTS:
            yield number, by_task[name][agent]


# Sensitivity check for common Git global options and environment prefixes.
# Match command heads only. No shell expansion, execution or logging.
_WORD = r"""(?:[^\s;&|'"\\]|'[^'\n]*'|"[^"\n]*"|\\[^\n])+"""
_GIT = (
    r"(?:env[ \t]+)?(?:[A-Za-z_][A-Za-z0-9_]*=" + _WORD + r"[ \t]+)*"
    r"git[ \t]+(?:(?:(?:-c|-C)[ \t]+" + _WORD + r"|--no-pager|--no-optional-locks)[ \t]+)*"
    r"commit(?=[\s;&|]|$)"
)
GIT_HEAD = re.compile(_GIT)
CD = re.compile(r"(?:^|[;&|\n])\s*cd[ \t]+")
CONFIG = re.compile(r"(?:^|[;&|\n])\s*git[ \t]+(?:-c|config)[ \t]+")
GIT_ANY = re.compile(r"(?:^|[;&|\n])\s*" + _GIT)


def measure(steps):
    data = Counter()
    suites, reviews, commits, edits = [], [], [], []
    simple = []
    for step in steps:
        tools = step.get("tool_calls") or []
        if not tools:
            continue
        data["turns"] += 1
        n = data["turns"]
        grouped = len(tools) > 1
        data["actions"] += len(tools)
        data["groups"] += grouped
        tags = [events121.classify(t) for t in tools]
        edited = any("edit" in kind for kind, _ in tags)
        data["read_groups"] += grouped and all(kind == {"view"} for kind, _ in tags)
        data["edit_groups"] += grouped and edited
        shell = [i for i, t in enumerate(tools) if t.get("function_name") in ("terminal", "bash")]
        data["shell"] += len(shell)
        if any("commit" in tags[i][0] for i in shell):
            simple.append(n)
        requests = [(tags[i][0], tags[i][1]) for i in shell
                    if "commit" in tags[i][0] or GIT_ANY.search(tags[i][1])]
        if requests:
            commits.append(n)
            data["shell_commits"] += len(requests)
            data["commit_first_word"] += sum(bool(GIT_HEAD.match(cmd)) for _, cmd in requests)
            data["commit_with_stage"] += sum("stage" in kind for kind, _ in requests)
            data["commit_with_cd"] += sum(bool(CD.search(cmd)) for _, cmd in requests)
            data["commit_with_config"] += sum(bool(CONFIG.search(cmd)) for _, cmd in requests)
            data["same_turn_commit_edit"] += edited
        if edited:
            edits.append(n)
        # One recognizable runner invocation per action and no edit in this
        # model turn. Do not assign an order to tools within a group.
        checked = [tags[i][0] for i in shell if not edited and len(signals121.SUITE.findall(tags[i][1])) == 1]
        if checked:
            suites.append(n)
            data["filtered_suite_turns"] += any("filtered" in k for k in checked)
        if any("review" in kind for kind, _ in tags):
            reviews.append(n)
        if n <= 20:
            data["early_actions"] += len(tools)
            data["early_groups"] += grouped
            data["early_edits"] += edited
            data["early_suites"] += bool(checked)
    data.update(edit_turns=len(edits), suite_turns=len(suites), commit_turns=len(commits))
    data["simple_commits"] = len(simple)
    if suites:
        data["first_suite"] = suites[0]
    if commits:
        data["first_commit"], data["last_commit"] = commits[0], commits[-1]
    if edits:
        first, last = edits[0], edits[-1]
        data["first_edit"], data["last_edit"] = first, last
        data["before"], data["between"], data["after"] = first - 1, last - first + 1, data["turns"] - last
        data["checks_between"] = sum(first < t < last for t in suites)
        data["checks_after"] = sum(t > last for t in suites)
        data["reviews_after"] = sum(t > last for t in reviews)
        data["commits_after"] = sum(t > last for t in commits)
        data["simple_after"] = sum(t > last for t in simple)
        data["check_then_commit"] = int(any(last < t < commits[-1] for t in suites) if commits else False)
        data["repairs"] = sum(any(a < t < b for t in suites) for a, b in zip(edits, edits[1:]))
    return {field: data[field] for field in FIELDS}


def collect(pair):
    number, row = pair
    for attempt in range(3):
        try:
            blob = events121.a.fetch(row)
            break
        except (OSError, ValueError):
            if attempt == 2:
                raise ValueError(f"unavailable pair {number}") from None
            time.sleep(2**attempt)
    payload = json.loads(blob)
    info = payload["agent"]
    name = row["harness"]
    require((info["name"], info["version"], info["model_name"]) ==
            (name, AGENTS[name], "openai/" + hub.MODEL), f"agent identity pair {number}")
    return dict(pair=number, harness=name, passed=int(row["verdict"] == "pass"),
                calls=int(row["calls"]), sha256=hashlib.sha256(blob).hexdigest(),
                **measure(payload["steps"]))


def validate(rows):
    expected = [(n, a) for n in range(1, 109) for a in AGENTS]
    require([(r["pair"], r["harness"]) for r in rows] == expected, "pair order")
    require(len({r["sha256"] for r in rows}) == len(rows), "repeated trajectory")
    for r in rows:
        require(list(r) == KEYS and re.fullmatch("[0-9a-f]{64}", r["sha256"]), "schema")
        require(r["passed"] in (0, 1) and r["calls"] > 0
                and all(type(r[k]) is int and r[k] >= 0 for k in FIELDS), "invalid count")
        require(0 < r["turns"] <= r["actions"] and r["groups"] <= r["actions"] - r["turns"]
                and r["read_groups"] + r["edit_groups"] <= r["groups"], "groups")
        if r["edit_turns"]:
            require(1 <= r["first_edit"] <= r["last_edit"] <= r["turns"]
                    and r["before"] == r["first_edit"] - 1
                    and r["between"] == r["last_edit"] - r["first_edit"] + 1
                    and r["after"] == r["turns"] - r["last_edit"], "phases")
        require(r["simple_after"] <= r["commits_after"] <= r["commit_turns"] <= r["shell_commits"]
                and r["simple_commits"] <= r["commit_turns"]
                and r["checks_between"] + r["checks_after"] <= r["suite_turns"], "markers")


def load():
    require(hashlib.sha256(CSV.read_bytes()).hexdigest() == PIN, "snapshot changed")
    with CSV.open(encoding="utf-8", newline="") as stream:
        rows = [{k: v if k in ("harness", "sha256") else int(v) for k, v in r.items()}
                for r in csv.DictReader(stream)]
    validate(rows)
    return rows


def refresh(snapshot, archive):
    with ThreadPoolExecutor(4) as pool:
        for i, (row, old) in enumerate(zip(pool.map(collect, sources(archive)), snapshot, strict=True), 1):
            require(row == old, f"source digest or metrics changed, row {i}")
    print(f"{len(snapshot)} public trajectories matched the snapshot.")


def report(rows):
    paired = list(zip(rows[::2], rows[1::2], strict=True))
    agents = rows[::2], rows[1::2]
    outcomes = Counter((a["passed"], b["passed"]) for a, b in paired)
    order = Counter((a["first_edit"] > b["first_edit"]) - (a["first_edit"] < b["first_edit"])
                    for a, b in paired)

    def number(x):
        return f"{x:,}".replace(",", " ").replace(".0", "").replace(".", ",")

    lines = [
        "# DeepSWE 1.1 · Du premier outil à la demande de commit",
        "",
        "**216 trajectoires publiques sur les 108 mêmes tâches.** Premier essai noté de chaque harnais, "
        "Qwen4-35B-A3B-FP8, effort élevé, endpoint du Hub. OpenHands SDK 1.62.0 et mini-swe-agent 2.4.6.",
        "",
        f"Les deux harnais réussissent sur {outcomes[1, 1]} tâches. OpenHands seul en réussit {outcomes[1, 0]}, "
        f"mini seul {outcomes[0, 1]}. Les deux échouent sur {outcomes[0, 0]}.",
        "",
        "## Quand les agents passent à l’édition",
        "",
        f"Le premier indice d’édition arrive plus tard chez OpenHands sur {order[1]} tâches, "
        f"plus tôt sur {order[-1]} et au même tour sur {order[0]}. Un tour correspond à une étape ATIF "
        "avec au moins un appel d’outil. Les rangs commencent à 1. Les appels du modèle et les tours "
        "avec outil sont comptés séparément.",
        "",
    ]

    def table_of(items):
        lines.extend(["| Mesure | OpenHands SDK | mini-swe-agent |", "|---|---:|---:|"])
        for label, fn in items:
            lines.append(f"| {label} | " + " | ".join(str(fn(c)) for c in agents) + " |")
        lines.append("")

    def total(k):
        return lambda c: number(sum(r[k] for r in c))

    def any_trial(k):
        return lambda c: sum(bool(r[k]) for r in c)

    def timing(k):
        def med(c):
            v = [r[k] for r in c if r[k] or not k.startswith("first_")]
            return f"{number(median(v))} ({len(v)} essais)" if len(v) < len(c) else number(median(v))
        return med

    def by_verdict(k, passed):
        def rate(c):
            x = [r for r in c if r["passed"] == passed]
            return f"{any_trial(k)(x)}/{len(x)}"
        return rate

    table_of([
        ("Réussites sur 108", total("passed")),
        ("Appels du modèle", total("calls")),
        ("Tours avec outil", total("turns")),
        ("Actions demandées", total("actions")),
        ("Rang médian de la première édition", timing("first_edit")),
        ("Rang médian de la première suite repérée", timing("first_suite")),
        ("Rang médian de la première demande de commit", timing("first_commit")),
        ("Tours avant la première édition, médiane", timing("before")),
        ("Tours de la première à la dernière édition incluses, médiane", timing("between")),
        ("Tours après la dernière édition, médiane", timing("after")),
    ])
    lines.extend(["Les phases comprennent toutes les actions de leur intervalle. Les médianes de phase "
                  "ne s’additionnent pas. Les rangs manquants sont exclus des médianes.", "",
                  "## Groupes d’actions et vérification", ""])
    table_of([
        ("Tours avec plusieurs actions", total("groups")),
        ("Dont groupes avec uniquement des indices de lecture", total("read_groups")),
        ("Dont groupes avec une édition possible", total("edit_groups")),
        ("Tours groupés dans les 20 premiers tours de chaque essai", total("early_groups")),
        ("Essais avec édition dans les 20 premiers tours", any_trial("early_edits")),
        ("Essais avec suite dans les 20 premiers tours", any_trial("early_suites")),
        ("Essais avec une suite avant la première édition",
         lambda c: sum(0 < r["first_suite"] < r["first_edit"] for r in c)),
        ("Essais avec une suite entre deux éditions", any_trial("repairs")),
        ("Essais avec une suite après la dernière édition", any_trial("checks_after")),
        ("Essais avec diff ou statut Git après la dernière édition", any_trial("reviews_after")),
        ("Tours avec une suite repérée", total("suite_turns")),
        ("Dont tours avec filtre dans une commande de test", total("filtered_suite_turns")),
    ])
    lines.extend([
        "La détection de suite retient une seule invocation reconnue par action et exclut tout tour "
        "contenant aussi une édition possible. Elle peut manquer des scripts ou des commandes enveloppées. "
        "Un filtre indique une sortie potentiellement partielle. Aucun résultat de test n’est déduit. "
        "Un groupe décrit des appels dans la même réponse, sans présumer une exécution simultanée.",
        "",
        "## Les agents demandent-ils un commit dans le terminal ?",
        "",
    ])
    table_of([
        ("Essais avec demande de commit, détection simple", any_trial("simple_commits")),
        ("Essais avec demande de commit, détection élargie", any_trial("first_commit")),
        ("Parmi les réussites", by_verdict("first_commit", 1)),
        ("Parmi les échecs", by_verdict("first_commit", 0)),
        ("Essais avec demande de commit après la dernière édition", any_trial("commits_after")),
        ("Essais avec dernière édition, puis suite, puis commit sur trois tours distincts", any_trial("check_then_commit")),
        ("Actions de terminal avec demande de commit", total("shell_commits")),
        ("Dont actions contenant aussi git add", total("commit_with_stage")),
        ("Dont actions contenant aussi un changement de répertoire", total("commit_with_cd")),
        ("Dont actions contenant git -c ou git config", total("commit_with_config")),
    ])
    lines.extend([
        "Une demande de commit figure dans toutes les réussites et dans la plupart des échecs. "
        "Le marqueur simple recherche git commit avec un éventuel changement de répertoire via -C. "
        "La version élargie reconnaît aussi des options globales, dont -c, et des préfixes d’environnement. "
        "Les trois dernières catégories peuvent se recouper. Une commande composée peut s’arrêter "
        "avant le commit. Seuls des contrôles Git indépendants pourraient confirmer le changement de HEAD.",
        "",
        "## Sources et reproduction",
        "",
        "L’[archive du Hub](" + hub.BASE + hub.ARCHIVE + ") fixe les verdicts, versions et chemins. "
        "Une tentative d’infrastructure sans note est exclue. Les numéros de paire suivent l’ordre des "
        "identifiants de tâche triés. Ils sont indépendants du tirage historique de Bird.",
        "",
        "Le [relevé](peer_phases.csv) conserve les empreintes SHA-256 des trajectoires et les compteurs. "
        "Le [calcul](peer_phases.py) utilise les catégories publiques de [events121](../random20/events121.py) "
        "et le détecteur de suite de [signals121](../random20/signals121.py). Une édition repérée peut avoir "
        "échoué. Une commande citée dans un script peut être comptée et un alias peut être ignoré. "
        "Les comparaisons restent descriptives. Elles ne mesurent aucun effet causal sur Bird.",
        "",
        "Depuis la racine du dépôt, remplacer le chemin du script si nécessaire. La première commande recalcule "
        "le rapport hors ligne. La seconde compare les données publiques aux 216 empreintes et compteurs. "
        "Aucune commande issue des trajectoires n’est exécutée.",
        "",
        "```sh",
        "export PYTHONPATH=bench:bench/campaign",
        "python -BP bench/campaign/ovh159/peer_phases.py",
        "python -BP bench/campaign/ovh159/peer_phases.py --refresh",
        "```",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    rows = load()
    if args.refresh:
        refresh(rows, args.archive)
    else:
        print(report(rows))


if __name__ == "__main__":
    main()

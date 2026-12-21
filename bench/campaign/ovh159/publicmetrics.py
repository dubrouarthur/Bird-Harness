"""Public Qwen4 counters only. No inference, grading, solution or text analysis."""

import argparse
import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median

from ovh159 import public_replay as panel
from random20.paired88 import require


def counters(obj):
    # Project structural lengths and integer counts immediately, without
    # looking up any messages, arguments, action names or observation data.
    return {
        k: len(v or []) if k == "tool_calls" else v
        for k, v in obj.items()
        if k
        in {
            "steps",
            "metrics",
            "source",
            "completion_tokens",
            "prompt_tokens",
            "tool_calls",
        }
    }


def measure(pair):
    r, meters = pair
    r = dict(r, output=int(meters["output_tokens"]), inputs=int(meters["input_tokens"]))
    r["per_call"] = r["output"] / r["calls"]
    for attempt in range(3):
        try:
            blob = panel.events121.a.fetch(meters)
            break
        except (OSError, TimeoutError):
            if attempt == 2:
                return dict(r, quality="absent")
            time.sleep(1 + attempt)
    require(
        hashlib.sha256(blob).hexdigest() == r["sha256"], "changed public projection"
    )
    steps = json.loads(blob, object_hook=counters)["steps"]
    agents = [s for s in steps if s.get("source") == "agent"]
    actions = [s.get("tool_calls", 0) for s in agents]
    require(
        sum(actions) == r["actions"]
        and sum(bool(x) for x in actions) == r["turns"]
        and sum(x > 1 for x in actions) == r["groups"],
        "ATIF groups",
    )
    # Match the first 20 ATIF steps to real meter records individually.
    # An unaligned later condensation does not invalidate a matching prefix.
    for attempt in range(3):
        try:
            url = panel.frozen_hub.BASE + meters["trial_path"] + "agent/hlb-meter.jsonl"
            with urllib.request.urlopen(url, timeout=12) as stream:
                billed = [
                    (v.get("call"), v.get("status"), v.get("input"), v.get("output"))
                    for line in stream
                    if (v := json.loads(line)).get("method") == "POST"
                    and not v.get("refused")
                ]
            break
        except (OSError, TimeoutError):
            if attempt == 2:
                return dict(r, quality="absent")
            time.sleep(1 + attempt)
    billed.sort()
    if (
        len(billed) != r["calls"]
        or len(billed) < 20
        or any(
            n != i or code != 200 or type(a) != int or type(b) != int or min(a, b) < 0
            for i, (n, code, a, b) in enumerate(billed, 1)
        )
        or sum(t[2] for t in billed) != r["inputs"]
        or sum(t[3] for t in billed) != r["output"]
    ):
        return dict(
            r,
            quality="meter",
            missing=tuple(i for i, _, a, b in billed if a is None or b is None),
        )
    r.update(
        valid_rate=r["per_call"],
        early=sum(t[3] for t in billed[:20]),
        early_input=sum(t[2] for t in billed[:20]),
        meter=hashlib.sha256(json.dumps(billed).encode()).hexdigest(),
    )
    prefix = 0
    for step, (_, _, a, b) in zip(agents, billed):
        m = step.get("metrics") or {}
        if m.get("prompt_tokens") != a or m.get("completion_tokens") != b:
            break
        prefix += 1
    r.update(aligned=prefix, full=(prefix == len(agents) == len(billed)))
    if prefix < 20:
        return dict(r, quality="prefix")
    return dict(
        r,
        quality="ok",
        early_actions=sum(actions[:20]),
        early_groups=sum(x > 1 for x in actions[:20]),
        early_turns=sum(bool(x) for x in actions[:20]),
    )


def load(archive):
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(measure, panel.sources(archive)))
    require(len(rows) == 66 and len({r["sha256"] for r in rows}) == 66, "cohort")
    return rows


def n(x):
    return f"{x:.1f}".replace(".", ",")


def contrast(rows, key):
    """Within-task means, then average the pairs with equal task weight."""
    pairs = []
    for slot in sorted({r["slot"] for r in rows}):
        g = [r for r in rows if r["slot"] == slot]
        if len(g) != 3 or {r["passed"] for r in g} != {0, 1}:
            continue
        if any(key not in r for r in g):
            continue
        pairs.append(tuple(mean(x[key] for x in g if x["passed"] == v) for v in (1, 0)))
    if not pairs:
        return "—"
    a, b = map(mean, zip(*pairs))
    return f"{len(pairs)} | {n(a)} | {n(b)} | {n(a - b)} | {sum(x > y for x, y in pairs)}/{len(pairs)}"


def report(rows):
    for r in rows:
        require(
            0 < r["first_edit"] <= r["turns"] and 0 < r["first_suite"] <= r["turns"],
            "unobserved event",
        )
        r["delay"] = r["first_suite"] - r["first_edit"]
        r["batch"] = 100 * r["groups"] / r["turns"]
    require(
        {(x["slot"], x["attempt"]): x["missing"] for x in rows if "missing" in x}
        == {(7, 2): (19,), (18, 3): (9, 11)},
        "meter coverage",
    )
    print("# DeepSWE 1.1 · Les vingt premiers appels sur le Hub\n")
    print(
        "Qwen4-35B-A3B-FP8, effort élevé. Onze tâches, trois tentatives par tâche et par harnais. Les 66 verdicts portent sur 11/108 tâches. Les tentatives supplémentaires renseignent sur la variabilité au sein de chaque tâche.\n"
    )
    print("## Alignement et couverture\n")
    print(
        "| Harnais | Succès | Compteurs validés | 20 appels alignés | Essai entier aligné | Test avant édition |"
    )
    print("|---|---:|---:|---:|---:|---:|")
    for h in panel.HARNESSES:
        g = [r for r in rows if r["harness"] == h]
        v = [
            sum(r["passed"] for r in g),
            sum("early" in r for r in g),
            sum("early_groups" in r for r in g),
            sum(r.get("full", False) for r in g),
            sum(r["delay"] < 0 for r in g),
        ]
        print("| " + h + " | " + " | ".join(f"{i}/{len(g)}" for i in v) + " |")
    print(
        "\nChaque compteur public doit retrouver le nombre d’appels, les entrées et les sorties archivés. Les groupes et actions des vingt premiers appels sont retenus seulement si les compteurs d’entrée et de sortie concordent entre le compteur du Hub et les étapes agent ATIF à chacune des vingt positions. Un tiret indique une valeur non établie. Aucune valeur n’est imputée.\n"
    )
    print("## Même ensemble de tâches et mêmes vingt appels\n")
    common = [
        s
        for s in sorted({r["slot"] for r in rows})
        if sum(r["slot"] == s and r["quality"] == "ok" for r in rows) == 6
    ]
    print(
        "Les créneaux "
        + ", ".join(map(str, common))
        + " ont trois alignements complets par harnais sur les vingt premiers appels. Les colonnes donnent les moyennes sur ces essais. Les rangs sont mesurés en tours avec outils sur l’essai entier.\n"
    )
    print(
        "| Harnais | Essais | Sortie sur 20 appels | Actions sur 20 | Groupes sur 20 | 1re édition | 1er test |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|")
    for h in panel.HARNESSES:
        g = [r for r in rows if r["harness"] == h and r["slot"] in common]
        print(
            "| "
            + h
            + f" | {len(g)} | "
            + " | ".join(
                n(mean(r[k] for r in g))
                for k in (
                    "early",
                    "early_actions",
                    "early_groups",
                    "first_edit",
                    "first_suite",
                )
            )
            + " |"
        )
    print()
    print("## kgateway (14) et FastAPI (15)\n")
    print(
        "Les jetons, tours avec outils, groupes de plusieurs actions et actions concernent les vingt premiers appels. Les deux derniers rangs sont sur l’ensemble de la tentative en tours avec outils.\n"
    )
    print(
        "| Tâche · harnais · essai | Résolu | Entrée | Sortie | Tours | Groupes | Actions | 1re édition | 1er test |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in rows:
        if r["slot"] in (14, 15):
            values = [
                r.get(k, "—")
                for k in (
                    "early_input",
                    "early",
                    "early_turns",
                    "early_groups",
                    "early_actions",
                    "first_edit",
                    "first_suite",
                )
            ]
            print(
                f"| {r['slot']} · {r['harness']} · {r['attempt']} | {'oui' if r['passed'] else 'non'} | "
                + " | ".join(map(str, values))
                + " |"
            )
    print("\n## Tâches à verdicts mixtes\n")
    print(
        "Pour une tâche et un harnais, on calcule séparément la moyenne des réussites et celle des échecs. Chaque tâche a le même poids. Pour chaque mesure, seuls les triplets complets sont retenus. La dernière colonne compte les tâches où la valeur est strictement supérieure en cas de succès.\n"
    )
    print(
        "| Harnais · mesure | Tâches | Succès | Échec | Écart | Plus grand en cas de succès |"
    )
    print("|---|---:|---:|---:|---:|---:|")
    for h in panel.HARNESSES:
        g = [r for r in rows if r["harness"] == h]
        for k, title in (
            ("early", "Jetons de sortie, 20 appels"),
            ("early_actions", "Actions, 20 appels"),
            ("early_groups", "Groupes, 20 appels"),
            ("calls", "Appels totaux"),
            ("per_call", "Jetons de sortie par appel"),
            ("valid_rate", "Même rapport, compteurs complets"),
            ("batch", "Tours groupés (%)"),
            ("first_edit", "Tour de première édition"),
            ("first_suite", "Tour de premier test"),
            ("delay", "Test moins édition (tours)"),
        ):
            print(f"| {h} · {title} | {contrast(g, k)} |")
    print(
        "\nLa sortie par appel est le rapport entre les jetons de sortie enregistrés et les appels comptés pour un essai entier. Ce rapport reste sensible aux jetons non déclarés. Le premier test désigne une commande reconnue hors tour d’édition, et l’édition une écriture possible. Un groupe peut comprendre des actions sans effet ou non exécutées.\n"
    )
    print("## Variabilité entre les trois tentatives d’une même tâche\n")
    print(
        "Pour chaque tâche, on soustrait le minimum du maximum, puis on prend la médiane de ces amplitudes. L’effectif indique les tâches où les trois mesures existent.\n"
    )
    print("| Harnais | Mesure | Tâches | Amplitude médiane |")
    print("|---|---|---:|---:|")
    for h in panel.HARNESSES:
        g = [r for r in rows if r["harness"] == h]
        for k, title in (
            ("early", "Sortie sur 20 appels"),
            ("early_actions", "Actions sur 20 appels"),
            ("calls", "Appels totaux"),
            ("per_call", "Sortie enregistrée par appel"),
        ):
            groups = [
                [r[k] for r in g if r["slot"] == s and k in r]
                for s in sorted({r["slot"] for r in g})
            ]
            ranges = [max(x) - min(x) for x in groups if len(x) == 3]
            print(f"| {h} | {title} | {len(ranges)} | {n(median(ranges))} |")
    print(
        "\nLes deux essais OpenHands exclus des totaux initiaux manquent de compteurs à l’appel 19 (créneau 7, essai 2) et aux appels 9 et 11 (créneau 18, essai 3). L’essai 1 du créneau 18 conserve ses jetons mais perd l’alignement des actions après le 15ᵉ appel. Les groupes de tâches mixtes peuvent différer par harnais et mesure. Les différences sont calculées avant arrondi. Ces comparaisons descriptives ne démontrent aucun effet causal.\n"
    )
    print(
        "**Les trois essais sur FastAPI montrent deux évolutions opposées.** La tentative perdante de mini consomme moins de jetons sur vingt appels que chacune de ses réussites. Chez OpenHands, elle en consomme davantage que les deux réussites. Sur l’ensemble des tâches mixtes admissibles, la sortie initiale moyenne est plus élevée dans les réussites pour seulement la moitié des tâches de chaque harnais.\n"
    )
    print("## Reproduction\n")
    print(
        "Depuis `bench/campaign`, exécuter `PYTHONPATH=..:. python -BP -m ovh159.publicmetrics`. L’option `--archive` accepte une copie locale du fichier vérifié par son empreinte SHA-256. Il interroge seulement les données publiques existantes et ne lance aucun agent. Les entrées utilisées sont [les agrégats du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz), les compteurs par appel du Hub et les catégories de [public_replay](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/public_replay.py). Les empreintes vérifient les 66 fichiers ATIF et la projection numérique des compteurs. Aucun texte des conversations ni argument d’outil ne figure dans les mesures."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, default=None)
    args = parser.parse_args()
    rows = load(args.archive)
    require(
        hashlib.sha256("".join(i.get("meter", "?") for i in rows).encode()).hexdigest()
        == "07b1439ca8f10342f88614c0032f4e3183f36c8fa40047e3bb335f46af7078a8",
        "meter projection mismatch",
    )
    report(rows)

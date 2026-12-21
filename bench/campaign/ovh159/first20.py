"""First 20 public Hub calls on FastAPI, slot 15. No inference or grading.

Check the digests of public ATIF and meter files in memory.
No raw content, tool arguments, reasoning, code or test results are emitted.
Default: verify the local CSV, print the short French Markdown report.
--refresh: use existing Bird campaign sources and classifier, emit CSV instead.
"""

import argparse
import csv
import hashlib
import io
import json
import sys
import time
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
CSV = HERE / "first20.csv"
PIN = "32bcc1face87972f99714a18990a46c6d416b25c473e4fbd357d896a19ff92dd"
# File digests (meter, ATIF), total calls, verdict, first 20 output and reasoning.
TRIALS = {
    ("mini-swe-agent", 1): (
        "f180655f7838a1efaa055bea4a93c205f07c6a39f419f0022fac92b88f474638",
        "65407541f6f6d28f7b30b90b522087e0523c8e9d15af12deb3dc2d8724818d2c",
        49,
        1,
        22148,
        15107,
    ),
    ("mini-swe-agent", 2): (
        "9a8ffa5d6b50ccc14e5f32506003478d0aab2a39700bcc4d55f3b845334f6ca0",
        "9f54047db91e8c9bba477043cd42f88f075b62ddd4ac155fab0a31c1ffe834a3",
        56,
        0,
        15436,
        11186,
    ),
    ("mini-swe-agent", 3): (
        "3e2d963480a3ed09b3db7fa0a336c1da8179a6b11105ea62b752f44dcd3c7009",
        "0bfd69bb66b11e7becc0bf3486808f70db656ad1859499dbe078a9bf6fe6450e",
        64,
        1,
        34340,
        26340,
    ),
    ("openhands-sdk", 1): (
        "017d3f55879d02d871796e4fdcd87c5ea0523e77a3c3034614b8f25ce6afac62",
        "8899b9222ab332ccd69e5f6e4ec9271318b4b75e964b70c6032043959814adb7",
        70,
        1,
        24321,
        21983,
    ),
    ("openhands-sdk", 2): (
        "6d9007f7bc8ef7708135497b53d578322417064932b8da916bc64ac17357b234",
        "776474bc976abc4a60d84a8308dbcd445aab2633878af25d7dce268345015e31",
        94,
        1,
        13740,
        12495,
    ),
    ("openhands-sdk", 3): (
        "c2dd03f32bb44dd3be13779dfacdde5318368000da318eb8dd1fb89c59e3820b",
        "a8258ee23147b8ace0c97b9f200238533c33a4f94b5ba53c3840cd83fa8c02b0",
        35,
        0,
        26013,
        17220,
    ),
}
TOOLS = {"bash", "terminal", "file_editor", "task_tracker"}
MARKERS = {
    "view",
    "review",
    "suite",
    "edit",
    "plan",
    "script",
    "example",
    "assert",
    "test_edit",
    "filtered",
    "commit",
    "stage",
    "finish",
}
FIELDS = (
    "harness",
    "attempt",
    "call",
    "input",
    "output",
    "reasoning",
    "other_output",
    "message_chars",
    "args_json_chars",
    "actions",
    "group",
    "tools",
    "markers",
)


def need(test):
    if not test:
        raise ValueError("unexpected public projection")


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def fetch(read, pin):
    for attempt in range(3):
        try:
            blob = read()
            need(sha(blob) == pin)
            return blob
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def project(pair):
    from ovh159 import public_replay as panel

    r, source = pair
    kind, attempt = r["harness"], r["attempt"]
    meter_pin, atif_pin, calls, verdict, output, reasoning = TRIALS[kind, attempt]
    need(r["slot"] == 15 and r["sha256"] == atif_pin and r["calls"] == calls)
    need(r["passed"] == verdict and source["provider"] == "hf-endpoint")
    need(source["task"] == "fastapi-deprecation-response-headers")
    # fetch validates the trial path before any use below.
    raw = fetch(lambda: panel.events121.a.fetch(source), atif_pin)
    steps = [x for x in json.loads(raw)["steps"] if x.get("source") == "agent"]
    del raw
    sizes = [len(s.get("tool_calls") or []) for s in steps]
    need(sum(sizes) == r["actions"] and sum(bool(k) for k in sizes) == r["turns"])
    need(
        sum(k > 1 for k in sizes) == r["groups"]
        and len(sizes) >= 20
        and all(sizes[:20])
    )

    def meter_bytes():
        url = panel.frozen_hub.BASE + source["trial_path"] + "agent/hlb-meter.jsonl"
        with urllib.request.urlopen(url, timeout=30) as f:
            return f.read(2_000_000)

    lines = fetch(meter_bytes, meter_pin).splitlines()
    billed = []
    for line in lines:
        item = json.loads(line)
        if item.get("method") == "POST" and not item.get("refused"):
            billed.append(
                tuple(
                    item[k] for k in ("call", "status", "input", "output", "reasoning")
                )
            )
    need(len(billed) == calls)
    for i, (n, status, a, b, q) in enumerate(sorted(billed), 1):
        need(n == i and status == 200 and type(a) is type(b) is int and min(a, b) >= 0)
    need(sum(t[2] for t in billed) == int(source["input_tokens"]))
    need(sum(t[3] for t in billed) == int(source["output_tokens"]))

    rows = []
    for step, (i, _, a, b, q) in zip(steps[:20], sorted(billed)[:20], strict=True):
        m = step["metrics"]
        need(type(q) is int and 0 <= q <= b)
        need((a, b) == (m["prompt_tokens"], m["completion_tokens"]))
        if kind == "mini-swe-agent":
            need(m["extra"]["completion_tokens_details"]["reasoning_tokens"] == q)
        tools = step["tool_calls"]
        labels, names, size = [], [], 0
        for tool in tools:
            name = tool["function_name"]
            args = tool["arguments"]
            need(name in TOOLS and type(args) is dict)
            names.append(name)
            size += len(
                json.dumps(
                    args, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                )
            )
            tags = panel.events121.classify(tool)[0]
            need(tags <= MARKERS)
            labels.append("+".join(sorted(tags)) or "other")
        need(isinstance(step["message"], str))
        rows.append(
            (
                kind,
                attempt,
                i,
                a,
                b,
                q,
                b - q,
                len(step["message"]),
                size,
                len(tools),
                int(len(tools) > 1),
                "/".join(names),
                "/".join(labels),
            )
        )
    need(
        sum(row[4] for row in rows) == output
        and sum(row[5] for row in rows) == reasoning
    )
    edits = [row[2] for row in rows if "edit" in row[-1]]
    need((edits or [21])[0] == min(21, r["first_edit"]))
    need(all("suite" not in row[-1] for row in rows) and r["first_suite"] > 20)
    return rows


def refresh(archive):
    from ovh159 import public_replay as panel

    pairs = [p for p in panel.sources(archive) if p[0]["slot"] == 15]
    need([(r["harness"], r["attempt"]) for r, _ in pairs] == list(TRIALS))
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(FIELDS)
    with ThreadPoolExecutor(4) as pool:
        for rows in pool.map(project, pairs):
            writer.writerows(rows)
    return output.getvalue().encode()


def total(rows):
    c = Counter()
    for row in rows:
        for field in FIELDS[3:11]:
            c[field] += int(row[field])
        c["inspection"] += "view" in row["markers"]
        c["edits"] += "edit" in row["markers"]
    return c


def fmt(value):
    return f"{value:,}".replace(",", " ") if type(value) is int else value


def line(*cells):
    return "| " + " | ".join(map(str, map(fmt, cells))) + " |"


def pct(c):
    return f"{100 * c['reasoning'] / c['output']:.1f} %".replace(".", ",")


def report(blob):
    data = list(csv.DictReader(io.StringIO(blob.decode())))
    need(len(data) == 120)
    all_calls = total(data)
    before, after, totals, details = [], [], [], []
    for key in TRIALS:
        h, a = key
        name = ("mini" if h == "mini-swe-agent" else "OpenHands") + f" {a}"
        rows = [r for r in data if r["harness"] == h and int(r["attempt"]) == a]
        need([int(r["call"]) for r in rows] == list(range(1, 21)))
        c = total(rows)
        first = next((i for i, r in enumerate(rows) if "edit" in r["markers"]), 20)
        before.extend(rows[:first])
        after.extend(rows[first:])
        peak = max(rows, key=lambda x: int(x["reasoning"]))
        need(set(peak["markers"].split("/")) == {"view"} and int(peak["call"]) <= first)
        totals.append(
            line(
                name,
                "oui" if TRIALS[key][3] else "non",
                c["input"],
                c["output"],
                c["reasoning"],
                c["other_output"],
                c["message_chars"],
                c["args_json_chars"],
            )
        )
        details.append(
            line(
                name,
                c["actions"],
                c["group"],
                c["inspection"],
                c["edits"],
                first + 1 if first < 20 else "> 20",
                int(peak["call"]),
                int(peak["reasoning"]),
            )
        )

    phases = []
    for label, rows in (("Avant", before), ("Dès le signal", after)):
        s = total(rows)
        phases.append(
            line(
                label,
                len(rows),
                s["inspection"],
                s["group"],
                s["output"],
                s["reasoning"],
                pct(s),
                s["args_json_chars"],
            )
        )

    print("# FastAPI · Les vingt premiers appels des six essais publics du Hub\n")
    print(
        f"**{fmt(all_calls['reasoning'])} des {fmt(all_calls['output'])} jetons de sortie ({pct(all_calls)}) "
        "relèvent du raisonnement selon le compteur du Hub.** Dans chaque essai, le pic de raisonnement "
        "accompagne uniquement des actions classées comme inspection, avant le premier signal d’édition. "
        "Aucun appel ne porte de marqueur de lancement de suite de tests.\n"
    )
    print(
        "DeepSWE 1.1, créneau 15, Qwen4-35B-A3B-FP8 sur le point de terminaison du Hub, effort élevé. "
        "Le verdict concerne l’essai entier. Ces chiffres ne décrivent aucune exécution Pearl.\n"
    )
    print(
        "| Essai | Résolu | Entrée | Sortie | Dont raisonnement | Reste | Message (car.) | Arguments (car.) |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    print(*totals, sep="\n")
    print(
        "\n| Essai | Actions | Groupes | Appels avec inspection | Avec édition | 1re édition | Rang du pic | Jetons du pic |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    print(*details, sep="\n")
    print(
        "\n| Phase | Appels | Avec inspection | Groupes | Sortie | Raisonnement | Part | Arguments (car.) |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    print(*phases, sep="\n")
    print(
        "\nLa seconde phase débute à l’appel portant le premier signal d’édition. Les vingt appels "
        "d’OpenHands 2 restent dans la première phase. Les marqueurs peuvent coexister, sans garantir "
        "l’exécution, la sauvegarde ou le résultat d’une commande. Un groupe réunit plusieurs actions en une réponse.\n"
    )
    print(
        "Le [détail par appel](first20.csv) conserve l’ordre des outils et des catégories, séparés par "
        "`/`. Le signe `+` réunit les catégories d’une même action. `view` indique une inspection, "
        "`edit` une édition possible, `suite` un lancement de tests et `other` l’absence de marqueur. "
        "Les longueurs comptent les caractères Unicode du champ ATIF `message` et la somme des longueurs "
        "des arguments sérialisés en JSON compact. Le reste des jetons de sortie peut inclure le protocole "
        "des outils. Il ne se déduit pas de ces longueurs.\n"
    )
    print(
        "Le [script](first20.py) compare les entrées et sorties de chaque appel aux étapes ATIF. "
        "Il lit le champ numérique `reasoning` du compteur, également vérifié dans les métriques ATIF de mini. "
        "Il contrôle les empreintes des douze fichiers ainsi que les totaux des essais "
        "dans [l’archive publique](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz). "
        "Aucun texte de la trajectoire n’est reproduit.\n"
    )
    print(
        "Vérification locale puis relecture facultative des sources publiques depuis ce dossier. "
        "La variable `BIRD` désigne la racine du dépôt contenant `bench/campaign/ovh159/public_replay.py`.\n"
    )
    print("```sh")
    print("python -BP first20.py")
    print(
        'PYTHONPATH="$BIRD/bench:$BIRD/bench/campaign" python -BP first20.py --refresh'
    )
    print("```")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument(
        "--archive", type=Path, help="Local copy of pinned trials.csv.gz"
    )
    args = parser.parse_args()
    try:
        blob = refresh(args.archive) if args.refresh else CSV.read_bytes()
        need(sha(blob) == PIN)
    except Exception as exc:  # noqa: BLE001 - prevent trace content in parse errors
        # Keep diagnostics independent of the fetched content, even on malformed inputs.
        raise SystemExit("public data check failed: " + type(exc).__name__) from None
    if args.refresh:
        sys.stdout.buffer.write(blob)
    else:
        report(blob)


if __name__ == "__main__":
    main()

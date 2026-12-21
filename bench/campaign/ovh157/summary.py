"""Combine two new Git runs with three pinned references, offline."""

import csv
import hashlib
import io
from pathlib import Path

from ovh155 import summary as previous
from ovh155.summary import metrics as metrics, totals as totals

BASE = Path(__file__).parent
URL = "https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157"
SHA = "fdebdace286be3818bb0ae8cc64a8e57398c3da64d708d55595c882d4144aa2a"
ARMS = ("117", "156", "157", "158", "mini")
NEW = ("157", "158")
LABELS = {h: ("mini*" if h == "mini" else "H" + h) for h in ARMS}
TASKS = tuple(previous.PROFILES["git8"][0])
ROUTES = {"slice", "reproduce", "check", "review"}


def _receipt(row):
    graded = row["verdict"] in ("pass", "fail")
    if not row["stop"].strip() or (not graded and row["verdict"] != "ungraded"):
        raise ValueError("Missing verdict or stopping condition")
    if not graded:
        if row["stop"] != "interrupted" or any(row[k] for k in previous.GIT):
            raise ValueError("Unverified trial with submission evidence")
        return
    if row["stop"] == "interrupted" or any(
        row[k] not in ("0", "1") for k in previous.GIT
    ):
        raise ValueError("Incomplete Git verdict")
    if row["delivery_ok"] == "1" and (
        row["clean"] != "1"
        or row["expected_diff"] != "1"
        or row["committed_ok"] != row["workspace_ok"]
    ):
        raise ValueError("Inconsistent delivery")
    if (row["verdict"] == "pass") != (row["delivery_ok"] == row["committed_ok"] == "1"):
        raise ValueError("Verdict inconsistent with graded commit")


def verify(rows):
    """Require one receipt per task and new arm, including ungraded attempts."""
    data = {
        key: row
        for key, row in previous.frozen().items()
        if key[0] == "git8" and key[2] in ARMS and key[2] not in NEW
    }
    expected = {("git8", task, h, 1) for task in TASKS for h in NEW}
    schema = data["git8", TASKS[0], "117", 1].keys()
    for row in rows:
        if row.keys() != schema or not all(isinstance(v, str) for v in row.values()):
            raise ValueError("Unexpected receipt schema")
        key = previous.identity(row)
        if key not in expected or key in data or row["attempt"] != "1":
            raise ValueError("Unexpected or repeated trial")
        if row["fixture_sha"] != data["git8", row["task"], "117", 1]["fixture_sha"]:
            raise ValueError("Exercise changed since the baseline")
        _receipt(row)
        calls = int(row["calls_metered"])
        if (
            not 1 <= calls <= 32
            or any(int(row[k]) < 1 for k in previous.METER)
            or not 0 <= int(row["length_finishes"]) <= calls
            or row["repair_second"] not in ("0", "1")
            or not int(row["repair_second"]) <= int(row["repair_total"]) <= calls
        ):
            raise ValueError("Invalid Git 8K meter")
        if set(row["route"].split()) - ROUTES:
            raise ValueError("Unknown routing mark")
        data[key] = row
    if not expected.issubset(data):
        raise ValueError("Missing receipt")
    return data


def frozen():
    raw = (BASE / "trials.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected trials.csv digest")
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if not rows.fieldnames or len(set(rows.fieldnames)) != len(rows.fieldnames):
        raise ValueError("Invalid header")
    return verify(rows)


def compare(data, arms=ARMS):
    """Restrict even the cost denominator to tasks with all requested verdicts."""
    if not arms or len(set(arms)) != len(arms) or any(h not in ARMS for h in arms):
        raise ValueError("Invalid comparison")
    matched = {h: [] for h in arms}
    for task in TASKS:
        trial = {h: data["git8", task, h, 1] for h in arms}
        if all(r["verdict"] in ("pass", "fail") for r in trial.values()):
            for h, row in trial.items():
                matched[h].append(row)
    return matched


def brief(en):
    shared = compare(frozen())
    if shared["117"]:
        intro = (
            "Accepted deliveries on the same Git tasks, model calls in parentheses."
            if en
            else "Livraisons validées sur les mêmes tâches Git, appels entre parenthèses."
        )
        entries = []
        for h, rows in shared.items():
            wins, n, calls, _ = totals(rows)
            entries.append(f"{LABELS[h]} {wins}/{n} ({calls})")
        result = " · ".join(entries) + ". "
    else:
        intro = "No shared verdicts." if en else "Aucun verdict commun."
        result = ""
    note = (
        "* Adapted mini-swe-agent. Outside Harness Hub. Costs and exclusions"
        if en
        else "* mini-swe-agent adapté. Hors Harness Hub. Coûts et exclusions"
    )
    return f"**DeepSeek V4.1 Flash · OVH.** {intro} {result}[{note}]({URL})."


def chart(data):
    """French inline SVG. All visual encodings also have an adjacent numeric value."""
    shared = compare(data)
    n = len(shared["117"])
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" lang="fr" viewBox="0 0 960 456" role="img" aria-labelledby="title desc">',
        '<title id="title">Livraisons Git acceptées, appels et coût d’inférence estimé</title>',
        f'<desc id="desc">{n} tâches sur {len(TASKS)} avec verdict indépendant pour les cinq agents. Les appels et coûts sont cumulés sur les mêmes tâches.</desc>',
        '<rect width="960" height="456" rx="14" fill="#f6f8fb"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#16273e" font-size="16">',
        '<text x="28" y="38" font-size="23" font-weight="bold">Pilote Git · DeepSeek V4.1 Flash sur OVH</text>',
        f'<text x="28" y="66" fill="#455b70">{n}/{len(TASKS)} tâches avec verdict commun aux cinq agents · 8 192 jetons de sortie</text>',
        '<g font-size="14" font-weight="bold" fill="#405570">',
        '<text x="28" y="108">Agent</text><text x="162" y="108">Livraisons validées</text>',
        '<text x="500" y="108">Appels au modèle</text>',
        '<text x="930" y="108" text-anchor="end">Coût estimé (USD)</text></g>',
    ]
    if n:
        scores = {h: totals(rs) for h, rs in shared.items()}
        peak = max(values[2] for values in scores.values())
        for i, (arm, (wins, _, calls, usd)) in enumerate(scores.items()):
            y = 143 + 52 * i
            price = f"{usd:.5f}".replace(".", ",")
            svg += [
                f'<path d="M28 {y - 23}H930" stroke="#dce3eb"/>',
                f'<text x="28" y="{y + 6}" font-weight="bold">{LABELS[arm]}</text>',
                f'<rect x="162" y="{y - 7}" width="220" height="14" rx="4" fill="#dfe7ed"/>',
                f'<rect x="162" y="{y - 7}" width="{220 * wins / n:.2f}" height="14" rx="4" fill="#007963"/>',
                f'<text x="400" y="{y + 6}" font-weight="bold">{wins}/{n}</text>',
                f'<rect x="500" y="{y - 5}" width="{168 * calls / peak:.2f}" height="10" rx="3" fill="#4169ac"/>',
                f'<text x="720" y="{y + 6}" text-anchor="end">{calls}</text>',
                f'<text x="930" y="{y + 6}" text-anchor="end">{price}</text>',
            ]
    else:
        svg.append(
            '<text x="28" y="186">Aucune tâche avec cinq verdicts. Comparaison indisponible.</text>'
        )
    svg += [
        '<path d="M28 382H930" stroke="#cad6e3"/>',
        '<g font-size="14" fill="#405570">',
        '<text x="28" y="409">Appels et coûts cumulés sur les tâches communes, hors hébergement.</text>',
        '<text x="28" y="433">* mini-swe-agent adapté. Étude interne, hors classement Harness Hub.</text>',
        "</g></g></svg>",
    ]
    return "\n".join(svg) + "\n"

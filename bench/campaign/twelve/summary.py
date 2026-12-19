"""Recompute the local Qwen panel from frozen trial counts. Standard library only.

Only the original six tasks enter the #32 vs #33 comparison. The additional six
and full twelve are separate summaries of #33, never extrapolations to DeepSWE.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import itertools
import math
import re
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
BASE = "b0ee08e9c5512cc4eec416768a1f039185e6b1dd"
BASE_SHA256 = "faee452e109c791cafba113d4ef35cf0987dc6ef0b43315c6c5a8ce1a8c0de8e"
CANDIDATE = "ee06ffbb417cff99d2733343320ca8416999f2d4"
TASKS = (
    "cancel-async-tasks", "constraints-scheduling", "sparql-university",
    "sqlite-db-truncate", "regex-log", "log-summary-date-ranges",
    "raman-fitting", "merge-diff-arc-agi-task", "regex-chess",
    "overfull-hbox", "largest-eigenval", "polyglot-c-py",
)
NAMES = (
    "Annulation asynchrone", "Planning sous contraintes", "Requête SPARQL",
    "Base SQLite tronquée", "Filtrage de journaux", "Synthèse par date",
    "Ajustement de spectres", "Fusion de modifications", "Échecs et expressions régulières",
    "Composition LaTeX", "Valeur propre maximale", "Programme C et Python",
)
LIMITS = dict.fromkeys(TASKS, 900)
LIMITS.update({"constraints-scheduling": 1200, "regex-chess": 3600, "overfull-hbox": 750})
COMMON, ADDED = TASKS[:6], TASKS[6:]
FIELDS = ["task", "attempt", "candidate", "model", "effort", "protocol", "verdict", "stop", "calls", "prompt_tokens", "output_tokens", "usd_with_reserves", "seconds", "snapshot_sha256"]


def baseline_path():
    return HERE.parent / "six_tasks" / "trials.csv"


def read(path):
    with path.open(encoding="utf-8", newline="") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected columns")
        return list(reader)


def check(rows, tasks, revision):
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Missing frozen revision")
    want = {(t, str(n)) for t in tasks for n in (1, 2, 3)}
    if len(rows) != len(want) or {(r["task"], r["attempt"]) for r in rows} != want:
        raise ValueError("Require one record for each of the three attempts at every task")
    total = Decimal(0)
    for r in rows:
        if set(r) != set(FIELDS) or not all(isinstance(s, str) and s for s in r.values()):
            raise ValueError("Incomplete or oversized row")
        if (r["candidate"], r["model"], r["effort"], r["protocol"]) != (
            revision, "Qwen4-35B-A3B", "high", "local-task-clock-fp8-reported"
        ):
            raise ValueError("Mixed version, model, effort or protocol")
        if r["verdict"] not in {"pass", "fail"} or not re.fullmatch("[a-f0-9]{64}", r["snapshot_sha256"]):
            raise ValueError("A graded snapshot is required")
        if any(not re.fullmatch(r"[1-9][0-9]{0,14}", r[k]) for k in ("calls", "prompt_tokens", "output_tokens")):
            raise ValueError("Incomplete usage")
        if int(r["prompt_tokens"]) > 1048576 * int(r["calls"]) or int(r["output_tokens"]) > 393216 * int(r["calls"]):
            raise ValueError("Token count exceeds model limits")
        if not re.fullmatch(r"0\.[0-9]{1,9}", r["usd_with_reserves"]):
            raise ValueError("Invalid USD value")
        cost = Decimal(r["usd_with_reserves"])
        if not 0 < cost <= Decimal("0.212"):
            raise ValueError("Missing cost or trial cap exceeded")
        total += cost
        limit, elapsed = LIMITS[r["task"]], float(r["seconds"])
        if r["stop"] == "local_deadline":
            # Signal handling may add a fraction of a second. Never award a late solve.
            if r["verdict"] != "fail" or not limit <= elapsed < limit + 1:
                raise ValueError("Check snapshot at deadline")
        elif r["stop"] == "budget":
            if r["verdict"] != "fail" or not 0 < elapsed <= limit:
                raise ValueError("Check snapshot at budget stop")
        elif r["stop"] not in {"answer", "stuck", "no_progress", "empty_output", "timeout"} or not 0 < elapsed <= limit:
            raise ValueError("Unreviewed stop or trial outside its time limit")
    if total > Decimal("1.30"):
        raise ValueError("Batch cap exceeded")


def group(rows, tasks, version, panel):
    entries = [r for r in rows if r["task"] in tasks]
    wins = [sum(r["verdict"] == "pass" for r in entries if r["task"] == t) for t in tasks]
    n, passed = len(entries), sum(wins)
    cost = sum(Decimal(r["usd_with_reserves"]) for r in entries)
    seconds = sum(Decimal(r["seconds"]) for r in entries)
    calls, prompt, output = (sum(int(r[k]) for r in entries) for k in ("calls", "prompt_tokens", "output_tokens"))
    return {
        "version": version, "panel": panel, "tasks": len(tasks), "trials": n, "passes": passed,
        "pass_pct": f"{100 * passed / n:.4f}", "all_three": wins.count(3), "any_pass": len(tasks)-wins.count(0),
        "deadlines": sum(r["stop"] == "local_deadline" for r in entries),
        "budget_stops": sum(r["stop"] == "budget" for r in entries),
        "usd": f"{cost:.9f}", "usd_per_trial": f"{cost/n:.9f}", "usd_per_pass": f"{cost/passed:.9f}" if passed else "",
        "seconds_per_trial": f"{seconds/n:.3f}", "calls": calls, "calls_per_trial": f"{calls/n:.3f}",
        "prompt_tokens": prompt, "output_tokens": output, "tokens": prompt+output, "tokens_per_trial": f"{(prompt+output)/n:.3f}",
        "local_70_30": "",
    }


def compare(old, new):
    # This two-version index is only defined on the same six tasks, with three attempts each.
    a, b = group(old, COMMON, 32, "common"), group(new, COMMON, 33, "common")
    top, cheap = max(a["passes"], b["passes"]), min(Decimal(a["usd"]), Decimal(b["usd"]))
    for point in (a, b):
        if top:
            index = Decimal(70) * point["passes"] / top + Decimal(30) * cheap / Decimal(point["usd"])
            point["local_70_30"] = f"{index:.4f}"
    return a, b, group(new, ADDED, 33, "added"), group(new, TASKS, 33, "all")


def effects(old, new):
    """Exact percentile interval on six paired task blocks, retaining all three runs.

    No random seed. Enumerate the 46,656 ordered resamples, including duplicates.
    This describes variability across selected tasks, not task selection or model noise.
    """
    def subtotal(rows, task, field):
        block = [r for r in rows if r["task"] == task]
        if field == "passes":
            return sum(r["verdict"] == "pass" for r in block)
        if field == "tokens":
            return sum(int(r["prompt_tokens"]) + int(r["output_tokens"]) for r in block)
        return sum(Decimal(r[field]) for r in block)

    result = []
    draws = list(itertools.product(range(6), repeat=6))
    for field, unit in (("passes", "percentage_points"), ("usd_with_reserves", "USD_per_trial"),
                        ("seconds", "seconds_per_trial"), ("calls", "calls_per_trial"),
                        ("tokens", "tokens_per_trial")):
        deltas = [float(subtotal(new, t, field) - subtotal(old, t, field)) for t in COMMON]
        factor = (100 if field == "passes" else 1) / 18
        values = sorted(math.fsum(deltas[t] for t in draw) * factor for draw in draws)
        low = values[math.ceil(0.025 * len(values)) - 1]
        high = values[math.ceil(0.975 * len(values)) - 1]
        result.append({"unit": unit, "delta": f"{math.fsum(deltas)*factor:.9f}",
                           "p025": f"{low:.9f}", "p975": f"{high:.9f}", "paired_task_draws": len(values)})
    return result


def table(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def plot(old, new, metrics, intervals):
    a, b, added, total = metrics
    navy, blue, teal, gray, thin = "#132D45", "#345BA3", "#006A59", "#456076", "#CEDBE6"

    def fr(x, precision=1, signed=False):
        val = float(x)
        return ("+" if signed and val > 0 else "") + format(val, f".{precision}f").replace(".", ",").replace("-", "−")

    def dollars(d):
        return fr(d["usd_per_pass"], 5) if d["passes"] else "—"

    desc = (f"Sur les six tâches communes, Bird passe de {a['passes']} à {b['passes']} réussites sur 18. "
            f"Le coût par réussite passe de {dollars(a)} à {dollars(b)} USD. "
            f"La série 33 réussit {added['passes']} essais sur les 18 ajoutés, soit {total['passes']} sur 36 au total.")
    svg = [
        ('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="676" viewBox="0 0 960 676" '
        'role="img" aria-labelledby="title description">'),
        '<title id="title">Bird sur Terminal-Bench 2.1 · Qwen4-35B-A3B</title>',
        f'<desc id="description">{escape(desc)}</desc>',
        '<g font-family="DejaVu Sans, sans-serif">',
    ]

    def rect(x, y, w, h, color, radius=0):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>')

    def label(x, y, value, size=15, color=navy, bold=False, align="start"):
        weight = "bold" if bold else "normal"
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                   f'text-anchor="{align}">{escape(str(value))}</text>')

    def dots(rows, task, x, y, color):
        scored = sorted((r for r in rows if r["task"] == task), key=lambda r: int(r["attempt"]))
        for i, row in enumerate(scored):
            dx = x + 23*i
            if row["verdict"] == "pass":
                rect(dx, y-14, 19, 18, color, 4)
            else:
                rect(dx, y-14, 19, 18, "#E4EBF3", 4)
                label(dx+9.5, y, "×", 15, navy, True, "middle")

    rect(0, 0, 960, 676, "#F2F6FA", 18)
    label(30, 39, "Terminal-Bench 2.1", 25, navy, True)
    label(930, 37, "Qwen4-35B-A3B   /   Effort élevé", 16, gray, False, "end")
    label(30, 69, "Six tâches communes aux séries 32 et 33, trois essais par tâche", 16, gray)
    rect(18, 88, 924, 188, "#FFFFFF", 14)
    for x, name in ((35, "Série"), (116, "Essais réussis"), (681, "USD par réussite"), (805, "Appels"), (920, "s / essai")):
        label(x, 117, name, 14, gray, True, "start" if x < 200 else "end")
    for d, y, color in ((a, 157, blue), (b, 201, teal)):
        label(35, y, f"#{d['version']}", 18, color, True)
        rect(116, y-16, 236, 18, "#E4EBF3", 5)
        if d["passes"]:
            rect(116, y-16, round(236*d["passes"]/18, 2), 18, color, 5)
        label(369, y, f"{d['passes']}/18", 17, color, True)
        label(524, y, fr(d["pass_pct"])+" %", 16, navy, False, "end")
        label(681, y, dollars(d), 17, navy, False, "end")
        label(805, y, d["calls"], 17, navy, False, "end")
        label(920, y, fr(d["seconds_per_trial"]), 17, navy, False, "end")
    rect(35, 223, 885, 1, thin)
    gap = intervals[0]
    label(35, 254, f"Écart de réussite  {fr(gap['delta'], signed=True)} points", 16, navy, True)
    label(920, 254, f"Intervalle descriptif à 95 %   {fr(gap['p025'])} à {fr(gap['p975'])} points", 15, gray, False, "end")
    rect(18, 290, 455, 266, "#FFFFFF", 14)
    rect(487, 290, 455, 266, "#FFFFFF", 14)
    label(35, 324, "Six tâches communes", 17, navy, True)
    label(303, 324, "#32", 15, blue, True, "middle")
    label(418, 324, "#33", 15, teal, True, "middle")
    label(505, 324, "Six tâches ajoutées", 17, navy, True)
    label(888, 324, "#33", 15, teal, True, "middle")
    for i, y in enumerate(range(363, 550, 34)):
        label(35, y, NAMES[i], 15)
        dots(old, TASKS[i], 271, y, blue)
        dots(new, TASKS[i], 386, y, teal)
        label(505, y, NAMES[i+6], 15)
        dots(new, TASKS[i+6], 856, y, teal)
    label(30, 580, "Une case par essai, dans l’ordre des tentatives. Une croix indique un échec.", 14, gray)
    rect(18, 597, 924, 61, navy, 11)
    label(35, 634, f"Série 33   ·   {added['passes']}/18 sur les ajouts   ·   {total['passes']}/36 au total", 17, "#FFFFFF", True)
    label(923, 634, "Mesures locales sans classement officiel", 14, "#DDEAF6", False, "end")
    return "\n".join([*svg, "</g></svg>", ""])


def results(old, new):
    check(old, COMMON, BASE)
    check(new, TASKS, CANDIDATE)
    if CANDIDATE == BASE:
        raise ValueError("Require distinct revisions")
    metrics = compare(old, new)
    intervals = effects(old, new)
    details = [group(rows, (t,), version, t) for rows, version, tasks in (
        (old, 32, COMMON), (new, 33, TASKS)
    ) for t in tasks]
    return {
        "metrics.csv": table(metrics),
        "by_task.csv": table(details),
        "differences.csv": table(intervals),
        "progress.svg": plot(old, new, metrics, intervals),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, default=baseline_path())
    parser.add_argument("--check", action="store_true", help="Compare the published files without writing")
    args = parser.parse_args()
    if hashlib.sha256(args.previous.read_bytes()).hexdigest() != BASE_SHA256:
        raise ValueError("The published series 32 baseline changed")
    output = results(read(args.previous), read(HERE / "trials.csv"))
    for name, body in output.items():
        dest = HERE / name
        if args.check:
            if body.encode() != dest.read_bytes():
                raise ValueError(f"{name} needs regeneration")
        else:
            dest.write_text(body, encoding="utf-8", newline="\n")
    print(output["metrics.csv"], output["differences.csv"], sep="")


if __name__ == "__main__":
    main()

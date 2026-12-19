"""Summarize six tasks while keeping the four-task comparison separate."""
import math
import re
import statistics
from pathlib import Path

from evolution import read
from repetitions import interval, relative, summarize

HERE = Path(__file__).resolve().parent
TASKS = ("cancel-async-tasks", "constraints-scheduling", "sparql-university",
         "sqlite-db-truncate", "regex-log", "log-summary-date-ranges")
CANDIDATE = "b0ee08e9c5512cc4eec416768a1f039185e6b1dd"


def check(rows):
    expected = {(task, str(i)) for task in TASKS for i in range(1, 4)}
    if len(rows) != len(expected) or {(r["task"], r["attempt"]) for r in rows} != expected:
        raise ValueError("Require one scored trial per task and attempt")
    for r in rows:
        if (r["model"], r["effort"], r["protocol"], r["candidate"]) != (
            "Qwen4-35B-A3B", "high", "local-task-clock-fp8-reported", CANDIDATE
        ):
            raise ValueError("Unexpected configuration")
        if r["verdict"] not in ("pass", "fail") or not re.fullmatch("[a-f0-9]{64}", r["snapshot_sha256"]):
            raise ValueError("Expected a graded snapshot")
        limit = 1200 if r["task"] == "constraints-scheduling" else 900
        if r["stop"] == "local_deadline":
            # The stop signal and unwinding take time. Count the attempt and all its costs.
            # A late snapshot can never contribute a win here.
            if r["verdict"] != "fail" or not limit <= float(r["seconds"]) < limit + 1:
                raise ValueError("Audit deadline and snapshot")
        elif r["stop"] != "answer" or not 0 < float(r["seconds"]) <= limit:
            raise ValueError("Audit termination before comparing results")
        if not 0 < float(r["usd_with_reserves"]) <= 0.212:
            raise ValueError("Missing or invalid cost")
        if any(int(r[k]) <= 0 for k in ("calls", "prompt_tokens", "output_tokens")):
            raise ValueError("Missing or invalid metering")
    if math.fsum(float(r["usd_with_reserves"]) for r in rows) > 1.30:
        raise ValueError("Batch ceiling exceeded")


def group(rows, tasks):
    sub = [r for r in rows if r["task"] in tasks]
    wins = [sum(r["verdict"] == "pass" for r in sub if r["task"] == t) for t in tasks]
    return {"n": len(sub), "wins": sum(wins), "task": wins, "all": wins.count(3), "any": len(tasks)-wins.count(0),
                "calls": sum(int(r["calls"]) for r in sub), "cost": math.fsum(float(r["usd_with_reserves"]) for r in sub),
                "seconds": statistics.mean(float(r["seconds"]) for r in sub),
                "tokens": sum(int(r["prompt_tokens"])+int(r["output_tokens"]) for r in sub)}


def results():
    a, b = [summarize(read(f"three{i}.csv"), read(f"paired{i}.csv")) for i in (26, 27)]
    rows = read("six_tasks/trials.csv")
    check(rows)
    return a, b, group(rows, TASKS[:4]), group(rows, TASKS[4:]), group(rows, TASKS)


def plot(a, b, c, extra, total):
    desc = (f"Sur les quatre tâches communes, réussites sur 12 par version, {a['wins']}, {b['wins']}, "
            f"{c['wins']}. Deux tâches supplémentaires en série 32, {extra['wins']} sur 6.")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="860" height="492" viewBox="0 0 860 492" role="img" aria-labelledby="title description">',
           '<title id="title">Qwen4-35B-A3B · Terminal-Bench 2.1 · essais locaux</title>',
           f'<desc id="description">{desc}</desc>',
           '<rect width="860" height="492" rx="18" fill="#f3f6fa"/>',
           '<g fill="#132c49" font-family="DejaVu Sans, sans-serif" font-size="15">',
           '<text x="26" y="40" font-weight="bold" font-size="22">Qwen4-35B-A3B · Terminal-Bench 2.1</text>',
           '<text x="26" y="68">Quatre tâches communes · trois essais par tâche · vérification locale</text>']
    for i, label in enumerate(["Annulation asynchrone", "Planning sous contraintes", "Requête SPARQL", "Base SQLite tronquée"]):
        svg += [f'<text x="26" y="{150+40*i}">{label}</text>']
    for j, (version, d) in enumerate(((26, a), (27, b), (32, c))):
        x = 263+196*j
        color = ("#4b647e", "#2159a6", "#006859")[j]
        svg += [f'<text x="{x}" y="108" font-weight="bold" fill="{color}" font-size="17">#{version} · {d["wins"]}/12</text>']
        for k, wins in enumerate(d["task"]):
            y = 131 + 40*k
            for i in range(3):
                fill = color if i < wins else "#d7e0eb"
                svg += [f'<rect x="{x+i*41}" y="{y}" width="37" height="24" rx="4" fill="{fill}"/>']
            svg += [f'<text x="{x+132}" y="{y+19}">{wins}/3</text>']
        svg += [f'<text x="{x}" y="311">{d["cost"]:.5f} USD</text>',
                f'<text x="{x}" y="340">{d["calls"]} appels</text>']
    svg += ['<text x="26" y="311">Coût des 12 essais</text>', '<text x="26" y="340">Appels au modèle</text>',
            '<rect x="20" y="364" width="820" height="84" rx="10" fill="#e1eaf5"/>',
            f'<text x="36" y="393" font-weight="bold">Série 32 · deux tâches ajoutées · {extra["wins"]}/6</text>',
            f'<text x="36" y="425">Filtrage de journaux  {extra["task"][0]}/3</text>',
            f'<text x="322" y="425">Synthèse par date  {extra["task"][1]}/3</text>',
            f'<text x="617" y="425">Total élargi  {total["wins"]}/18</text>',
            '<text x="26" y="476" font-size="14">Chaque case colorée compte une réussite. Aucun rang officiel sur Harness Hub.</text>',
            '</g></svg>']
    return "\n".join(svg)+"\n"


def report():
    values = results()
    for title, d in zip(("26", "27", "32 common", "32 extra", "32 all"), values, strict=True):
        print(title, d)
    print("Paired interval", interval(*values[1:3]), "Local 70/30", relative(*values[1:3]))
    (HERE/"progress.svg").write_text(plot(*values), encoding="utf-8")


if __name__ == "__main__":
    report()

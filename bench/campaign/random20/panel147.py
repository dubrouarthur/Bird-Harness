"""Partial H147 comparison. All four scores use exactly the same first slots."""

import json

from random20 import collect147
from random20 import paired88 as p

VERSIONS = (117, 139, 147)


def compare(data):
    if not data.get(147):
        return
    run = collect147.campaign(json.loads((p.HERE / "run147.json").read_text()))
    jobs = {s: job for job, ids in run.jobs.values() for s in ids}
    versions = {117: p.PILOTS[117], 139: p.PILOTS[139], 147: run.revision}
    p.require(p.PILOTS.get(147, run.revision) == run.revision, "H147 pin")
    rows = []
    for v in VERSIONS:
        for i, row in data.get(v, {}).items():
            p.require(row["slot"] == i and row["v"] == v, "misfiled receipt")
            if p.PLAN[i]["attempt"] != "1":
                continue
            if v == 147:
                p.require(row.get("profile_job") == jobs[i], "H147 job")
            if row["benchmark"] == "deep-swe":
                p.require(
                    row.get("local_loopback") is True
                    and row.get("host_pin_expanded") is (i == 12),
                    "network",
                )
            rows.append(row)
    arms, shared = p.group(rows, versions=versions, matched=False)
    for suite, (label, total) in p.SUITES.items():
        graded = [s for s in arms[147] if p.PLAN[s]["benchmark"] == suite]
        if not graded:
            continue
        ids = [s for s in shared if s in graded]
        for s in ids:
            totals = {
                (r["f2p_total"], r["p2p_total"])
                if suite == "deep-swe"
                else r["ctrf"]["tests"]
                for r in (arms[v][s] for v in VERSIONS)
            }
            p.require(len(totals) == 1, "different tests")
        sums = (
            {
                field: [sum(arms[v][s][field] for s in ids) for v in VERSIONS]
                for field in ("reward", "calls", "nano")
            }
            if ids
            else None
        )
        if sums:
            sums["reward"].append(sum(p.REFERENCE["openhands-sdk"][s] for s in ids))
        yield label, total, len(graded), ids, sums


def panel(data, en=True):
    """Return Markdown lines for paired88.recent_grades, including a trailing spacer."""
    rows = list(compare(data))
    if not rows:
        return []

    def loc(text):
        return text.replace(".", ",") if not en else text

    lines = [
        "### H147 · Qwen4-35B-A3B · " + ("High effort" if en else "Effort élevé"),
        "",
        (
            "Shared first attempts only. H147 totals and differences against H117 then H139. "
            "Inference USD excludes hosting and ungraded attempts. No official rank."
            if en
            else "Premiers essais communs uniquement. Totaux H147 et écarts face à H117 puis H139. "
            "Inférence en USD hors hébergement et essais sans verdict. Aucun rang officiel."
        ),
        "",
        (
            "| Suite | H147 graded | Shared | H117 | H139 | H147 | OpenHands SDK | Calls (Δ) | USD (Δ) |"
            if en
            else "| Banc | H147 notées | Communes | H117 | H139 | H147 | OpenHands SDK | Appels (Δ) | USD (Δ) |"
        ),
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, total, graded, ids, sums in rows:
        n = len(ids)
        coverage = loc(f"{graded}/{total} ({graded / total:.2%})")
        cells = [label, coverage, f"{n}/{total}"]
        if sums:
            cells.extend(f"{x}/{n}" for x in sums["reward"])
            a, b, c = sums["calls"]
            cells.append(f"{c} ({c - a:+d} / {c - b:+d})")
            a, b, c = sums["nano"]
            cells.append(
                loc(f"{c / 1e9:.4f} ({(c - a) / 1e9:+.4f} / {(c - b) / 1e9:+.4f})")
            )
        else:
            cells.extend(["—"] * 6)
        lines.append("| " + " | ".join(cells) + " |")
    return [*lines, ""]

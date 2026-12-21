"""Partial H147 comparison. All four scores use exactly the same first slots."""

import json
from decimal import Decimal

from random20 import collect139, collect147
from random20 import paired88 as p

VERSIONS = (117, 139, 147)
# First graded H117 jobs, including the infrastructure replacements on 7, 9
# and 17. Slot 3 has no verified H117 receipt. Repeats are never substitutes.
JOBS117 = {
    "6b2842871ba84414f287fa70": (15,),
    "6b2842871ba84414f287fa72": (18, 4, 14),
    "6b2842881ba84414f287fa74": (19,),
    "6b2842891ba84414f287fa76": (12, 10),
    "6b284a7c1ba84414f287ff34": (9,),
    "6b284f091ba84414f28803f7": (17,),
    "6b285342b24e6835cb5ca27f": (7,),
    "6b28500a1ba84414f2880487": (1, 6, 8),
    "6b285030b24e6835cb5ca051": (2, 5, 11),
    "6b285031b24e6835cb5ca053": (13, 16, 20),
}
OPENHANDS = "openhands-sdk"
LABELS = {
    OPENHANDS: "OpenHands SDK",
    "copilot-cli": "Copilot CLI",
    "deepseek-harness": "DeepSeek Harness",
    "openclaw": "OpenClaw",
    "opencode": "OpenCode",
    "zcode": "ZCode",
    "minimax-code": "MiniMax Code",
    "mini-swe-agent": "mini-swe-agent",
    "goose": "goose",
    "pi": "pi",
    "fx": "fx",
}


def compare(data):
    if not data.get(147):
        return
    run = collect147.campaign(json.loads((p.HERE / "run147.json").read_text()))
    jobs = {
        117: {s: job for job, ids in JOBS117.items() for s in ids},
        139: {s: job for job, ids in collect139.JOBS.values() for s in ids},
        147: {s: job for job, ids in run.jobs.values() for s in ids},
    }
    versions = {117: p.PILOTS[117], 139: p.PILOTS[139], 147: run.revision}
    p.require(versions[139] == collect139.REVISION, "H139 pin")
    p.require(p.PILOTS.get(147, run.revision) == run.revision, "H147 pin")
    rows = []
    for v in VERSIONS:
        for i, row in data.get(v, {}).items():
            p.require(row["slot"] == i and row["v"] == v, "misfiled receipt")
            if p.PLAN[i]["attempt"] != "1":
                continue
            p.require(
                i in jobs[v] and row.get("profile_job") == jobs[v][i], f"H{v} job"
            )
            if row["benchmark"] == "deep-swe":
                p.require(
                    row.get("local_loopback") is True
                    and row.get("host_pin_expanded") is (i == 12),
                    "network",
                )
                p.require(
                    not row["reward"] or row.get("apply_failed", False) is False,
                    "application failed",
                )
            else:
                # Recheck the collector's evidence before ranking stored receipts.
                # p.group below also checks totals and rejects failed tests on wins.
                ctrf = collect139.counts(
                    row.get("ctrf"),
                    {"tests", "passed", "failed", "skipped", "other"},
                    exact=True,
                )
                p.require(
                    not row["reward"] or (ctrf["passed"] > 0 and not ctrf["other"]),
                    "CTRF inconsistent",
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
            p.require(
                len(p.REFERENCE) == 25
                and OPENHANDS in p.REFERENCE
                and all(
                    type(ref.get(s)) is int and ref[s] in (0, 1)
                    for ref in p.REFERENCE.values()
                    for s in ids
                ),
                "public verdicts",
            )
            sums["reward"].append(sum(p.REFERENCE[OPENHANDS][s] for s in ids))
        yield label, total, len(graded), ids, sums


def _ranking(data, rows, en):
    """One Bird at a time. A public row competes against H147 and its other public peers."""
    if len(rows) != len(p.SUITES) or not all(row[3] for row in rows):
        return []
    ids = [slot for row in rows for slot in row[3]]
    coverage = f"{len(ids)}/{sum(total for _, total in p.SUITES.values())}"
    refs = {name: p.score(ref, ids) for name, ref in p.REFERENCE.items()}
    lines = [
        "",
        (
            f"**Provisional ranking · {coverage} shared tasks.** Each suite weighs 50%. "
            f"Each Bird revision faces the same {len(refs)} public harnesses separately. "
            "Only H147 represents Bird in the public rows. = marks an exact tie."
            if en
            else f"**Classement provisoire · {coverage} tâches communes.** Chaque banc pèse 50 %. "
            f"Chaque version de Bird affronte séparément les mêmes {len(refs)} harnais publics. "
            "Pour classer les harnais publics, seule H147 représente Bird. = signale une égalité exacte."
        ),
        "",
    ]
    header = [
        "| Harness | Solved | Macro | Local rank | Calls | Total USD |"
        if en
        else "| Harnais | Résolues | Macro | Rang local | Appels | Total USD |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    lines.extend(header)

    def row(name, solved, value, peers, meters):
        rank = 1 + sum(other > value for other in peers)
        tie = "=" if value in peers else ""
        pct = p.pct(value)
        if not en:
            pct = pct.replace(".", ",").replace("%", " %")
        p.require(all(s in meters for s in ids), "missing paired meter")
        calls = sum(meters[s][0] for s in ids)
        usd = f"{sum(meters[s][1] for s in ids):.4f}"
        if not en:
            usd = usd.replace(".", ",")
        return (
            f"| {name} | {solved}/{len(ids)} | {pct} | {tie}{rank}/{len(peers) + 1} |"
            f" {calls} | {usd} |"
        )

    bird = {}
    for v in VERSIONS:
        rewards = {s: data[v][s]["reward"] for s in ids}
        bird[v] = p.score(rewards, ids)
        meters = {
            s: (data[v][s]["calls"], Decimal(data[v][s]["nano"]) / 10**9) for s in ids
        }
        lines.append(
            row(f"H{v}", sum(rewards.values()), bird[v], refs.values(), meters)
        )

    def public(name):
        peers = [score for other, score in refs.items() if other != name] + [bird[147]]
        label = LABELS.get(name, name.replace("-", " ").title())
        return row(
            label,
            sum(p.REFERENCE[name][s] for s in ids),
            refs[name],
            peers,
            p.PUBLIC_METERS[name],
        )

    best = max(refs.values())
    leaders = sorted(
        name for name, value in refs.items() if value == best and name != OPENHANDS
    )
    lines.append(public(OPENHANDS))
    if len(leaders) > 3:
        label = (
            ("Other public leaders" if en else "Autres harnais publics en tête")
            if refs[OPENHANDS] == best
            else ("Public leaders" if en else "Harnais publics en tête")
        )
        lines.extend(
            ["", f"<details><summary>{label} ({len(leaders)})</summary>", "", *header]
        )
    lines.extend(public(name) for name in leaders)
    if len(leaders) > 3:
        lines.extend(["", "</details>"])
    deep = [s for s in ids if p.PLAN[s]["benchmark"] == "deep-swe"]
    empty = [s for s in deep if data[147][s]["patch"] == 0]
    empty_calls = sum(data[147][s]["calls"] for s in empty)
    lines += [
        "",
        (
            "Totals cover these shared first attempts. Bird uses provider rates and public rows use Hub pricing. "
            "Hosting is excluded. "
            if en
            else "Totaux sur ces premiers essais communs, hors hébergement. Les tarifs du fournisseur de Bird "
            "et ceux du Hub pour les autres harnais diffèrent. "
        )
        + (
            (
                f"H147 submitted empty patches on {len(empty)}/{len(deep)} DeepSWE tasks "
                f"({empty_calls} calls included above)."
                if en
                else f"Sur DeepSWE, H147 a remis un correctif vide sur {len(empty)}/{len(deep)} tâches "
                f"({empty_calls} appels inclus dans le total)."
            )
            if empty
            else ""
        ),
    ]
    url = "https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/random20/method150.md"
    label = "Paired results and run-to-run variation" if en else "Comparaisons par paires et variabilité des essais"
    lines[-1] = lines[-1].rstrip() + f" [{label}]({url})"
    if set(data[147]) & set(range(1, 21)) == set(range(1, 21)) - {2, 3}:
        lines.extend(["", (
            "H147 finished with 18/195 graded tasks (9.23%). Two provider stops had no verdict. "
            "Their $0.0145 in observed inference is excluded above."
            if en else "H147 termine avec 18/195 tâches notées (9,23 %). Deux arrêts du fournisseur restent sans verdict. "
            "Leurs 0,0145 USD d’inférence observée sont exclus du tableau."
        )])
    source = "https://github.com/dubrouarthur/Bird-Harness/blob/"
    log = "/bench/campaign/random20/audit"
    h148 = source + "6b089ddc7ac13eaa645af39c02c534787c40cb2b" + log + "148.md"
    h149 = source + "29187f59dcaf67716c1d760c935850a15b142c1f/tests/test_behavior149.py"
    h150 = source + "f20b4303762a328050f0947e8804df825c7d1d80" + log + "150.md"
    h152 = source + "297807a742b994800b8ddf0ce8e59ea9511e9146" + log + "152.md"
    actions = source + "main/bench/campaign/random20/actions152.md"
    h151 = source + "3d32e1ca9591c18f8b871e4fd694b34ea9d958ea" + log + "151.md"
    lines.extend(["", (
        f"**Offline experiments, no Qwen4 verdicts.** [H148]({h148}) changes the tool menu after a refusal. "
        f"[H149]({h149}) and [H150]({h150}) track which checks apply to the latest revision. "
        f"[H151]({h151}) reduces simulated calls from 12 to 10 on one repeated-test case. "
        "That case remains unsolved. "
        f"[H152]({h152}) lets two scripted repairs finish, at the cost of two extra calls on each of two dead ends. "
        f"[216 public action traces on six tasks]({actions}). H117 remains stable."
        if en else f"**Essais locaux sans verdict Qwen4.** [H148]({h148}) adapte les outils proposés après un refus. "
        f"[H149]({h149}) et [H150]({h150}) suivent les tests valides sur la dernière révision. "
        f"[H151]({h151}) passe de 12 à 10 appels simulés sur un cas de test répété. "
        "Le cas reste sans solution. "
        f"[H152]({h152}) laisse aboutir deux corrections programmées, avec deux appels de plus sur chacune des deux impasses. "
        f"[216 trajectoires publiques sur six tâches]({actions}). H117 reste la version stable."
    )])
    return lines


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
    return [*lines, *_ranking(data, rows, en), ""]

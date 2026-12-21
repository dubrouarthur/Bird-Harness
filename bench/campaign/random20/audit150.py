"""Recompute first-attempt contrasts on anonymized receipts, offline and read-only.

Pass --json for the detailed paired contrasts. By default emits the Markdown
report to stdout. Only first attempts contribute to the main comparisons.
"""

import ast
import csv
import hashlib
import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import median

SRC = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("The audit requires Python assertions")
if sys.argv[1:] not in ([], ["--json"]):
    raise SystemExit("usage: python audit150.py [--json]")
DS, TB = "deep-swe", "terminal-bench-2.1"
SUITES = (DS, TB)
PANEL = 195
OH = "openhands-sdk"
SHA = {}


def read(name, expected=None):
    raw = (SRC / name).read_bytes()
    SHA[name] = hashlib.sha256(raw).hexdigest()
    if expected:
        assert expected == SHA[name]
    return raw.decode()


def number(x):
    return type(x) is int and x >= 0


def pct(x):
    return None if x is None else round(float(x * 100), 4)


def dollars(nano):
    return round(nano / 1e9, 9)


def metric(rows, key):
    return sum(r[key] for r in rows)


def triplet(s):
    return (s, s + 20, s + 40)


plan = {
    int(r["slot"]): r
    for r in csv.DictReader(
        read(
            "schedule.csv",
            "c7ba65ceaedb65e634118c07e929c14c8e994a8a69af84861be34fe6bc256070",
        ).splitlines()
    )
}
first = {s for s, r in plan.items() if r["attempt"] == "1"}
assert (
    len(plan) == 60
    and len(first) == 20
    and len({(plan[s]["benchmark"], plan[s]["task"]) for s in first}) == 20
)
for s in first:
    assert [plan[t]["attempt"] for t in triplet(s)] == ["1", "2", "3"]
    assert all(
        plan[t][k] == plan[s][k] for t in triplet(s) for k in ("benchmark", "task")
    )


def slots(ids, b):
    return sorted(s for s in ids if plan[s]["benchmark"] == b)


assert [len(slots(first, b)) for b in SUITES] == [11, 9]
pub = defaultdict(dict)
for r in csv.DictReader(
    read(
        "controls79.csv",
        "ac7cef8742c8912504df189999867851ac375b7cc7cb2ce5c97cbd32c195ee2c",
    ).splitlines()
):
    s, h = int(r["slot"]), r["harness"]
    assert s not in pub[h] and r["verdict"] in ("pass", "fail")
    pub[h][s] = int(r["verdict"] == "pass")
assert len(pub) == 25 and all(set(r) == set(plan) for r in pub.values()) and OH in pub
pins = {}
for node in ast.parse(read("paired88.py")).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in (
        "VERSIONS",
        "PILOTS",
    ):
        pins.update(ast.literal_eval(node.value))
obs = defaultdict(dict)
for src in ("receipts88.json", "receipts89.json"):
    for row in json.loads(read(src)):
        v, s = row["v"], row["slot"]
        assert row["revision"] == pins[v] and s not in obs[v]
        assert all(row[k] == plan[s][k] for k in ("benchmark", "task", "attempt"))
        assert (
            number(row["reward"])
            and row["reward"] <= 1
            and number(row["nano"])
            and number(row["calls"])
            and row["calls"]
        )
        if row["benchmark"] == DS:
            if v >= 117:
                assert row.get("local_loopback") is True and row.get(
                    "host_pin_expanded"
                ) is (s == 12)
            assert all(
                0 <= row[k + "_passed"] <= row[k + "_total"] > 0 for k in ("p2p", "f2p")
            )
            assert not row["reward"] or (
                row["patch"]
                and not row.get("apply_failed")
                and all(row[k + "_passed"] == row[k + "_total"] for k in ("f2p", "p2p"))
            )
        else:
            c = row["ctrf"]
            assert c["tests"] > 0 and all(
                number(c[k]) for k in ("passed", "failed", "skipped", "other")
            )
            assert (
                sum(c[k] for k in ("passed", "failed", "skipped", "other"))
                == c["tests"]
            )
            assert not row["reward"] or (
                c["passed"] and not c["failed"] and not c["other"]
            )
        obs[v][s] = row
versions = sorted(v for v in obs if 117 <= v <= 147)
arms = {v: set(obs[v]) & first for v in versions}
both = [v for v in versions if all(slots(arms[v], b) for b in SUITES)]
reward = {v: {s: r["reward"] for s, r in rows.items()} for v, rows in obs.items()}


def macro(scores, ids):
    groups = [slots(ids, b) for b in SUITES]
    if not all(groups):
        return None
    return sum(F(sum(scores[s] for s in seq), len(seq)) for seq in groups) / 2


def rate(vals, ids):
    return F(sum(vals[s] for s in ids), len(ids))


def stats(v, ids):
    rows = [obs[v][s] for s in ids]
    score = macro(reward[v], ids)
    refs = [macro(r, ids) for r in pub.values()]
    return {
        "n": len(ids),
        "wins": metric(rows, "reward"),
        "DS": [sum(reward[v][s] for s in slots(ids, DS)), len(slots(ids, DS))],
        "TB": [sum(reward[v][s] for s in slots(ids, TB)), len(slots(ids, TB))],
        "macro": pct(score),
        "public_rank": None if score is None else 1 + sum(x > score for x in refs),
        "public_ties": None if score is None else sum(x == score for x in refs),
        "openhands": pct(macro(pub[OH], ids)),
        "calls": metric(rows, "calls"),
        "usd": dollars(metric(rows, "nano")),
    }


def paired(a, b, restrict=None):
    ids = arms[a] & arms[b]
    if restrict is not None:
        ids &= restrict
    for s in ids:

        def totals(r):
            return (
                (r["f2p_total"], r["p2p_total"])
                if r["benchmark"] == DS
                else r["ctrf"]["tests"]
            )

        assert totals(obs[a][s]) == totals(obs[b][s])
    delta = {s: reward[b][s] - reward[a][s] for s in ids}
    pos, neg = sum(d > 0 for d in delta.values()), sum(d < 0 for d in delta.values())
    x, y = stats(a, ids), stats(b, ids)
    # Exact sign randomisation over paired discordant outcomes, weighted by suite.
    # Sensitivity only, not a significance claim for an adaptively reused panel.
    d = macro(delta, ids)
    sign = None
    if d is not None:
        weights = Counter({F(0): 1})
        for s in sorted(ids):
            if not delta[s]:
                continue
            w = F(1, 2 * len(slots(ids, plan[s]["benchmark"])))
            nxt = Counter()
            for cur, count in weights.items():
                nxt[cur + w] += count
                nxt[cur - w] += count
            weights = nxt
        sign = sum(count for d0, count in weights.items() if abs(d0) >= abs(d)) / sum(
            weights.values()
        )
    return {
        "a": a,
        "b": b,
        "n": len(ids),
        "base": x,
        "candidate": y,
        "wins": pos,
        "losses": neg,
        "same": len(ids) - pos - neg,
        "by_suite": {
            suite: {
                "gains": sum(delta[s] > 0 for s in slots(ids, suite)),
                "losses": sum(delta[s] < 0 for s in slots(ids, suite)),
            }
            for suite in SUITES
        },
        "macro_delta": pct(d),
        "exact_sensitivity": sign,
        "calls_delta": y["calls"] - x["calls"],
        "usd_delta": dollars(sum(obs[b][s]["nano"] - obs[a][s]["nano"] for s in ids)),
    }


def inventory(vs):
    rows = [r for v in vs for r in obs[v].values()]
    return {
        "versions": sorted(vs),
        "count": len(vs),
        "receipts": len(rows),
        "first": sum(r["attempt"] == "1" for r in rows),
        "calls": metric(rows, "calls"),
        "usd": dollars(metric(rows, "nano")),
    }


def repeated(group, ids):
    triples = [
        tuple(arm[t] for t in triplet(s))
        for arm in group
        for s in ids
        if all(t in arm for t in triplet(s))
    ]
    if not triples:
        return None
    mixed = sum(len(set(q)) > 1 for q in triples)
    return {
        "n": len(triples),
        "mixed": mixed,
        "rate_pct": pct(F(mixed, len(triples))),
        "disagree_pct": pct(F(2 * mixed, 3 * len(triples))),
        "passed_by_attempt": [sum(q[i] for q in triples) for i in range(3)],
        "distribution": dict(Counter(sum(q) for q in triples)),
    }


def empirical_spread(ids):
    report = []
    for h, arm in pub.items():
        scores = [macro(arm, [s + 20 * j for s in ids]) for j in range(3)]
        if any(x is None for x in scores):
            return None
        report.append((h, [pct(x) for x in scores], pct(max(scores) - min(scores))))
    return {
        "median_range_pp": median(row[2] for row in report),
        "max_range_pp": max(row[2] for row in report),
        "openhands": next(row[1] for row in report if row[0] == OH),
        "qwen_code": next(row[1] for row in report if row[0] == "qwen-code"),
        "share_10pt_or_more": sum(row[2] >= 10 for row in report),
    }


def records(vs, suite):
    return [obs[v][s] for v in vs for s in slots(arms[v], suite)]


def countset(rows):
    return {
        "n": len(rows),
        "wins": metric(rows, "reward"),
        "calls": metric(rows, "calls"),
        "usd": dollars(metric(rows, "nano")),
    }


def diagnosis(vs):
    ds = records(vs, DS)
    tb = records(vs, TB)

    def label(r):
        if r["reward"]:
            return "solved"
        if not r["patch"]:
            return "empty_dirty" if r["dirty"] else "empty_clean"
        if r.get("apply_failed"):
            return "application_failure"
        if r["p2p_passed"] != r["p2p_total"]:
            return "p2p_failure"
        if r["f2p_passed"] != r["f2p_total"]:
            return "new_only"
        return "other"

    deliveries = {
        k: countset([r for r in ds if label(r) == k])
        for k in sorted({label(r) for r in ds})
    }
    new = [r for r in ds if label(r) == "new_only"]

    def tel(rows):
        seen = [r for r in rows if "counters" in r]
        vals = [r["counters"].get("runs_refused", 0) for r in seen]
        flags = Counter()
        for r in seen:
            flags.update(
                {k: v for k, v in r["counters"].items() if k.startswith("refused_")}
            )
        issues = [r for r in rows if "open_issue" in r]
        return {
            "total": countset(rows),
            "failures": countset([r for r in rows if not r["reward"]]),
            "answered_fail": countset(
                [r for r in rows if not r["reward"] and r["stop"] == "answer"]
            ),
            "no_progress": countset([r for r in rows if r["stop"] == "no_progress"]),
            "missing_controls": len(rows) - len(seen),
            "refused": sum(vals),
            "top2": sum(sorted(vals)[-2:]),
            "reasons": dict(flags),
            "flagged": countset([r for r in issues if r["open_issue"]]),
            "unflagged": countset([r for r in issues if not r["open_issue"]]),
        }

    def profile(rows):
        return dict(
            **countset(rows),
            distinct_slots=len({r["slot"] for r in rows}),
            empty_dirty=sum(label(r) == "empty_dirty" for r in rows),
            no_progress=sum(r["stop"] == "no_progress" for r in rows),
            missing_commit_marker=sum("first_commit_observed" not in r for r in rows),
        )

    return {
        "ds": tel(ds),
        "tb": tel(tb),
        "delivery": deliveries,
        "empty_dirty": profile([r for r in ds if label(r) == "empty_dirty"]),
        "newer_write": profile(
            [
                r
                for r in ds
                if r.get("last_write_ok", 0) > r.get("last_diff_or_status", math.inf)
            ]
        ),
        "newer_write_without_commit": profile(
            [
                r
                for r in ds
                if r.get("last_write_ok", 0) > r.get("last_diff_or_status", math.inf)
                and "first_commit_observed" not in r
            ]
        ),
        "newer_direct_green": profile(
            [
                r
                for r in ds
                if r.get("last_direct_green", 0) > r.get("last_write_ok", math.inf)
            ]
        ),
        "new_only": {
            "near_miss_1": sum(r["f2p_total"] - r["f2p_passed"] == 1 for r in new),
            "failed": metric(new, "f2p_total") - metric(new, "f2p_passed"),
            "total": metric(new, "f2p_total"),
        },
        "empty_dirty_after_status": countset(
            [
                r
                for r in ds
                if label(r) == "empty_dirty"
                and r.get("last_write_ok", 0) > r.get("last_diff_or_status", math.inf)
            ]
        ),
        "nonempty_dirty": countset([r for r in ds if r["patch"] and r["dirty"]]),
    }


common = set.intersection(*(arms[v] for v in (117, 139, 147)))
common_all = set.intersection(*(arms[v] for v in both))
public = list(pub.values())
flips = {
    v: [
        {
            "results": [reward[v][i] for i in triplet(s)],
            "calls": [obs[v][i]["calls"] for i in triplet(s)],
        }
        for s in sorted(first)
        if all(i in obs[v] for i in triplet(s))
    ]
    for v in versions
}
public_pairs = {
    k: repeated(public, ids)
    for k, ids in [
        ("all", first),
        ("DS", slots(first, DS)),
        ("TB", slots(first, TB)),
        ("common", common),
    ]
}
selected = {s for s in slots(arms[139], DS) if not reward[139][s] and pub[OH][s]}
selection = {}
for name, ids in [
    ("selected_h139_ds_failed_oh_passed", selected),
    ("all_h139_ds", set(slots(arms[139], DS))),
    ("common", common),
    ("all_draw", first),
]:
    selection[name] = {
        "n": len(ids),
        "OH": repeated([pub[OH]], ids),
        "public_pass_by_attempt": [
            sum(arm[s + 20 * j] for arm in public for s in ids) for j in range(3)
        ],
        "denominator": len(public) * len(ids),
    }


def filtered_actions():
    # Selected after observing the patch outcome. Do not rank this subset.
    ids = {4, 19}
    rows = [obs[147][s] for s in ids]
    assert all(r["benchmark"] == DS and r["dirty"] and not r["patch"] for r in rows)
    events = csv.DictReader(
        read(
            "events121.csv",
            "af5cef201455c2556c33cb948cd3e27a5debe992eeef5b5dbdd1e3e3d3ad5850",
        ).splitlines()
    )
    panel = {}
    for e in events:
        h, s, j = e["harness"], int(e["slot"]), int(e["attempt"])
        if h not in (OH, "qwen-code") or s not in ids:
            continue
        key = (h, s, j)
        assert j in (1, 2, 3) and key not in panel
        assert int(e["passed"]) == pub[h][triplet(s)[j - 1]]
        panel[key] = e
    assert len(panel) == 12
    summary = {
        "slots": sorted(ids),
        "bird": countset(rows),
        "repeated_refusals": sum(r["counters"]["refused_repeat"] for r in rows),
    }
    for h in (OH, "qwen-code"):
        records = [e for (a, _, _), e in panel.items() if h == a]
        summary[h] = {
            "first_calls": sum(int(e["calls"]) for e in records if e["attempt"] == "1"),
            "first_wins": sum(int(e["passed"]) for e in records if e["attempt"] == "1"),
            "solved": sum(int(e["passed"]) for e in records),
            "filtered": sum(int(e["filtered"]) for e in records),
            "suites": sum(int(e["suites"]) for e in records),
        }
    return summary


focus = filtered_actions()
out = {
    "filtered_actions": focus,
    "sha": SHA,
    "common_slots": sorted(common),
    "inventory_all": inventory(obs),
    "inventory_recent": inventory(versions),
    "both": both,
    "bird_distinct_repeated": len(
        {s for v in versions for s in first if all(i in obs[v] for i in triplet(s))}
    ),
    "full": [v for v in versions if arms[v] == first],
    "pairs_all": [paired(a, b) for a, b in itertools.combinations(versions, 2)],
    "raw": {v: stats(v, arms[v]) for v in versions},
    "three_way": {v: stats(v, common) for v in (117, 139, 147)},
    "balanced": {v: stats(v, common_all) for v in both},
    "bird_triplets": flips,
    "bird_repeated": repeated([reward[v] for v in versions], first),
    "public_repeated": public_pairs,
    "public_spread": {
        "full": empirical_spread(first),
        "common": empirical_spread(common),
    },
    "selection": selection,
    "observations": {
        **{str(v): diagnosis([v]) for v in versions},
        "all": diagnosis(versions),
    },
}
if sys.argv[1:] == ["--json"]:
    print(json.dumps(out, indent=2, ensure_ascii=False))
    raise SystemExit(0)


def ratio(vals):
    return "/".join(map(str, vals)) if vals[1] else "—"


def fmt(x):
    return "—" if x is None else str(round(x, 2))


lines = [
    "# Audit des mesures avant H150",
    "",
    "Reproduction hors ligne avec `python audit150.py` ou `python audit150.py --json` dans ce dossier. [Méthode et contrôles](protocol150.md).",
    "",
    "Les comparaisons portent sur les premiers essais avec verdict, à poids égal entre DeepSWE 1.1 (DS) et Terminal-Bench 2.1 (TB). Les coûts excluent hébergement et essais sans note. Les lignes brutes portent sur des tâches différentes.",
    "",
    "## Résultats bruts par version",
    "",
    "| Bras | DS | TB | Macro % | Appels | USD |",
    "|---|---:|---:|---:|---:|---:|",
]
for v, q in out["raw"].items():
    lines.append(
        f"| H{v} | {ratio(q['DS'])} | {ratio(q['TB'])} | {fmt(q['macro'])} | {q['calls']} | {q['usd']:.5f} |"
    )
lines.extend(
    [
        "",
        "## Comparaisons sur les mêmes tâches",
        "",
        "Pour A → B, un gain est un échec de A résolu par B. Les différences sont calculées sur les mêmes premiers essais des deux versions. Un tiret indique qu’un banc entier manque pour la moyenne.",
        "",
        "| Paire | N DS + TB | Gains / pertes / inchangées | Macro A % | Macro B % | Δ pp | Δ appels | Δ USD |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
)
for pair in out["pairs_all"]:
    if pair["a"] not in (117, 139) and pair["b"] != 147:
        continue
    a, b = pair["base"], pair["candidate"]
    lines.append(
        f"| H{pair['a']}→H{pair['b']} | {a['DS'][1]} + {a['TB'][1]} | {pair['wins']}/{pair['losses']}/{pair['same']} | {fmt(a['macro'])} | {fmt(b['macro'])} | {fmt(pair['macro_delta'])} | {pair['calls_delta']:+d} | {pair['usd_delta']:+.5f} |"
    )

lines.extend(["", "## Comparaisons descriptives", ""])
for label, key in [
    ("Intersection H117, H139, H147", "three_way"),
    ("Intersection des versions des deux bancs", "balanced"),
]:
    lines.append(
        f"{label} · "
        + " · ".join(
            f"H{v} {a['wins']}/{a['n']} ({fmt(a['macro'])} %)"
            for v, a in out[key].items()
        )
    )
    lines.append("")
lines.append(
    "Créneaux communs à H117, H139 et H147 · "
    + ", ".join(map(str, sorted(common)))
    + "."
)
lines.append("")
i = out["inventory_recent"]
lines.extend(
    [
        f"Depuis H117, {i['count']} versions, {i['receipts']} verdicts dont {i['first']} premiers essais et {i['receipts'] - i['first']} répétitions. Les essais sans verdict et l’hébergement ne figurent pas dans les {i['usd']:.6f} USD de ce relevé.",
        "",
    ]
)
lines.extend(["## Variabilité des mesures", ""])
for group, rep in [
    ("Bird depuis H117", out["bird_repeated"]),
    ("25 références sur les 20 tâches", public_pairs["all"]),
    ("Références DeepSWE", public_pairs["DS"]),
    ("Références Terminal", public_pairs["TB"]),
]:
    if rep:
        lines.append(
            f"* {group} · {rep['mixed']}/{rep['n']} triplets hétérogènes ({fmt(rep['rate_pct'])} %), {fmt(rep['disagree_pct'])} % des paires dissemblables à harnais et tâche fixes."
        )
lines.extend(
    [
        "",
        f"Nombre de tâches distinctes répétées trois fois chez Bird · {out['bird_distinct_repeated']}. Un triplet est hétérogène si le même harnais réussit et échoue sur une même tâche au cours des trois essais. La dispersion des références publiques ne prédit pas celle de Bird.",
        "",
    ]
)
for label, sub in [
    ("Tirage initial", out["public_spread"]["full"]),
    ("Intersection à trois", out["public_spread"]["common"]),
]:
    if sub:
        lines.append(
            f"* {label} · amplitude médiane sur trois macros {fmt(sub['median_range_pp'])} points. OpenHands "
            + " / ".join(fmt(x) + " %" for x in sub["openhands"])
            + ". Qwen Code "
            + " / ".join(fmt(x) + " %" for x in sub["qwen_code"])
            + "."
        )
sel = selection["selected_h139_ds_failed_oh_passed"]
if sel["OH"]:
    lines.extend(
        [
            "",
            f"Les {sel['n']} succès initiaux d’OpenHands sur échec de H139 en DeepSWE sont sélectionnés après observation. Sur ces exercices, OpenHands réussit successivement "
            + ", ".join(f"{n}/{sel['n']}" for n in sel["OH"]["passed_by_attempt"])
            + ".",
        ]
    )
lines.extend(
    [
        "",
        "## DeepSWE · résultats et livraisons",
        "",
        "Pour chaque groupe, les catégories de résultats sont exclusives. Les indicateurs de chronologie qui suivent peuvent se recouper.",
        "",
    ]
)
names = {
    "empty_clean": "Correctif vide, arbre propre",
    "empty_dirty": "Correctif vide malgré des modifications locales",
    "new_only": "Échec de nouveaux tests seulement",
    "p2p_failure": "Échec sur au moins un test existant",
    "solved": "Tâche résolue",
    "application_failure": "Échec lors de l’application",
    "other": "Autre échec",
    "newer_write": "Écriture postérieure au dernier diff ou statut observé",
    "newer_write_without_commit": "Même cas, sans marqueur de commit",
    "newer_direct_green": "Test direct réussi après la dernière écriture observée",
}
for v in ["all", "147"]:
    ob = out["observations"][v]
    lines.append("### H117 à H147" if v == "all" else "### H147")
    lines.append("")
    for k, item in ob["delivery"].items():
        lines.append(
            f"* {names[k]} · {item['n']} cas, {item['calls']} appels et {item['usd']:.6f} USD."
        )
    lines.extend(["", "Chronologie des observations", ""])
    for key in ["newer_write", "newer_write_without_commit", "newer_direct_green"]:
        item = ob[key]
        lines.append(
            f"* {names[key]} · {item['n']} cas, {item['distinct_slots']} tâches, réussites {item['wins']}/{item['n']}, {item['empty_dirty']} livraisons vides avec arbre modifié, {item['no_progress']} arrêts sans progrès."
        )
    lines.append("")
lines.extend(
    [
        "Les marqueurs absents ou détectés trop tôt ne permettent pas de conclure à l’absence réelle d’une opération. Les catégories décrivent les reçus et ne démontrent pas un effet causal.",
        "",
        "## Deux correctifs vides et le rôle des filtres",
        "",
        f"Les créneaux DeepSWE 4 et 19 ont été choisis après observation. Sur son premier essai, H147 y a consommé {focus['bird']['calls']} appels avec {focus['repeated_refusals']} refus de répétition et deux correctifs vides malgré des modifications locales.",
        "",
        "| Harnais | Réussites au premier essai | Appels au premier essai | Réussites sur les trois essais | Vérifications avec filtre détecté, trois essais |",
        "|---|---:|---:|---:|---:|",
        *[
            f"| {label} | {focus[h]['first_wins']}/2 | {focus[h]['first_calls']} | {focus[h]['solved']}/6 | {focus[h]['filtered']}/{focus[h]['suites']} |"
            for h, label in [(OH, "OpenHands SDK"), ("qwen-code", "Qwen Code")]
        ],
        "",
        "Les compteurs de [traces publiques](events121.csv) repèrent des actions, sans garantir que leur résultat vérifie tout le projet. Un filtre est compatible avec la réussite. Ce constat ne justifie ni d’accepter un code de sortie masqué comme preuve ni d’attribuer l’échec au filtre. Cet échantillon ne sert pas au classement.",
        "",
        "## Protocole proposé",
        "",
        "* Garder le tirage historique pour le diagnostic. Figer avant toute mesure les deux révisions, le profil matériel et logiciel, le modèle et son empreinte, l’effort, le transport, le vérificateur, les fenêtres et la politique réseau. Sans identité de service, qualifier les comparaisons publiques de descriptives.",
        "* Rejouer sans inférence des scénarios synthétiques généraux. Vérifier la révision réelle avant un arrêt sans progrès quand une livraison Git a été demandée. Interdire toute validation automatique de code non vérifié ou de fichiers étrangers. Reproduire les refus après progrès et les tests verts qui omettent une obligation.",
        "* Définir un nouveau tirage de confirmation indépendant avant de connaître ses résultats, avec au moins 11 tâches DeepSWE et 9 Terminal, et trois tentatives planifiées par tâche et par bras sous la même route. Le coût exige une décision séparée. Tirer au sort l’ordre A/B à l’intérieur des blocs. Écarter les incidents par critères préétablis et documenter leur coût séparément.",
        "* Compter chaque tâche avec le même poids au sein du banc, moyenner les trois essais et les deux bancs, apparier à la tâche et estimer l’incertitude par rééchantillonnage stratifié des tâches entières. Pas de sélection sur les résultats intermédiaires. Un intervalle trop large appelle une conclusion indéterminée. Mesurer aussi les appels, les coûts et le temps par essai et par réussite.",
        "* Se réserver un test indépendant hors des 20 exercices réutilisés pour le développement. Aucune promotion si l’un des bancs régresse. Le rang officiel demeure réservé aux évaluations publiées du Hub.",
    ]
)
print("\n".join(lines))

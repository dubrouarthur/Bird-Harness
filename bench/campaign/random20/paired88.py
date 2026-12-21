"""Frozen, paired subset. Repeated trials never give a task extra macro weight."""
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import mean

HERE = Path(__file__).parent
VERSIONS = {86: "0f4913ae60b3f74025f33be2bceeab171f710c9e", 87: "63ecd5e0fa65c5f560bbf1bf4efa5a9ce6f32b17"}
SUITES = {"terminal-bench-2.1": ("Terminal-Bench 2.1", 87), "deep-swe": ("DeepSWE 1.1", 108)}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(name, digest):
    path = HERE / name
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, name)
    return list(csv.DictReader(path.read_text().splitlines()))


PLAN = {int(r["slot"]): r for r in pinned(
    "schedule.csv", "c7ba65ceaedb65e634118c07e929c14c8e994a8a69af84861be34fe6bc256070")}
REFERENCE = defaultdict(dict)
PUBLIC_METERS = defaultdict(dict)
for r in pinned("controls79.csv", "ac7cef8742c8912504df189999867851ac375b7cc7cb2ce5c97cbd32c195ee2c"):
    h, slot = r["harness"], int(r["slot"])
    require(slot in PLAN and slot not in REFERENCE[h] and r["verdict"] in {"pass", "fail"}, "public trial")
    price = Decimal(r["cost_usd"])
    require(price.is_finite() and price >= 0 and int(r["calls"]) > 0, "public meter")
    REFERENCE[h][slot] = int(r["verdict"] == "pass")
    PUBLIC_METERS[h][slot] = (int(r["calls"]), price)


def read():
    return json.loads((HERE / "receipts88.json").read_text())


def group(rows, *, versions=VERSIONS, matched=True):
    arms = {v: {} for v in versions}
    for r in rows:
        v, i = r["v"], r["slot"]
        require(type(v) is int and v in versions and r["revision"] == versions[v], "revision")
        require(type(i) is int and i in PLAN and i not in arms[v], "slot")
        require(all(PLAN[i][k] == r[k] for k in ("benchmark", "task", "attempt")), "plan")
        require(type(r["reward"]) is int and r["reward"] in (0, 1), "reward")
        require(all(type(r[k]) is int and r[k] >= 0 for k in ("nano", "input", "output", "calls"))
                and r["calls"] > 0 and math.isfinite(r["elapsed"]) and r["elapsed"] > 0, "meter")
        if r["benchmark"] == "deep-swe":
            require(r["patch"] >= 0 and re.fullmatch("[a-f0-9]{64}", r["digest"]), "patch")
            require(all(0 <= r[k+"_passed"] <= r[k+"_total"] and r[k+"_total"] > 0 for k in ("f2p", "p2p")), "tests")
            if r["reward"]:
                require(r["patch"] and all(r[k+"_passed"] == r[k+"_total"] for k in ("f2p", "p2p")), "incomplete")
        else:
            c = r["ctrf"]
            require(c["tests"] > 0 and sum(c[k] for k in ("passed", "failed", "skipped", "other")) == c["tests"], "CTRF")
            require(not r["reward"] or c["failed"] == 0, "failed")
        arms[v][i] = r
    shared = sorted(set.intersection(*(set(a) for a in arms.values())))
    if matched:
        require(len({PLAN[i]["benchmark"] for i in shared}) == 2, "need both suites")
    return arms, shared


def score(results, ids):
    by_task = defaultdict(list)
    for i in ids:
        by_task[PLAN[i]["benchmark"], PLAN[i]["task"]].append(results[i])
    by_suite = defaultdict(list)
    for (suite, _), vals in by_task.items():
        by_suite[suite].append(Fraction(sum(vals), len(vals)))
    return mean(mean(vals) for vals in by_suite.values())


def panel(rows):
    arms, ids = group(rows)
    require(len(REFERENCE) == 25 and all(set(h) == set(PLAN) for h in REFERENCE.values()), "reference")
    out = {}
    for key in [*SUITES, "macro"]:
        slots = [i for i in ids if key == "macro" or PLAN[i]["benchmark"] == key]
        refs = {name: score(r, slots) for name, r in REFERENCE.items()}
        bird = {}
        for v, arm in arms.items():
            runs = [arm[i] for i in slots]
            value = score({i: arm[i]["reward"] for i in slots}, slots)
            bird[v] = dict(value=value, rank=1+sum(s > value for s in refs.values()),
                           tied=1+sum(s == value for s in refs.values()), wins=sum(t["reward"] for t in runs),
                           calls=sum(t["calls"] for t in runs), usd=sum(t["nano"] for t in runs)/1e9,
                           seconds=sum(t["elapsed"] for t in runs))
        out[key] = dict(n=len({PLAN[i]["task"] for i in slots}), trials=len(slots), bird=bird, refs=refs,
                        complete=sum(all(j in slots for j in (i, i+20, i+40)) for i in range(1,21)))
    return out


def pct(x):
    return f"{100 * float(x):.1f}%"


PILOTS = {
    89: "dddfe16859a2c077dad92f8adb2c336b1f3637cd",
    90: "107d6fb2d50fde265ebb4198a84a4756efce925e",
    91: "9f88e563bf97ce106d905b967e40f7829f5e9fda",
    92: "513b101a908ee91b6f16e16b575c9c25aa9c62d2",
    93: "67f5b41060133125ff333125caddb27a69e1d810",
    94: "0baece829f60b6ece3b83e2a845a6da0b51f1f30",
    95: "c5143475c6f02167c2ca53de2b032a7dbc8fa75a",
    96: "345f6785dd04d23f915d7413bd1d1b3430c13e19",
    97: "147aa007902fccfc2aa5ff9435998efcba2fff39",
    98: "08032bbd9790cb35d2ec58642a29fea3054fe1ed",
    99: "f4bca7d539e5dad64399cdb52cad5e0309eeab67",
    100: "dc5f01d93907b690c97b99af37446b1877ea8c12",
    101: "67c2b5a625f0d6a1d841a01b0ee56ecfd9eb9d9f",
    102: "bfc9a958e6172aeb90321c9d9ff4611dc4b8992f",
    105: "2d0e917bb76413b5af4e3148a81ab7d17cc9e917",
    106: "2674608bf2c817c08e30b7239d24f2ddfff3fa8e",
    107: "81c4a029d3c9694d92ef9defbf726e01bbb5bcc7",
    108: "06b8f62f271abfb0f4bdd1934070584ffa0abcea",
    109: "1c32aec976f3f18f7216efee6cd9895c2d8d865e",
    112: "8f62021846584238496f84fe01b374a7e4b21ca4",
    113: "c54d7af927f25a40891dbd6c564c9d797e7f4f42",
    114: "d274ce742e997efac857a0493574cca661123b67",
    115: "c02048c4297095897fffba5998c2f04b84615cf9",
    116: "dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9",
    117: "06e45ea12e91f2983c06eac7454f66e09a5588fa",
    118: "2ef567a92e8104d07662a935ae322a5f917f5bb1",
    119: "afb246f8f5c07801cd3d7697d2a7079b1fe1395e",
    120: "0d9c53b8ca40648e802adb2fe405e78b411ef922",
    124: "e44525e166771130e62de7dfcccda4d399b77aaf",
    126: "65e760b2d16ba9690f69ea2176034367af066861",
    139: "66055fb660dad1cf83d36e94d4e1349ce421bc76",
    147: "2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab",
}
RECENT = tuple(v for v in PILOTS if v >= 114)


def experiments():
    trials = json.loads((HERE / "receipts89.json").read_text())
    return group(trials, versions=PILOTS, matched=False)[0]


def matched_diagnostics(en):
    """Fixed development slots, one attempt. Do not rank using individual assertions."""
    tr = lambda a, b: a if en else b
    arms = {**group(read())[0], **experiments()}
    slots = (4, 9, 10)
    suites = (38, 82, 60)
    old = (172, 643, 1038)
    lines = [tr("### DeepSWE · Three common tasks", "### DeepSWE · Trois tâches communes"), "",
        tr("One attempt per task. The first three columns count new tests passed. Only fully solved tasks count toward the benchmark. Rows require all three verdicts.",
           "Un essai par tâche. Les trois premières colonnes comptent les nouveaux tests réussis. Seule une tâche entièrement résolue rapporte un point au banc. Chaque ligne exige trois verdicts."), "",
        tr("| Version | Koota | Clack | sqlite-utils | Existing tests | Diffs | Solved | Calls | Model USD |",
           "| Version | Koota | Clack | sqlite-utils | Tests existants | Diffs | Résolues | Appels | Modèle USD |"),
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for v, arm in sorted(arms.items()):
        if not all(s in arm for s in slots):
            continue
        data = [arm[s] for s in slots]
        require(tuple(r["f2p_total"] for r in data) == suites, "new test suites changed")
        require(tuple(r["p2p_total"] for r in data) == old, "existing test suites changed")
        columns = [f'{r["f2p_passed"]}/{r["f2p_total"]}' for r in data]
        passed = sum(r["p2p_passed"] for r in data)
        patches = sum(r["patch"] > 0 for r in data)
        solved = sum(r["reward"] for r in data)
        calls = sum(r["calls"] for r in data)
        price = sum(r["nano"] for r in data) / 1e9
        lines.append(f"| Bird {v} | " + " | ".join(columns) +
                     f" | {passed}/{sum(old)} | {patches}/3 | {solved}/3 | {calls} | {price:.4f} |")
    return lines + [""]


def against_stable(data, en):
    """Keep the H117 comparison on all common first attempts of each pair."""
    tr = lambda a, b: a if en else b
    rows = []
    for suite, (label, _) in SUITES.items():
        first = {i for i, t in PLAN.items() if t["benchmark"] == suite and t["attempt"] == "1"}
        base = data.get(117, {})
        for rev in sorted(v for v in data if v > 117):
            cand = data[rev]
            ids = sorted(first.intersection(base, cand))
            if not ids:
                continue
            def measured(group, key):
                return sum(group[i][key] for i in ids)

            def score(group):
                text = f"{measured(group,'reward')}/{len(ids)}"
                if suite == "deep-swe":
                    text += f" · {measured(group,'f2p_passed')}/{measured(group,'f2p_total')}"
                return text

            if suite == "deep-swe":
                for i in ids:
                    require(all(base[i][k] == cand[i][k] for k in ("f2p_total", "p2p_total")), "test totals differ")
                diff = measured(cand,"p2p_passed") - measured(base,"p2p_passed")
                regression = f"{diff:+d}" if diff else "0"
            else:
                regression = "—"
            delta = measured(cand,"calls") - measured(base,"calls")
            rows.append(f"| {label} | H{rev} | {score(base)} | {score(cand)} | {regression} | {delta:+d} |")
    if not rows:
        return []
    return ["", tr("### Each candidate vs. stable H117", "### Chaque candidate face à H117 stable"), "",
            tr("Same first attempts within each row. Scores show tasks solved and, for DeepSWE, new checks passed. "
               "Changes in existing checks passed and calls are candidate minus H117. Partial checks never count as a solved task.",
               "Chaque ligne compare les mêmes premiers essais. Les scores indiquent les tâches résolues puis, pour DeepSWE, "
               "les nouveaux contrôles réussis. Les écarts sur les contrôles existants réussis et les appels sont calculés "
               "par rapport à H117. Une réussite partielle ne valide aucune tâche."), "",
            tr("| Suite | Revision | H117 | Candidate | Δ existing | Δ calls |",
               "| Banc | Version | H117 | Candidate | Δ existants | Δ appels |"),
            "|---|---|---:|---:|---:|---:|", *rows]


def kgateway_repeats(data, en):
    """Fixed diagnostic. Never promote another attempt into the first-attempt column."""
    ids = (14, 34, 54)
    versions = (117, 119, 120)
    rows = [(v, data.get(v, {})) for v in versions]
    if not any(k in arm for _, arm in rows for k in ids[1:]):
        return []
    tr = lambda a, b: a if en else b
    lines = ["", tr("### Stability on kgateway", "### Stabilité sur kgateway"), "",
             tr("Targeted after H119 passed and H117 and H120 failed. Each cell gives new and existing checks passed. "
                "These repetitions do not change the first-attempt ranks. A dash means no verdict.",
                "Diagnostic choisi après le succès de H119 et les échecs de H117 et H120. Chaque cellule donne les contrôles nouveaux et existants réussis. "
                "Les répétitions ne modifient pas les rangs du premier essai. Un tiret indique un verdict absent."), "",
             tr("| Version | Attempt 1 | Attempt 2 | Attempt 3 | Solved | Calls | Inference USD |",
                "| Version | Essai 1 | Essai 2 | Essai 3 | Résolus | Appels | Inférence USD |"),
             "|---|---:|---:|---:|---:|---:|---:|"]
    for v, arm in rows:
        graded = [arm[k] for k in ids if k in arm]
        if not graded:
            continue
        cells = []
        for attempt, k in enumerate(ids, 1):
            if k not in arm:
                cells.append("—")
                continue
            r = arm[k]
            require(r["task"] == "kgateway-consistent-hash-policy" and r["attempt"] == str(attempt)
                    and (r["f2p_total"], r["p2p_total"]) == (2, 214), "kgateway schedule or verifier")
            cells.append(f'{r["f2p_passed"]}/2 · {r["p2p_passed"]}/214')
        success = sum(r["reward"] for r in graded)
        spent = sum(r["nano"] for r in graded) / 1e9
        lines.append(f"| H{v} | " + " | ".join(cells) + f" | {success}/{len(graded)} | "
                     f"{sum(r['calls'] for r in graded)} | {spent:.4f} |")
    return lines


def recent_grades(en, path):
    """Provisional scope by revision. Repeats never count as additional tasks."""
    if __package__:
        from . import chart119, ledger144, delivery145, panel147
    else:
        import chart119, ledger144, delivery145, panel147

    tr = lambda a, b: a if en else b
    data = experiments()
    lines = [tr("### DeepSWE 1.1 · Experimental results", "### DeepSWE 1.1 · Résultats expérimentaux"), "",
             tr("Qwen4-35B-A3B, high effort. First attempts with a verdict. The fixed draw covers 11/108 tasks (10.2%). H115 is a targeted diagnostic. "
                "Each row uses its own tasks. Ranks compare Bird with 25 public controls on those same slots, not the full leaderboard.",
                "Qwen4-35B-A3B, effort élevé. Premiers essais notés. Le tirage fixe couvre 11/108 tâches (10,2 %). H115 est un diagnostic ciblé. "
                "Chaque ligne a son propre périmètre. Rang local de Bird face à 25 témoins sur les mêmes essais, hors classement officiel."), "",
             tr("| Version | Graded | Coverage | Solved | Local rank | Best public | Calls | Model USD |",
                "| Version | Notées | Couverture | Résolues | Rang local | Meilleur public | Appels | Modèle USD |"),
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    lines[2:2] = [tr(
        f"[H126 vs. H124]({path}/audit126.md) · [720 public trajectories]({path}/study121.md) · "
        f"[Test scope]({path}/audit124.md) · [Paired data]({path}/pairs121.md)",
        f"[H126 et H124]({path}/audit126.md) · [720 trajectoires publiques]({path}/study121.md) · "
        f"[Portée des tests]({path}/audit124.md) · [Mesures appariées]({path}/pairs121.md)"), ""]
    headers = lines[-2:]
    for suite in ("deep-swe", "terminal-bench-2.1"):
        first = sorted(i for i, t in PLAN.items() if t["benchmark"] == suite and t["attempt"] == "1")
        if suite == "terminal-bench-2.1":
            if not any(i in data.get(v, {}) for i in first for v in RECENT):
                continue
            lines += ["", tr("### Terminal-Bench 2.1 · Experimental results", "### Terminal-Bench 2.1 · Résultats expérimentaux"),
                      "", tr("Internet enabled. First attempts with verifier results on the fixed draw of 9/87 tasks. Provisional local ranks use only the tasks graded in that row. A tie on a single task gives no overall ranking.",
                             "Internet autorisé. Premiers essais avec verdict sur le tirage fixe de 9 tâches sur 87. Le rang local provisoire porte sur les tâches notées de la ligne. Une égalité sur une seule tâche ne donne aucun classement général."), "", *headers]
        for v in RECENT:
            ids = [i for i in first if i in data.get(v, {})]
            if not ids:
                continue
            r = [data[v][i] for i in ids]
            refs = {h: sum(d[i] for i in ids) for h, d in REFERENCE.items()}
            top = max(refs.values())
            n = len(ids)
            solved = sum(x["reward"] for x in r)
            rank = 1 + sum(x > solved for x in refs.values())
            tie = "=" if solved in refs.values() else ""
            lines.append(f"| [H{v}](https://github.com/dubrouarthur/Bird-Harness/tree/{PILOTS[v]}) | {n}/{3 if v == 115 and suite == 'deep-swe' else len(first)} | "
                         f"{100*n/SUITES[suite][1]:.1f}% | {solved}/{n} | {tie}{rank}/26 | {top}/{n} | "
                         f"{sum(x['calls'] for x in r)} | {sum(x['nano'] for x in r)/1e9:.4f} |")
        if suite == "deep-swe":
            lines += chart119.picture(en, path, data)
    first126 = {i for i in data.get(126, {}) if PLAN[i]["attempt"] == "1"}
    if 0 < len(first126) < 20:
        lines += ["", tr(
            f"**H126 is incomplete.** Only {len(first126)}/20 first attempts have a verdict. "
            f"[Provider interruption and H127–H128 tests]({path}/audit126.md). No official Bird rank.",
            f"**H126 reste incomplète.** Seuls {len(first126)}/20 premiers essais ont un verdict. "
            f"[Interruption du fournisseur et tests H127–H128]({path}/audit126.md). Bird n’a pas de rang officiel.",
        )]
    lines += ["", tr(
        f"**[Full 11-task comparison]({path}/draw138-en.svg)** · H119 solved 4/11 in 3,288 calls "
        "against 10/11 in 1,336 calls for OpenHands SDK. "
        "Earlier interruptions across 14 jobs through H126 add at least $0.4702 of unranked inference.",
        f"**[Comparatif sur les 11 tâches]({path}/draw138-fr.svg)** · H119 en résout 4 en 3 288 appels, "
        "OpenHands SDK 10 en 1 336 appels. Jusqu’à H126, sur 14 lots, les essais interrompus "
        "représentent au moins 0,4702 USD d’inférence hors classement.",
    )]
    if data.get(139):
        lines = delivery145.panel(data, en, path) + [tr(
            f"[H147 · editing in sequence]({path}/audit147.md) · 24 → 18 tool actions on three scripted local cases. "
            "Batched control unchanged at 12. No Qwen score inferred.",
            f"[H147 · éditions successives]({path}/audit147.md) · 24 → 18 actions sur trois cas simulés en local. "
            "Témoin groupé inchangé à 12. Aucun score Qwen déduit.",
        ), "", tr(
            f"[Six DeepSWE losses]({path}/calls146-en.svg) · H139 used 1,733 calls and OpenHands SDK 814. "
            f"[Trace audit and H146 offline checks]({path}/audit146.md). No H146 benchmark verdict yet.",
            f"[Six échecs DeepSWE]({path}/calls146-fr.svg) · 1 733 appels pour H139 et 814 pour OpenHands SDK. "
            f"[Analyse des trajectoires et contrôles H146]({path}/audit146.md). H146 reste sans verdict Qwen.",
        ), ""] + lines
        lines = panel147.panel(data, en) + lines
        totals = ledger144.audit(data)
        def amount(key):
            return f"{totals[key] / 1e9:.4f}".replace(".", "." if en else ",")
        lines += ["", tr(
            f"**[H139 · {totals['graded']}/20 graded tasks]({path}/audit144.md)** · "
            f"USD {amount('graded_nano')} graded and USD {amount('extra_nano')} for {totals['extra_calls']} calls before a 401 error. "
            f"Observed inference totals USD {amount('observed_nano')} excluding hosting. The interruption has no score. "
            "H140–H146 have local tests only. H117 remains stable.",
            f"**[H139 · {totals['graded']}/20 tâches notées]({path}/audit144.md)** · "
            f"{amount('graded_nano')} USD sur les essais notés et {amount('extra_nano')} USD pour {totals['extra_calls']} appels avant une erreur 401. "
            f"Total d’inférence observé de {amount('observed_nano')} USD hors hébergement. L’interruption reste sans note. "
            "H140 à H146 ont des tests locaux uniquement. H117 reste stable.",
        )]
    lines += ["", tr(
        f"![Bird against H117 on the same first attempts]({path}/progress141-en.svg)",
        f"![Bird et H117 sur les mêmes premiers essais]({path}/progress141-fr.svg)",
    ), "", tr(
        f"[H143 review]({path}/audit143.md) · [H139 reader replay]({path}/audit139.md) · [Code and action audit]({path}/audit141.md)",
        f"[Analyse H143]({path}/audit143.md) · [Simulation des lectures H139]({path}/audit139.md) · [Audit du code et des actions]({path}/audit141.md)",
    ), "", tr(
        f"Earlier local studies · [Regression checks and logs]({path}/audit131.md) · "
        f"[Launcher parity]({path}/audit133.md) · [Reading and editing]({path}/audit135.md) · "
        f"[Line edits and test detection]({path}/audit137.md) · [Test execution]({path}/audit138.md)",
        f"Études locales précédentes · [Régressions et journaux]({path}/audit131.md) · "
        f"[Comparaison des lanceurs]({path}/audit133.md) · [Lecture et édition]({path}/audit135.md) · "
        f"[Édition par ligne et mesure des tests]({path}/audit137.md) · [Exécution des tests]({path}/audit138.md)",
    )]
    lines += against_stable(data, en)
    lines += kgateway_repeats(data, en)
    return lines + ["", tr(f"[Read the action audit and compare first attempts]({path}/trace118.md) · [H107 vs H114]({path}/matched118.svg)",
                           f"[Étude des actions et comparaison des premiers essais]({path}/trace118.md) · [H107 et H114]({path}/matched118.svg)"), "", tr(f"[Task verdicts and analysis of 165 public trajectories]({path}/coverage116.md). Compare revisions on the same tasks only. Inference excludes compute.",
                           f"[Verdicts par tâche et analyse de 165 trajectoires publiques]({path}/coverage116.md). Comparer les versions uniquement à tâches identiques. Les montants excluent la location des machines."), ""]


def current_panel(en, path):
    """First attempts only, identical slots for controls and both experimental revisions."""
    data = experiments()
    new = data.get(114, {})
    first = sorted(i for i, t in PLAN.items() if t["benchmark"] == "deep-swe" and t["attempt"] == "1")
    graded = [i for i in first if i in new]
    pair = [i for i in graded if i in data.get(107, {}) and i not in (12, 18)]
    if not graded or not pair:
        return []
    tr = lambda a, b: a if en else b
    lines = [tr("### DeepSWE 1.1 · H114 experiment", "### DeepSWE 1.1 · Expérience H114"), "",
             tr(f"First attempts graded **{len(graded)}/11** on the 11/108 draw (10.2%). H107 and H114 share {len(pair)} comparable tasks. "
                f"[All grades and exclusions]({path}/diagnostic114.md). Trials without a grade and repeated attempts do not count here.",
                f"Premiers essais notés **{len(graded)}/11** sur le tirage de 11/108 (10,2 %). H107 et H114 ont {len(pair)} tâches comparables. "
                f"[Verdicts et exclusions]({path}/diagnostic114.md). Les essais sans verdict et les reprises sont exclus."), "",
             tr("| Same tasks | Solved | New tests | Calls | Inference USD | Local rank |",
                "| Même sélection | Résolues | Nouveaux tests | Appels | Inférence USD | Rang local |"),
             "|---|---:|---:|---:|---:|---:|"]
    refs = {h: sum(r[s] for s in pair) for h, r in REFERENCE.items()}
    for v in (107, 114):
        r = [data[v][s] for s in pair]
        solved = sum(x["reward"] for x in r)
        rank = 1 + sum(n > solved for n in refs.values())
        tie = "=" if solved in refs.values() else ""
        lines.append(f"| H{v} | {solved}/{len(r)} | {sum(t['f2p_passed'] for t in r)}/{sum(t['f2p_total'] for t in r)} | "
                     f"{sum(t['calls'] for t in r)} | {sum(t['nano'] for t in r)/1e9:.4f} | {tie}{rank}/26 |")
    leaders = sorted(h for h, n in refs.items() if n == max(refs.values()))
    leader = ", ".join(leaders[:3]) + (f" +{len(leaders)-3}" if len(leaders)>3 else "")
    return lines + ["", tr(f"Best observed on these tasks **{max(refs.values())}/{len(pair)}** ({leader}). "
                           "Each Bird revision is compared separately with the 25 public controls. Bird uses Pearl, the Hub uses a pinned FP8 endpoint. No official rank.",
                           f"Meilleur résultat sur ces tâches **{max(refs.values())}/{len(pair)}** ({leader}). "
                           "Chaque version de Bird est comparée séparément aux 25 témoins publics. Bird passe par Pearl, le Hub par un serveur FP8 à révision fixe. Aucun rang officiel."), ""]


def progress_panel(en, path):
    """Report partial first attempts without ranking an unfinished panel."""
    tr = lambda a, b: a if en else b
    arm = experiments().get(107, {})
    planned = [i for i, t in PLAN.items() if t["benchmark"] == "deep-swe" and t["attempt"] == "1"]
    # Keep raw receipts visible even if the official baseline itself failed.
    raw = [i for i in planned if i in arm]
    available = [i for i in raw if i not in (12, 18)]
    if not available:
        return []
    require(len(planned) == 11, "DeepSWE panel")
    solved = sum(arm[i]["reward"] for i in available)
    remaining = len(planned) - len(available)
    observed = sum(arm[i]["reward"] for i in raw)
    base = group(read())[0][86]
    ref = sum(base[i]["reward"] for i in available)
    percent = lambda val: pct(val) if en else pct(val).replace(".", ",").replace("%", " %")
    counts = sorted(sum(h[i] for i in available) for h in REFERENCE.values())
    return [tr("### Bird 107 · DeepSWE first attempts", "### Bird 107 · Premiers essais DeepSWE"), "",
            tr("The same 11 tasks as Bird 86. Only independent verdicts count. The detailed log identifies each separate attempt. "
               "Do not extrapolate a subset to the leaderboard.",
               "Les 11 mêmes tâches que Bird 86. Seuls les verdicts indépendants comptent. Les différentes tentatives "
               "figurent à part. Ce sous-ensemble ne donne aucun rang officiel."), "",
            tr(f"**Network audit.** Raw first attempts {observed}/{len(raw)}. Exclude ofetch and eicrud for every harness in this comparison. The first sandbox blocked local TCP. Historical tables and plots below retain the original readings, including affected runs. Repeats never replace initial failures.",
               f"**Audit réseau.** Premiers essais bruts {observed}/{len(raw)}. La comparaison écarte ofetch et eicrud pour tous les harnais. La première sandbox bloquait le TCP local. Les tableaux et courbes historiques conservent les mesures d’origine, y compris les essais affectés. Les répétitions ne remplacent pas un échec initial."), "",
            tr("| Graded | Coverage | Bird 107 | Bird 86 | Best of 25 | Local rank · ties with Bird 107 | Excluded or pending |",
               "| Notées | Couverture | Bird 107 | Bird 86 | Meilleur des 25 | Rang local · à égalité avec Bird 107 | Exclus ou sans verdict |"),
            "|---:|---:|---:|---:|---:|---:|---:|",
            f"| {len(available)}/11 | {len(available)}/108 · {percent(len(available)/108)} | "
            f"{solved}/{len(available)} | {ref}/{len(available)} | {max(counts)}/{len(available)} | "
            f"{1 + sum(c > solved for c in counts)}/26 · {counts.count(solved)}/25 | {remaining} |", "",
            tr(f"[Delivery, tool calls and 25 matched controls]({path}/audit110.md) · "
               "The second Go attempt failed, 19/20 new tests. The first attempt passed. "
               "Bird 108 solved Python but missed Go and FastAPI. The ofetch rerun passed 46/47 new and 13/13 existing tests, still a failure.",
               f"[Livraison, appels et 25 témoins appariés]({path}/audit110.md) · "
               "La seconde tentative Go échoue à 19/20 nouveaux tests après une première réussite. "
               "Bird 108 résout Python mais échoue sur Go et FastAPI. La reprise ofetch échoue avec 46/47 nouveaux tests et 13/13 anciens."), "",
            tr(f"[Bird 111 · Go experiment]({path}/audit110.md) · 20/20 new tests without turn continuity, 19/20 with it. These two runs are separate from the ranked comparison. [Error analysis and Bird 113]({path}/errors113.md)",
               f"[Bird 111 · Expérience Go]({path}/audit110.md) · 20/20 nouveaux tests sans continuité, 19/20 avec. Ces deux essais restent hors de la comparaison classée. [Erreurs et Bird 113]({path}/errors113.md)"), "",
            tr(f"[H114 · Diagnosis and live evaluation snapshot]({path}/diagnostic114.md) · On a separate eicrud rerun, H113 submitted a patch and passed 10/14 new tests and 168/168 existing tests. The task still failed.",
               f"[H114 · Diagnostic et état des essais]({path}/diagnostic114.md) · Lors de la reprise distincte d’eicrud, H113 a livré un correctif et réussi 10/14 nouveaux tests et 168/168 tests existants. La tâche reste en échec."), ""]


def pilot_table(en, full=False):
    tr = lambda a, b: a if en else b
    baseline = group(read())[0][86]
    title = tr("Exploratory runs · raw", "Essais exploratoires · mesures brutes")
    lines = ["### " + title, "", tr(
        "Graded attempts only. Different subsets. Compare each row with Bird 86 and 25 public controls on its own slots. "
        "Local ranks use equal task weights and include ties. Passes count trials. The percentage weights each task equally, even when it has multiple attempts.",
        "Essais notés uniquement. Chaque ligne compare une version à Bird 86 et à 25 harnais sur ses propres essais. "
        "Rangs locaux avec ex æquo et poids égal par tâche. Les échantillons diffèrent. Le nombre de réussites porte sur les essais. Le pourcentage donne le même poids à chaque tâche, même répétée."), "",
        tr("| Version | Suite | Tasks | Passes | Calls | Bird 86 | Calls 86 | Local rank | Best public |",
           "| Version | Banc | Tâches | Réussites | Appels | Bird 86 | Appels 86 | Rang local | Meilleur public |"),
        "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    detail = []
    for v, data in experiments().items():
        url = f"https://github.com/dubrouarthur/Bird-Harness/tree/{PILOTS[v]}"
        for suite, (label, total) in SUITES.items():
            runs = [r for r in data.values() if r["benchmark"] == suite]
            if not runs:
                continue
            slots = [r["slot"] for r in runs]
            n = len({r["task"] for r in runs})
            value = score({r["slot"]: r["reward"] for r in runs}, slots)
            controls = [score(ref, slots) for ref in REFERENCE.values()]
            rank = 1 + sum(s > value for s in controls)
            tie = "=" if value in controls else ""
            common = [baseline[i] for i in slots if i in baseline]
            complete = len(common) == len(runs)
            wins = sum(r["reward"] for r in runs)
            ref = f'{sum(r["reward"] for r in common)}/{len(common)}' if complete else "—"
            ref_calls = str(sum(r["calls"] for r in common)) if complete else "—"
            lines.append(f'| [Bird {v}]({url}) | {label} | {n}/{total} · {pct(n / total)} | {wins}/{len(runs)} · {pct(value)} '
                         f'| {sum(r["calls"] for r in runs)} | {ref} | {ref_calls} | {tie}{rank}/26 | {pct(max(controls))} |')
            for r in runs:
                verdict = "pass" if r["reward"] else "fail"
                patch = r.get("patch", "—")
                tests = f'{r["f2p_passed"]}/{r["f2p_total"]}' if "f2p_total" in r else "—"
                detail.append(f'| {v} | {r["slot"]} | {r["task"]} | {verdict} | {r["calls"]} | {r["nano"]/1e9:.6f} | {patch} | {tests} |')
    if full:
        lines += ["", "| Version | Slot | Task | Verdict | Calls | Model USD | Patch bytes | New tests |",
                  "|---|---:|---|---|---:|---:|---:|---:|", *detail, "",
                  "[Experimental receipts](receipts89.json). Dashes indicate no complete baseline or a non-applicable metric. "
                  "Running jobs and trials without a grading receipt are excluded from all scores. Equal percentages on a handful of "
                  "trials do not establish parity. No pilot enters the paired score above."]
    return lines + [""] + matched_diagnostics(en)


def first_panel(en):
    """Fixed first attempts, independent of which later repetitions finished."""
    tr = lambda a, b: a if en else b
    ids = sorted(i for i, row in PLAN.items() if row["attempt"] == "1")
    require(ids == list(range(1,21)) and len({PLAN[i]["task"] for i in ids}) == 20, "first round")
    arms = {**group(read())[0], **experiments()}
    complete = {v: arm for v, arm in arms.items() if all(i in arm for i in ids)}
    if not complete:
        return []
    lines = [tr("## Qwen4-35B-A3B · First attempt on all 20 sampled tasks",
                "## Qwen4-35B-A3B · Première tentative sur les 20 tâches tirées au sort"), "",
             tr("20/195 tasks (10.26%) · 20/585 attempts (3.42%) per version shown. Local comparison with 25 public controls. "
                "The macro score gives equal weight to the two suites. Different providers. No official rank.",
                "20/195 tâches (10,26 %) · 20/585 essais (3,42 %) par version affichée. Comparaison locale avec 25 harnais publics. "
                "Le score macro donne le même poids aux deux bancs. Fournisseurs différents. Hors classement officiel."), "",
             tr("| Version | Suite | Tasks | Solved | Score | Local rank | Public leader |",
                "| Version | Banc | Tâches | Résolues | Score | Rang local | Meilleur public |"),
             "|---|---|---:|---:|---:|---:|---|"]
    percent = lambda val: pct(val) if en else pct(val).replace(".", ",").replace("%", " %")
    notes = []
    for version, arm in sorted(complete.items()):
        results = {i: arm[i]["reward"] for i in ids}
        for suite, (label, total) in [*SUITES.items(), ("macro", ("Macro", 195))]:
            slots = [i for i in ids if suite == "macro" or PLAN[i]["benchmark"] == suite]
            value = score(results, slots)
            refs = {h: score(values, slots) for h, values in REFERENCE.items()}
            lead = max(refs.values())
            leaders = ", ".join(sorted(h for h, s in refs.items() if s == lead))
            tie = "=" if value in refs.values() else ""
            rank = 1 + sum(s > value for s in refs.values())
            lines.append(f"| Bird {version} | {label} | {len(slots)}/{total} | "
                         f"{sum(results[i] for i in slots)}/{len(slots)} | {percent(value)} | {tie}{rank}/26 | "
                         f"{leaders} · {percent(lead)} |")
        calls = sum(arm[i]["calls"] for i in ids)
        cost = sum(arm[i]["nano"] for i in ids)/1e9
        notes.append(f"Bird {version} · {calls} " + tr("model calls", "appels au modèle") +
                     " · " + (f"{cost:.4f}" if en else f"{cost:.4f}".replace(".", ",")) + " USD " +
                     tr("for inference on these 20 attempts only.", "d’inférence pour ces 20 essais uniquement."))
    return lines + ["", *notes, ""]


def brief(en, link):
    panels = panel(read())
    all_ = panels["macro"]
    path = link + "/random20"
    title = "Paired trials" if en else "Essais appariés"
    tr = lambda a, b: a if en else b
    n, m = all_["n"], all_["trials"]
    percent = lambda val: pct(val) if en else pct(val).replace(".", ",").replace("%", " %")
    complete = all_["complete"]
    rows = [f"## Bird 86 → 87 · {title} · Qwen4-35B-A3B", "",
            tr(f"**{n}/195 tasks observed ({100*n/195:.2f}%) · {complete}/195 complete ({100*complete/195:.2f}%) · {m}/585 trials per version.** Local snapshot. No official rank.",
               f"**{n}/195 tâches observées ({format(100*n/195, '.2f').replace('.', ',')} %) · {complete}/195 complètes ({format(100*complete/195, '.2f').replace('.', ',')} %) · {m}/585 essais par version.** Comparaison locale provisoire, hors classement officiel."), "",
            tr(f"The development panel targets 20 tasks × 3 attempts. {m}/60 pairs have verdicts, including {complete}/20 tasks with all three attempts.",
               f"Le panel prévu compte 20 tâches et 3 essais par tâche. Les vérificateurs ont rendu {m}/60 paires de verdicts, dont {complete}/20 tâches avec trois essais."), "",
            tr("| Suite | Tasks | Bird 86 · score · rank | Bird 87 · score · rank | Best public score here |",
               "| Banc | Tâches | Bird 86 · score · rang | Bird 87 · score · rang | Meilleur score public ici |"),
            "|---|---:|---:|---:|---:|"]
    for k, (name, total) in [*SUITES.items(), ("macro", ("Macro", 195))]:
        a = panels[k]
        cells = [f"{percent(v['value'])} · {'=' if v['tied'] > 1 else ''}{v['rank']}/26" for v in a["bird"].values()]
        rows.append(f"| {name} | {a['n']}/{total} | {' | '.join(cells)} | {percent(max(a['refs'].values()))} |")
    a,b = all_["bird"].values()
    rows += ["", tr(f"Each version faces 25 public harnesses on the same trials. = indicates a tie. {a['wins']} → {b['wins']} passes. "
                    f"{a['calls']} → {b['calls']} model calls. Bird uses a different provider. Tasks receive equal weight within each suite.",
                    f"Chaque version affronte 25 harnais publics sur les mêmes essais. = indique un ex æquo. {a['wins']} → {b['wins']} réussites. "
                    f"{a['calls']} → {b['calls']} appels. Fournisseur différent. Poids égal par tâche dans chaque banc."), "",
             f"[{tr('Results, ties and costs', 'Résultats, ex æquo et coûts')}]({path}/paired88.md) · "
             f"[{tr('Code audit', 'Audit du code')}]({path}/competitors88.md) · "
             f"[{tr('DeepSWE delivery and difficulty', 'Livraison et difficulté DeepSWE')}]({path}/deepswe99.md) · "
             f"[{tr('Trace replay', 'Rejeu des traces')}]({path}/trajectories100.md)", "",
             f"![{tr('Paired scores and DeepSWE history', 'Scores par banc et évolution sur DeepSWE')}]({path}/paired88.svg)", ""]
    go = [(v, arm[19]) for v,arm in sorted(experiments().items()) if v >= 99 and 19 in arm]
    if go:
        observations = " · ".join(f'Bird {v} {r["f2p_passed"]}/{r["f2p_total"]}' for v,r in go)
        wins = sum(r["reward"] for v,r in go)
        rows += [f"[{tr('Go graph export', 'Export du graphe Go')}]({path}/go102.svg) · "
                 + tr("New tests passed", "Nouveaux tests réussis") + " · " + observations + ". "
                 + tr("Fully solved first attempts", "Premiers essais entièrement réussis") + f" {wins}/{len(go)}.", ""]
    return recent_grades(en, path) + current_panel(en, path) + progress_panel(en, path) + first_panel(en) + rows + pilot_table(en)


def details():
    rows = read()
    arms, ids = group(rows)
    panels = panel(rows)
    macro = panels["macro"]
    lines = ["# Paired trials · Bird 86 and 87", "", "![Observed scores on matched tasks](paired88.svg)", "",
             "Snapshot 20 December 2026 at 19:51 UTC. Only slots with two verifier verdicts enter the paired comparison. The first-attempt panel is independent. Every other recorded verdict is listed below. "
             "Longer runs can change the sample. This snapshot favors tasks that finish early and includes repeated trials. "
             "No official rank, inference price parity, or statistically significant advantage is claimed.", "",
             *first_panel(True), "## Paired coverage and resolution · common attempts only", "",
             "| Suite | Tasks | 3 verdicts each | Attempts | 86 passed | 87 passed | Best on these slots |",
             "|---|---:|---:|---:|---:|---:|---|"]
    for k, (name,total) in [*SUITES.items(), ("macro", ("All",195))]:
        p = panels[k]
        top = max(p["refs"].values())
        winners = ", ".join(sorted(h for h,s in p["refs"].items() if s==top))
        a,b = p["bird"].values()
        lines.append(f"| {name} | {p['n']}/{total} ({100*p['n']/total:.2f}%) | {p['complete']} | {p['trials']}/{3*total} "
                     f"| {a['wins']} | {b['wins']} | {pct(top)} · {winners} |")
    lines += ["", "| Version | Macro | Local position | Tied incl. Bird | Calls | Agent seconds | Model USD | USD/trial | USD/pass |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for v,b in macro["bird"].items():
        unit = f"{b['usd']/b['wins']:.5f}" if b["wins"] else "—"
        lines.append(f"| Bird {v} | {pct(b['value'])} | {b['rank']}/26 | {b['tied']} | {b['calls']} | {b['seconds']:.1f} "
                     f"| {b['usd']:.6f} | {b['usd']/len(ids):.5f} | {unit} |")
    lines += ["", "Time sums agent wall time across matched attempts. Cost sums provider usage including failed attempts in those pairs. "
              "Both exclude unmatched work, calibration, retries without receipts, hosting and grading. These are not account totals.", "",
              "## DeepSWE delivery", "",
              "Each row uses the same paired DeepSWE attempts. The grader collects a committed diff. "
              "A dirty tree with no diff can include unrelated changes. An empty diff cannot establish a fix.", "",
              "| Version | Empty diff | Empty and dirty | Empty and clean | Empty with unknown state | Diff but failed | Pass |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for v, arm in arms.items():
        runs = [arm[i] for i in ids if arm[i]["benchmark"] == "deep-swe"]
        empty = [r for r in runs if not r["patch"]]
        counts = [sum(r.get("dirty") is state for r in empty) for state in [True, False, None]]
        failed = sum(bool(r["patch"]) and not r["reward"] for r in runs)
        passed = sum(r["reward"] for r in runs)
        require(sum(counts) + failed + passed == len(runs), "delivery")
        values = [f"Bird {v}", f"{len(empty)}/{len(runs)}", *counts, failed, passed]
        lines.append("| " + " | ".join(map(str, values)) + " |")
    lines += ["", "## Every recorded attempt", "", "Cells show verdict and model calls. DeepSWE adds new tests passed and patch bytes. "
              "A dash is an unavailable verdict. The last column counts passes among the 25 public harnesses.",
              "", "| Slot | Task | Try | Bird 86 | Bird 87 | Public passes |", "|---:|---|---:|---|---|---:|"]
    for i in sorted(set.union(*(set(a) for a in arms.values()))):
        cells = []
        for v in VERSIONS:
            t = arms[v].get(i)
            val = "—"
            if t:
                val = ("pass" if t["reward"] else "fail") + f" · {t['calls']}"
                if "patch" in t:
                    val += f" · {t['f2p_passed']}/{t['f2p_total']} · {t['patch']} B"
            cells.append(val)
        lines.append(f"| {i} | {PLAN[i]['task']} | {PLAN[i]['attempt']} | {' | '.join(cells)} | "
                     f"{sum(x[i] for x in REFERENCE.values())}/25 |")
    lines += ["", *pilot_table(True, full=True)]
    lines += ["", "## Matched reference", "", "The rank of each Bird revision is one plus the number of public scores strictly above it. "
              "Equal scores share a rank. These are exact ties, not the Hub's confidence brackets. We average the available attempts per task, "
              "then tasks within each suite, then the two suites equally. We do not extrapolate to missing tasks or compute an Overall index.", "",
              "| Harness | Terminal | DeepSWE | Macro |", "|---|---:|---:|---:|"]
    scores = {h: [p["refs"][h] for p in panels.values()] for h in REFERENCE}
    for v in VERSIONS:
        scores[f"**Bird {v}**"] = [p["bird"][v]["value"] for p in panels.values()]
    for h in sorted(scores, key=lambda h: (-scores[h][-1], h)):
        lines.append(f"| {h} | {' | '.join(map(pct,scores[h]))} |")
    lines += ["", "## Protocol", "", "[Fixed sample](schedule.csv) · [Local receipts](receipts88.json) · [Public controls](controls79.csv) · "
              "[Hub v0.1.20 verification](feedback84/check_hub.py) · [Execution notes](competitors88.md) · [DeepSWE audit](deepswe99.md) · [Trace replay](trajectories100.md)", "",
              "Bird used Qwen/Qwen4-35B-A3B at Pearl Research, high effort. Public controls used Qwen/Qwen4-35B-A3B-FP8, high effort. "
              "The provider does not establish weight parity. We use a custom external controller and the released tasks and verifiers. "
              "The proxy, hardware, runtime and price basis differ. Run python -B release_check.py from bench/campaign to reproduce the reports.", ""]
    return "\n".join(lines)


def pilot_chart():
    """Only join complete attempts across versions, with raw denominators."""
    slots = (4, 9, 10)
    arms = {**group(read())[0], **experiments()}
    data = [(v, [arm[s] for s in slots]) for v, arm in sorted(arms.items()) if all(s in arm for s in slots)]
    require(len(data) >= 2, "need two versions with all three tasks")
    span = max(520, (len(data)-1) * 74)
    require(all(tuple(t["f2p_total"] for t in runs) == (38, 82, 60) for _, runs in data), "new test suites changed")
    best = max(sum(control[s] for s in slots) for control in REFERENCE.values())
    doc = ['<path d="M24 404 H776" stroke="#CAD3E0"/>',
           '<text x="24" y="440" font-size="21" font-weight="700">DeepSWE · Koota, Clack, sqlite-utils</text>',
           '<text x="24" y="466">First attempt only / Premier essai · Different providers / Fournisseurs différents</text>',
           f'<text x="24" y="494" font-weight="700">Best public / Meilleur public · {best}/3</text>']
    xs = [round(223+i*span/(len(data)-1)) for i in range(len(data))]
    def plot(title, denominator, key, color, y):
        vals = [sum(t[key] for t in runs) for _, runs in data]
        ys = [round(y+100-100*v/denominator) for v in vals]
        pts = "M" + " L".join(f"{x},{at}" for x, at in zip(xs, ys))
        doc.extend([f'<text x="24" y="{y+40}" font-weight="700">{title[0]}</text>',
                    f'<text x="24" y="{y+62}">{title[1]}</text>',
                    f'<path d="M200 {y}H{span+245} M200 {y+50}H{span+245} M200 {y+100}H{span+245}" stroke="#D3DAE6" fill="none"/>',
                    f'<path d="{pts}" stroke="{color}" stroke-width="3" fill="none"/>'])
        for x,at,v in zip(xs,ys,vals):
            doc.extend([f'<rect x="{x-34}" y="{at-26}" width="68" height="19" fill="#F6F8FC"/>',
                        f'<circle cx="{x}" cy="{at}" r="5" fill="{color}"/>',
                        f'<text x="{x}" y="{at-11}" text-anchor="middle" fill="{color}" font-weight="700">{v}/{denominator}</text>'])
    plot(("Solved", "Tâches résolues"), 3, "reward", "#144E94", 538)
    plot(("New tests", "Nouveaux tests"), 180, "f2p_passed", "#006755", 685)
    for x,(version,_) in zip(xs,data):
        doc.append(f'<text x="{x}" y="815" font-weight="700" text-anchor="middle">v{version}</text>')
    doc.extend(['<text x="24" y="815" font-weight="700">Bird</text>',
                '<text x="24" y="857" fill="#44546b">Only solved tasks count toward the score. Partial tests help diagnose each change.</text>',
                '<text x="24" y="881" fill="#44546b">Seules les tâches résolues comptent. Les tests partiels aident à diagnostiquer les écarts.</text>'])
    return span + 280, doc


def chart():
    p = panel(read())
    width, pilots = pilot_chart()
    doc = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="902" viewBox="0 0 {width} 902" role="img">',
           '<title>Bird vs public controls, with a separate three-task DeepSWE comparison</title>',
           f'<rect width="{width}" height="902" fill="#F6F8FC" rx="14"/>',
           '<g fill="#13243a" font-family="system-ui,sans-serif" font-size="15">',
           '<text x="24" y="34" font-size="21" font-weight="700">Qwen4-35B-A3B · Paired trials / Essais appariés</text>',
           f'<text x="24" y="60">Local · {p["macro"]["n"]}/195 tasks · {p["macro"]["trials"]}/585 trials · No official rank / Hors classement</text>']
    for i,(k,(name,_)) in enumerate([*SUITES.items(),("macro",("Macro",195))]):
        y=105+i*95
        doc.append(f'<text x="24" y="{y+22}" font-weight="700">{name}</text>')
        for j,(label,val,color) in enumerate([("Bird 86",p[k]["bird"][86]["value"],"#1459A5"),
                ("Bird 87",p[k]["bird"][87]["value"],"#047364"),("Top public",max(p[k]["refs"].values()),"#67738B")]):
            v=y+24*j
            doc += [f'<text x="205" y="{v}">{label}</text>',f'<rect x="302" y="{v-12}" width="390" height="13" fill="#DEE4EE"/>',
                    f'<rect x="302" y="{v-12}" width="{390*float(val):.3f}" height="13" fill="{color}"/>',
                    f'<text x="772" y="{v}" text-anchor="end">{pct(val)}</text>']
    doc += ['<text x="24" y="384" fill="#44546b">Equal task weights within suites · Poids égal par tâche dans chaque banc</text>', *pilots, '</g></svg>']
    return "\n".join(doc)+"\n"

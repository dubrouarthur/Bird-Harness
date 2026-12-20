"""Public score snapshots. Count coverage only after all three independent grades."""
import csv
import re
from collections import Counter, defaultdict
from decimal import Decimal as D
from pathlib import Path

from random20 import draw

HERE = Path(__file__).parent
FIELDS = "slot benchmark task attempt revision status calls usd seconds".split()


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected public fields")
        return list(reader)


def summarize(rows, revision):
    draw.check()
    with (HERE / "schedule.csv").open() as f:
        planned = {r["slot"]: r for r in csv.DictReader(f)}
    seen = set()
    grouped = defaultdict(list)
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Invalid snapshot")
    for row in rows:
        key = row["slot"]
        if (key in seen or key not in planned or any(row[k] != v for k, v in planned[key].items())
                or row["revision"] != revision or row["status"] not in {"pass", "fail", "infra"}):
            raise ValueError("Wrong task, duplicate, unmatched code or invalid result")
        seen.add(key)
        for k in ("calls", "usd", "seconds"):
            if not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,9})?", row[k]) or (k == "calls" and "." in row[k]):
                raise ValueError("Invalid receipt")
            if row["status"] != "infra" and D(row[k]) <= 0:
                raise ValueError("No receipt for model trial")
        grouped[row["benchmark"]].append(row)
    result = {}
    for bench, (size, target) in draw.SIZES.items():
        valid = [r for r in grouped[bench] if r["status"] != "infra"]
        complete = {name for name, n in Counter(r["task"] for r in valid).items() if n == 3}
        wins = sum(r["status"] == "pass" for r in valid)
        result[bench] = dict(size=size, target=target, covered=len(complete), graded=len(valid), wins=wins,
                             infra=len(grouped[bench]) - len(valid), rate=D(wins)/len(valid) if valid else None)
    all_done = all(r["covered"] == r["target"] for r in result.values())
    merged = {k: sum(r[k] for r in result.values()) for k in ("size", "target", "covered", "graded", "wins", "infra")}
    merged["rate"] = sum(r["rate"] for r in result.values()) / 2 if all_done else None
    result["overall"] = merged
    return result


def task_means(rows):
    """Hub cell weighting. This diagnostic never changes the frozen trial denominator or rank."""
    tasks = defaultdict(lambda: defaultdict(list))
    seen = set()
    for row in rows:
        identity = row["benchmark"], row["task"], row["attempt"]
        if (identity in seen or identity[0] not in draw.SIZES or row["attempt"] not in {"1", "2", "3"}
                or row["status"] not in {"pass", "fail", "infra"}):
            raise ValueError("Invalid trial in task mean")
        seen.add(identity)
        if row["status"] != "infra":
            tasks[identity[0]][identity[1]].append(row["status"] == "pass")
    result = {}
    for bench in draw.SIZES:
        group = tasks[bench]
        result[bench] = (sum(D(sum(v)) / len(v) for v in group.values()) / len(group)
                         if group else None)
    if all(v is not None for v in result.values()):
        result["overall"] = sum(result.values()) / len(result)
    else:
        result["overall"] = None
    return result


def entries():
    with (HERE / "versions.csv").open() as f:
        records = list(csv.DictReader(f))
    if not records or len({r["series"] for r in records}) != len(records):
        raise ValueError("Missing or repeated version")
    for item in records:
        if not re.fullmatch(r"[1-9][0-9]{0,4}", item["series"]):
            raise ValueError("Invalid series")
        yield item["series"], summarize(read(HERE / f'trials{item["series"]}.csv'), item["revision"])


def remaining_ranks(summary, key, controls):
    """Bounds only. No imputed score enters the table or paired comparison."""
    if key == "overall":
        _, _, high, low = bounds(summary, controls)
        return high, low
    row = summary[key]
    n = 3 * row["target"]
    won, graded = row["wins"], row["graded"]
    if not 0 <= won <= graded <= n or not n:
        raise ValueError("Inconsistent attempts")
    best, worst = D(won+n-graded)/n, D(won)/n
    scores = controls[key].values()
    return 1+sum(s > best for s in scores), 1+sum(s > worst for s in scores)


def pending_position(summary, key, controls, en):
    first, last = remaining_ranks(summary, key, controls)
    if first == last:
        label = "Fixed " if en else "Place fixée · "
        return label + f"{first}/{len(controls[key])+1}"
    span = f"{first}–{last}"
    return ("Bounds " if en else "Bornes ") + f"{span}/{len(controls[key])+1}"


def table(en, link):
    tr = lambda a, b: a if en else b
    def pct(number):
        s = f"{100 * number:.2f}"
        return (s if en else s.replace(".", ",")) + " %"
    results = list(entries())
    series, current = results[-1]
    from twelve.leaderboard import DISPLAY
    refs = reference()
    names = ["Terminal-Bench 2.1", "DeepSWE 1.1", tr("**Overall**", "**Ensemble**")]
    from random20.live79 import brief as live_brief
    lines = live_brief(en, link) + [tr(f"### Bird {series} · random evaluation", f"### Bird {series} · évaluation aléatoire"), "",
             tr("| Benchmark | Drawn | Completed tasks | Graded trials | Bird | Rank | Leader on this draw |",
                "| Banc | Tirage | Tâches couvertes | Essais notés | Bird | Rang | Meilleur sur le tirage |"),
             "|---|---:|---:|---:|---:|---:|---|"]
    for name, (key, r) in zip(names, current.items(), strict=True):
        group = refs[key]
        leader = max(group.values())
        winner = ", ".join(sorted(DISPLAY[h] for h in group if group[h] == leader))
        score = pct(r["rate"]) if r["rate"] is not None else "—"
        if r["graded"] and key != "overall":
            score = f"{r['wins']}/{r['graded']} · {score}"
        rank = pending_position(current, key, refs, en)
        if r["covered"] == r["target"]:
            rank = ("=" if r["rate"] in group.values() else "") + str(1 + sum(v>r["rate"] for v in group.values())) + f"/{len(group)+1}"
        lines.append(f"| {name} | {r['target']}/{r['size']} · {pct(D(r['target'])/r['size'])} | "
                     f"{r['covered']}/{r['size']} · {pct(D(r['covered'])/r['size'])} | "
                     f"{r['graded']}/{r['target']*3} | {score} | {rank} | {winner} · {pct(leader)} |")
    infra = current["overall"]["infra"]
    note = tr(f"This snapshot excludes {infra} infrastructure incidents.",
              f"Incidents techniques exclus à cette étape · {infra}.")
    if (HERE / f"incidents{series}.csv").exists() and (infra or (HERE / f"incidents{series}.csv").read_text().count("\n")>1):
        from random20.diagnostics import incidents
        events = incidents(series, read(HERE / f"trials{series}.csv"))
        replaced = sum(int(r["replaced"]) for r in events)
        url = f"{link}/random20/incidents{series}.csv"
        note = tr(f"[Excluded technical incidents]({url}) · {replaced} replaced, {infra} unresolved.",
                  f"[Incidents techniques exclus]({url}) · {replaced} remplacés, {infra} en attente.")
        lost = sum(r["source"] == "replacement" and r["stop"] == "controller_lost" for r in events)
        if lost:
            maximum = current["overall"]["target"] * 3 - lost
            note = tr(f"[Technical incidents]({url}) · {replaced} retried, {lost} closed without a grade, "
                      f"{infra-lost} pending. At most {maximum} grades.",
                      f"[Incidents techniques]({url}) · {replaced} reprises, {lost} clôtures sans verdict, "
                      f"{infra-lost} en attente. Au plus {maximum} verdicts.")
            if infra == lost:
                note = tr(f"Series closed at {maximum}/60 grades. [Technical incidents]({url}) · {replaced} retries, "
                          f"{lost} missing verdicts after controller loss. No further reruns.",
                          f"Série close à {maximum}/60 verdicts. [Incidents techniques]({url}) · {replaced} reprises, "
                          f"{lost} verdicts manquants après interruption du contrôleur. Aucune nouvelle tentative prévue.")
        if any(D(r["reserved_usd"]) for r in events):
            note += tr(" Inference charges are incomplete. No cost or combined ranking.",
                       " Les coûts d’inférence restent incomplets. Aucun classement par coût ou score combiné.")
    lines += ["", tr("Rank bounds assume every missing trial succeeds or every missing trial fails. These are limits on this sample, not a forecast. Each reference has three trials per task.",
                     "Les bornes indiquent les places possibles si tous les essais manquants réussissent ou échouent. Elles ne prédisent aucun rang. Chaque référence a trois essais par tâche."), "",
              tr("A task requires three verdicts, including failures. A final score requires all 60 grades. The final score weights both suites equally.",
                     "Trois verdicts, échecs compris, rendent une tâche comparable. Un score final exige 60 verdicts. Chaque banc pèse 50 % du score final.") + " " + note,
              "", tr(f"[Comparison]({link}/random20/scores.md) · [Git audit and pilots]({link}/random20/experiments.md) · [Frozen draw]({link}/random20/) · [40-task plan]({link}/random40/) · [Bird {series} receipts]({link}/random20/trials{series}.csv) · Independent runs on Hugging Face. No official rank.",
                     f"[Comparaison]({link}/random20/scores.md) · [Audit Git et variantes]({link}/random20/experiments.md) · [Tirage figé]({link}/random20/) · [Tirage élargi]({link}/random40/) · [Essais Bird {series}]({link}/random20/trials{series}.csv) · Mesures indépendantes sur Hugging Face. Aucun rang officiel."), ""]
    from random20 import paired
    lines.extend(paired.latest(en))
    from random20 import complete
    lines.extend(complete.brief(en))
    from random20 import reliability
    lines.extend(reliability.brief(en, link))
    if series == "52":
        lines.extend([tr(
            f"[DeepSWE sampling]({link}/rotation/difficulty.md) · Bird 52 solved 0/31 scored attempts, with two infrastructure gaps. "
            "The Hub's 25 harnesses average 52.97% on those 11 tasks and 51.99% on all 108. "
            f"[Eight harnesses, 264 public traces]({link}/random20/sessions76.md) · [Offline 77 → 78]({link}/random20/sessions78.md) · "
            "123 → 10 simulated requests on a repeated search. "
            f"[Offline 78 → 79]({link}/random20/sessions79.md) · 27.26% fewer estimated input tokens over 12 scripted paths. No new Qwen score.",
            f"[Difficulté DeepSWE]({link}/rotation/difficulty.md) · Bird 52 obtient 0/31, avec deux incidents. "
            "Les 25 harnais du Hub obtiennent 52,97 % sur ces 11 tâches et 51,99 % sur les 108. "
            f"[Huit harnais, 264 journaux publics]({link}/random20/sessions76.md) · [Hors ligne, 77 → 78]({link}/random20/sessions78.md) · "
            "123 → 10 requêtes simulées sur une boucle de recherche. "
            f"[Hors ligne, 78 → 79]({link}/random20/sessions79.md) · 27,26 % de jetons d’entrée estimés en moins sur 12 parcours scriptés. Aucun nouveau score Qwen."), ""])
        lines.extend([tr(
            f"[Experiments 72 and 73]({link}/random20/sessions73.md) · Qwen passed three synthetic Git checks in 42 calls. "
            "In scripted sessions, Bird 73 recognized 5/5 positive reports, up from 0/5. No new leaderboard score.",
            f"[Expériences 72 et 73]({link}/random20/sessions73.md) · Qwen réussit les trois contrôles Git synthétiques en 42 appels. "
            "En simulation, Bird 73 reconnaît 5/5 bilans positifs, contre 0/5 auparavant. Le classement reste inchangé."), ""])
        rates = task_means(read(HERE / f"trials{series}.csv"))
        cell, mean = pct(rates["terminal-bench-2.1"]), pct(rates["overall"])
        lines.extend([tr(
            f"[Equal weight per task]({link}/random20/method72.md) · Terminal {cell} across 9 tasks, DeepSWE 0% across 11. "
            f"Descriptive macro {mean} with missing trials. Bird 52 scored 19.05% on the 16 complete matched tasks. "
            "No official rank. Prototype 72 is evaluated separately.",
            f"[Même poids par tâche]({link}/random20/method72.md) · Terminal {cell} sur 9 tâches, DeepSWE 0 % sur 11. "
            f"Macro descriptive {mean} avec essais manquants. Bird 52 obtient 19,05 % sur les 16 tâches complètes communes. "
            "Aucun rang officiel. Le prototype 72 est évalué séparément."), ""])
        lines.extend([tr(f"[Offline · 70 → 71]({link}/random20/idle-review.md) · Five targeted reminders in simulation. [Fixed Git tests]({link}/random20/controls71.csv) · 32/32 branch decisions unchanged. [69 → 70]({link}/random20/read-index.md) · 7.20% fewer local input tokens over 444 paired sends. No new Qwen verdicts.",
                         f"[Hors ligne · 70 → 71]({link}/random20/idle-review.md) · Cinq rappels ciblés en simulation. [Tests Git fixes]({link}/random20/controls71.csv) · 32/32 décisions de branche inchangées. [69 → 70]({link}/random20/read-index.md) · 7,20 % de jetons d’entrée en moins sur 444 envois comparés localement. Aucun nouveau verdict Qwen."), ""])
        lines.extend([tr(f"[Verification · 67 → 68 → 69]({link}/random20/verification.md) · Incorrect claims without a caveat fell from 8 to 4 to 4 out of 12 scripted partial fixes. All three builds still committed 8/12. No new Qwen score.",
                         f"[Vérification · 67 → 68 → 69]({link}/random20/verification.md) · Sur 12 corrections partielles simulées, les affirmations sans réserve passent de 8 à 4 puis 4. Les trois versions livrent encore 8/12 corrections partielles. Aucun nouveau score Qwen."), ""])
        lines.extend([tr(f"[DeepSWE delivery]({link}/random20/delivery-comparison.md) · On nine complete tasks, Bird 52 solved 0/27 trials (26/26), DeepSeek Harness 20/27. Local comparison.",
                         f"[Livraison DeepSWE]({link}/random20/delivery-comparison.md) · Sur neuf tâches complètes, Bird 52 réussit 0/27 essais (26/26), DeepSeek Harness 20/27. Comparaison locale."), "",
                      tr(f"[Qwen pilots, outside the draw]({link}/random20/pilot-comparison.md) · Bird 52 and 57 each solved 0/3 matched DeepSWE trials. Inference cost rose from $0.0365 to $0.6676. Three other 57 trials had infrastructure issues.",
                         f"[Pilotes Qwen hors tirage]({link}/random20/pilot-comparison.md) · Bird 52 et 57 réussissent chacun 0/3 essais DeepSWE comparables. L’inférence passe de 0,0365 à 0,6676 USD. Trois autres essais de la 57 sont restés sans verdict."), "",
                      tr(f"[Qwen Git checks · 58 → 67]({link}/random20/pilot-comparison.md) · 3/3 → 3/3, 52 → 47 model calls on three synthetic tasks. [Offline tests and limitations]({link}/random20/experiments.md). The four interrupted DeepSWE runs for 58 and 67 have no grades.",
                         f"[Contrôles Git avec Qwen · 58 → 67]({link}/random20/pilot-comparison.md) · 3/3 → 3/3, 52 → 47 appels sur trois tâches synthétiques. [Tests hors ligne et limites]({link}/random20/experiments.md). Les quatre essais DeepSWE interrompus des versions 58 et 67 restent sans verdict."), ""])
    return lines


def reference():
    from twelve.leaderboard import DISPLAY

    selection = draw.draw(draw.inventory())
    scores = {}
    for bench, (size, count) in draw.SIZES.items():
        with (HERE.parent / f"qwen-{bench}.csv").open() as f:
            data = list(csv.DictReader(f))
        if (len(data) != size or len({r["task"] for r in data}) != size
                or set(data[0]) != {"task", *DISPLAY}):
            raise ValueError("Wrong set of public controls")
        items = [r for r in data if (bench, r["task"]) in selection]
        if len(items) != count:
            raise ValueError("Missing selected task")
        for r in items:
            if any(r[h] not in {"0", "1", "2", "3"} for h in DISPLAY):
                raise ValueError("Incomplete public control")
        scores[bench] = {h: D(sum(int(r[h]) for r in items)) / (count*3) for h in DISPLAY}
    scores["overall"] = {h: sum(pool[h] for pool in scores.values()) / 2 for h in DISPLAY}
    return scores


def bounds(summary,controls):
    """Extremes only, never estimate or replace an ungraded attempt."""
    values = {}
    for key, row in summary.items():
        if key == "overall":
            continue
        n = 3*row["target"]
        values[key] = (D(row["wins"])/n, D(row["wins"] + n - row["graded"])/n)
    low, high = (sum(pair[i] for pair in values.values())/len(values) for i in (0, 1))
    refs = controls["overall"]
    return low, high, 1 + sum(r > high for r in refs.values()), 1 + sum(r > low for r in refs.values())


def report():
    from twelve.leaderboard import DISPLAY

    controls = reference()
    out = ["# Résultats du tirage fixe de 20 tâches", "",
           "![Avancement, scores et positions par version](progression-fr.svg)", "", "[English chart](progression-en.svg)", "",
           "Chaque version conserve les mêmes 9 tâches de terminal et 11 tâches de dépôt, trois fois chacune. "
           "Le taux provisoire utilise les essais notés, échecs compris. Le tableau comparatif attend trois verdicts par tâche. "
           "Les bornes supposent tous les essais manquants réussis, puis tous échoués. Aucun essai manquant ne contribue au taux observé.", "",
           "| Série | Banc | Couverture | Réussis / notés | Taux | Position indicative | Meilleur score public sur le tirage |",
           "|---|---|---:|---:|---:|---:|---|"]
    def fmt(x):
        return f"{100*x:.2f} %".replace(".", ",") if x is not None else "—"
    for series, summary in entries():
        for name, row in summary.items():
            ref = controls[name]
            best = max(ref.values())
            winner = ", ".join(sorted(DISPLAY[h] for h in ref if ref[h] == best))
            rank = pending_position(summary, name, controls, False)
            rate = row["rate"]
            if row["covered"] == row["target"]:
                rank = ("=" if rate in ref.values() else "") + str(1 + sum(r > rate for r in ref.values())) + "/26"
            value = f"{row['wins']}/{row['graded']}" if row["graded"] else "—"
            if name == "overall":
                name, value = "Macro", "—"
            out.append(f"| [Bird {series}](trials{series}.csv) | {name} | {row['covered']}/{row['size']} · "
                       f"{fmt(D(row['covered'])/row['size'])} | {value} | {fmt(rate)} | {rank} | {fmt(best)} · {winner} |")
    out += ["", "Chaque position insère Bird parmi 25 harnais sur les mêmes tâches, avant arrondi. Le signe = indique "
            "une égalité. La macro fait la moyenne des deux taux. Les résultats publics proviennent des archives "
            "[Terminal-Bench](../qwen-terminal-bench-2.1.csv) et [DeepSWE](../qwen-deep-swe.csv) de Harness Hub 0.1.19. "
            "Les essais de Bird passent par Pearl Research et les sandboxes Hugging Face, avec un contrôleur indépendant. "
            "Les mesures ne constituent pas un classement officiel.", "", "[Méthode](README.md) · [Calendrier](schedule.csv)", ""]
    from random20 import paired
    out.extend(["### Sensibilité aux tentatives manquantes", "",
                "Chaque tâche pèse autant que les autres dans son banc, même si elle a moins de trois verdicts. "
                "La moyenne des deux bancs reste descriptive. Elle ne modifie ni le dénominateur initial ni le rang. "
                "[Audit de la méthode et prototype 72](method72.md) · [Sessions et correctifs 73](sessions73.md) · [Analyse de huit harnais](sessions76.md) · [Répétitions](sessions78.md) · [Contexte et Git](sessions79.md) · [Difficulté et rotation](../rotation/difficulty.md)", "",
                "| Version | Terminal par tâche | DeepSWE par tâche | Moyenne des bancs |",
                "|---|---:|---:|---:|"])
    for series, _ in entries():
        rates = task_means(read(HERE / f"trials{series}.csv"))
        out.append(f"| Bird {series} | {fmt(rates['terminal-bench-2.1'])} | "
                   f"{fmt(rates['deep-swe'])} | {fmt(rates['overall'])} |")
    out.append("")
    out.extend(paired.report())
    from random20 import complete
    out.extend(complete.report())
    from random20 import reliability
    out.extend(reliability.report())

    out += ["[Contrôles Git et prototypes](experiments.md)", "", "### Combien de changements sont arrivés au vérificateur de dépôts ?", ""]
    from random20.diagnostics import details, read as checked
    for series, summary in entries():
        rows = read(HERE / f"trials{series}.csv")
        proof = checked(series, rows)
        repo = [r for r in proof.values() if r["patch_bytes"] != ""]
        empty = sum(int(r["patch_bytes"]) == 0 for r in repo)
        failed = sum(r["stop"] == "empty_output" for r in repo)
        stalled = sum(r["stop"] == "no_progress" for r in repo)
        if repo:
            out += [f"**Bird {series}** · {len(repo)-empty}/{len(repo)} correctifs non vides. "
                    f"{empty} comparaisons Git vides. Sur l’ensemble des tentatives de dépôt, "
                    f"les sorties inexploitables représentent {failed}/{len(repo)} essais et les arrêts pour absence de progrès {stalled}/{len(repo)}.", ""]
            out += ["| Diff Git | Essais | Nouveaux tests réussis | Anciens tests préservés | Essais avec régression |",
                    "|---|---:|---:|---:|---:|"]
            for changed, label in ((True, "Non vide"), (False, "Vide")):
                group = [r for r in repo if bool(int(r["patch_bytes"])) == changed]
                if not group:
                    continue
                new = sum(int(r["passed"]) for r in group)
                total = sum(int(r["total"]) for r in group)
                kept = sum(int(r["preserved"]) for r in group)
                old = sum(int(r["regressions_total"]) for r in group)
                regressed = sum(int(r["preserved"]) < int(r["regressions_total"]) for r in group)
                out.append(f"| {label} | {len(group)} | {new}/{total} | {kept}/{old} | {regressed}/{len(group)} |")
            out += ["", "Les sommes de tests dépendent de la taille des dépôts. Un diff vide peut préserver tous "
                    "les tests existants sans apporter de solution. Ces compteurs ne donnent aucun point partiel. "
                    "Pour réussir, chaque essai doit satisfaire les deux suites intégralement.", ""]
        if summary['overall']['graded'] < 60:
            lo,hi,best,worst = bounds(summary, controls)
            places = f"{best}" if best == worst else f"{best} à {worst}"
            out += [f"**Bird {series}** · moyenne possible de {fmt(lo)} à {fmt(hi)} "
                    f"(position théorique {places} sur {1+len(controls['overall'])}). "
                    "Ces deux extrêmes supposent que tous les verdicts manquants soient des échecs ou des succès. "
                    "Ce sont des bornes arithmétiques sur ce tirage, sans estimation du résultat ni rang officiel.", ""]
    from random20 import cost_flow
    out.extend(cost_flow.report())
    from random20.diagnostics import details
    for series, _ in reversed(list(entries())):
        out.extend(details(series))
    return "\n".join(out)

"""Publish paired local results to six READMEs. Run after freezing the two trial files."""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path

from evolution import ROOT, matrix, paired, read
from expansion import audit
import repetitions
import dashboard
from six_tasks import summary as panel32
from twelve import summary as panel33, leaderboard

REPO = ROOT.parents[1]
QUALITY = ROOT.parent / "quality"


def office(directory):
    trials = [json.loads(x) for x in (directory / "trials.jsonl").read_text().splitlines()]
    rows = [r for r in trials if r["candidate"] == "base"]
    keys = [(r["task"], r["attempt"]) for r in rows]
    if len(set(keys)) != 24 or len(keys) != 24 or Counter(r["family"] for r in rows) != {"slides": 12, "word": 12}:
        raise ValueError("incomplete or duplicated Office panel")
    if any(r["setup"] != "qwen4-pearl-high-office2" or r["outcome"] not in ("pass", "fail")
           or not 0 < r["cost_usd"] < math.inf or r["attempt"] not in (1, 2, 3) for r in rows):
        raise ValueError("invalid or unscored Office trial")
    ppt, word = (sum(r["outcome"] == "pass" for r in rows if r["family"] == f) for f in ("slides", "word"))
    return dict(ppt=ppt, word=word, passed=ppt + word, keys=set(keys), cost=sum(r["cost_usd"] for r in rows))


def chart(data):
    h = 98 + 94 * len(data)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{h}" viewBox="0 0 800 {h}" role="img">',
           '<title>Bird · Qwen4-35B-A3B · Tests locaux à périmètre fixe</title>',
           '<rect width="100%" height="100%" fill="#f3f6fb" rx="14"/>',
           '<g fill="#13243a" font-family="system-ui,sans-serif" font-size="16">',
           '<text x="24" y="35" font-size="21" font-weight="700">Bird · Qwen4-35B-A3B</text>',
           '<text x="776" y="34" text-anchor="end">Local · high</text>']
    for i, (name, c, o) in enumerate(data):
        y = 81 + i * 94
        svg.append(f'<text x="24" y="{y+16}" font-weight="700">{name}</text>')
        for label, good, n, color in (("Code", c["passed"] if c else None, 18, "#2358ad"), ("Office", o["passed"], 24, "#007462")):
            if good is None:
                svg.append(f'<text x="161" y="{y}">Code</text><text x="776" y="{y}" text-anchor="end">—</text>')
                y += 33
                continue
            svg.extend([f'<text x="161" y="{y}">{label}</text>',
                        f'<rect x="236" y="{y-15}" width="390" height="17" rx="4" fill="#dbe4ed"/>',
                        f'<rect x="236" y="{y-15}" width="{390*good/n:.2f}" height="17" rx="4" fill="{color}"/>',
                        f'<text x="776" y="{y}" text-anchor="end">{good}/{n} · {100*good/n:.1f}%</text>'])
            y += 33
    svg.extend([f'<text x="24" y="{h-18}" font-size="14">Terminal-Bench 2.1 × 1 · PPTX/DOCX × 3 · No official rank / Hors classement</text>',
                '</g></svg>'])
    (ROOT / "progress.svg").write_text("\n".join(svg) + "\n")


def update(target, new):
    start, end = "<!-- bird-progress -->", "<!-- /bird-progress -->"
    text = target.read_text()
    block = f"{start}\n{new}\n{end}"
    if start in text:
        if text.count(start) != 1 or text.count(end) != 1:
            raise ValueError(f"invalid block in {target}")
        text = text[:text.index(start)] + block + text[text.index(end)+len(end):]
    else:
        text = re.sub(r"\[Qwen4 · 20-task development panel and coverage\].*?\n\n", "", text)
        first, rest = text.split("\n", 1)
        text = first + "\n\n" + block + "\n" + rest
    target.write_text(text)


def run():
    for relative, content in dashboard.generate().items():
        (ROOT / relative).write_bytes(content.encode("utf-8"))
    base = read("trials.csv")
    docs = office(QUALITY)
    rows = [("Base", paired(base, base)["after"], docs)]
    versions = sorted(ROOT.glob("round[0-9][0-9].csv"))
    details = ["[Rectificatif sur la préparation des tests et historique des corrections](corrections.md)", ""]
    prev = base
    for f in versions:
        n = f.stem[5:]
        records = read(f.name)
        summary = audit(records, "full")
        pair = paired(prev, records, allow_infra=True)
        doc = office(QUALITY / f.stem)
        if doc["keys"] != docs["keys"]:
            raise ValueError("Office tasks changed")
        rows.append((f"#{n}", None if pair["excluded"] else pair["after"], doc))
        scored = summary["scored_attempts"]
        attempted = summary["attempted_tasks"]
        wins = summary["verdicts"].get("pass", 0)
        diag = summary["verdicts"].get("diagnostic", 0)
        combined = sum(float(r["usd_with_reserves"]) for r in records) + doc["cost"]
        incidents = summary["verdicts"].get("infra", 0)
        incident_text = "1 incident technique" if incidents == 1 else f"{incidents} incidents techniques"
        details.extend([f'### Itération {n}', '',
                        f'[Essais de code]({f.name}) · [Fichiers Office](../quality/{f.stem}/README.md)', '',
                        f'{attempted}/195 tâches abordées. {wins}/{scored} essais de code réussis avec vérification locale, '
                        f'{diag} diagnostics hors score et {incident_text}. '
                        f'Coût des deux séries publiées, réserves incluses, {combined:.5f} USD. Tests annexes exclus.', '',
                        ("Panel incomplet. Tâches exclues des deux côtés pour incident technique, "
                         + ", ".join(pair["excluded"]) + ". Pas de taux sur 18 pour ce candidat."
                         if pair["excluded"] else "Panel complet."), "",
                        matrix(pair, (rows[-2][0], rows[-1][0])), '',
                        f'Évolution sur les {pair["after"]["n"]} tâches communes de code, {pair["points"]:+.1f} points. '
                        f'Gains sur {", ".join(pair["gains"]) or "aucune tâche"}. '
                        f'Reculs sur {", ".join(pair["losses"]) or "aucune tâche"}. '
                        f'Test exact de McNemar bilatéral, p = {pair["p"]:.3f}.', ''])
        prev = records
    # Report completed Office runs even if their terminal protocol is different or still open.
    for folder in sorted(QUALITY.glob("round[0-9][0-9]")):
        name = "#" + folder.name[5:]
        if any(r[0] == name for r in rows):
            continue
        doc = office(folder)
        if doc["keys"] != docs["keys"]:
            raise ValueError("Office tasks changed")
        rows.append((name, None, doc))
        details.extend([f'### Itération {name[1:]} · Office', '',
                        f'[Essais, coût et limites](../quality/{folder.name}/README.md). '
                        'Aucune note sur les 18 tâches fixes dans cette ligne.', ''])
    chart(rows)
    lines = ["| Série | Code | PPTX | Word | Office | USD / fichier tenté | Office 70/30 |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for name, c, o in rows:
        index = 70 * o["passed"] / max(d["passed"] for _, _, d in rows) + 30 * min(d["cost"] for _, _, d in rows) / o["cost"]
        score = f'{c["passed"]}/18' if c else "—"
        lines.append(f'| {name} | {score} | {o["ppt"]}/12 | {o["word"]}/12 | {o["passed"]}/24 | {o["cost"]/24:.6f} | {index:.2f} |')
    last = rows[-1]
    code = next(row for row in reversed(rows) if row[1])
    prev_run, cur_run = (repetitions.summarize(read(f"three{n}.csv"), read(f"paired{n}.csv")) for n in (26,27))
    repetitions.visual(prev_run, cur_run)
    ratio = f'{prev_run["wins"]}/12 → {cur_run["wins"]}/12'
    costs = f'{prev_run["cost"]:.5f} → {cur_run["cost"]:.5f} USD'
    prior = panel33.read(panel33.baseline_path())
    trial = panel33.read(panel33.HERE / "trials.csv")
    generated = panel33.results(prior, trial)
    for name, body in generated.items():
        if (panel33.HERE / name).read_bytes() != body.encode():
            raise ValueError(f"Stale panel output {name}")
    v32, v33, new33, total33 = panel33.compare(prior, trial)
    for artifact in ("README.md", "references/resources.md", "trials.csv", "progress.svg"):
        if not (panel33.HERE / artifact).is_file():
            raise ValueError(f"Missing series 33 file {artifact}")
    (panel33.HERE / "leaderboard.md").write_text(leaderboard.detailed(trial))
    for path in ("README.md", "docs/fr.md", "bench/README.md", "bench/resultats.md",
                 "bench/quality/README.md", "bench/campaign/README.md"):
        target = REPO / path
        link = os.path.relpath(ROOT, target.parent)
        en = path in ("README.md", "bench/README.md")
        if path in ("README.md", "docs/fr.md"):
            update(target, "\n".join(dashboard.readme(en, link)))
            continue
        heading = "Local results" if en else "Résultats locaux"
        label = "Fixed panels" if en else "Périmètres fixes"
        if en:
            note = (f'Code #{versions[-1].stem[5:]} covers {attempted}/195 tasks. A dash means no comparable score. The chart keeps the same 18 terminal tasks '
                    'and 8 Office briefs across rounds. One run per coding task, three per Office brief. '
                    'No official Harness Hub rank. The two baselines come from separate experiments.')
        else:
            note = (f"Le panel de code #{versions[-1].stem[5:]} couvre {attempted}/195 tâches. Un tiret indique une mesure non comparable ou en attente. Le graphique conserve les 18 mêmes tâches de terminal "
                    "et les 8 mêmes demandes Office, avec respectivement un et trois essais par demande. "
                    "Les deux références proviennent de séries distinctes. Aucun rang officiel sur Harness Hub.")
        more = "Trials, cost and changes" if en else "Essais, coûts et évolution"
        comparison = ("Terminal-Bench 2.1 · paired pilot" if en else "Terminal-Bench 2.1 · comparaison locale")
        outcome = (f"Qwen4-35B-A3B · 4 tasks × 3 attempts per version. {ratio} after correcting the verifier setup. Total cost {costs}. No official rank."
                   if en else f"Qwen4-35B-A3B · 4 tâches × 3 tentatives par version. {ratio} après correction du vérificateur. Coût total {costs}. Aucun rang officiel.")
        links = (("Costs and method", "Long runs") if en else ("Coûts et méthode", "Essais longs"))
        _, before, same, extra, total = panel32.results()
        label32 = "Six local tasks" if en else "Six tâches en local"
        overview = (f"Four repeated tasks with Qwen4-35B-A3B, high effort. {before['wins']}/12 → {same['wins']}/12. "
                    f"The cost rose from {before['cost']:.5f} to {same['cost']:.5f} USD. "
                    f"Two easier additions yielded {extra['wins']}/6, giving {total['wins']}/18 overall. "
                    "Local 70/30 index 93.64 → 84.29. The experimental candidate was held back. No official rank."
                    if en else f"Sur quatre tâches communes avec Qwen4-35B-A3B en effort élevé, "
                    f"Bird passe de {before['wins']}/12 à {same['wins']}/12. Le coût augmente de {before['cost']:.5f} "
                    f"à {same['cost']:.5f} USD. Deux tâches plus faciles ajoutent {extra['wins']}/6, soit {total['wins']}/18 au total. "
                    "Indice local 70/30 de 93,64 à 84,29. Candidat gardé en évaluation. Aucun rang officiel.")
        control = ("Selection warnings in pytest, 8/36 → 36/36" if en else
                   "Avertissements de sélection dans pytest, 8/36 → 36/36")
        text = leaderboard.short(en, link, v32, v33, new33, total33)
        title = "Four-task pilot and earlier reference tables" if en else "Pilote sur quatre tâches et anciens classements"
        text = [*text[:2], *dashboard.dashboard(en, link), f"<details><summary>{title}</summary>", "", *text[2:], "", "</details>", ""]
        if path == "bench/campaign/README.md":
            text += ["![Qwen4-35B-A3B · 32 → 33](twelve/progress.svg)", "",
                     "L’indice local 70/30 est renormalisé sur chaque paire, avec les tâches communes uniquement. "
                     "Les valeurs de deux paires différentes ne se comparent pas directement.", ""]
        else:
            timeline = "Earlier measurements and diagnostics" if en else "Mesures et diagnostics précédents"
            text += [f"<details><summary>{timeline}</summary>", ""]
        text += [f"## Terminal-Bench 2.1 · {label32} · #27 → #32", "", overview, "",
                f"[{links[0]}]({link}/six_tasks/README.md) · [CSV 32]({link}/six_tasks/trials.csv) · "
                f"[{control}]({link}/six_tasks/selection/README.md) · [6 → 12 → 195]({link}/doubling.md)", ""]
        if path in {"README.md", "docs/fr.md", "bench/campaign/README.md"}:
            text += [f"![{label32} · Qwen4-35B-A3B]({link}/six_tasks/progress.svg)", ""]
        text += [f"### {comparison} · #26 → #27", "", outcome, "",
                f"[{links[0]}]({link}/repetitions.md) · [CSV 26]({link}/three26.csv) · [CSV 27]({link}/three27.csv) · [{links[1]}]({link}/long-runs.md)", ""]
        scope_label = "Verifying the delivered revision" if en else "Vérification de la version livrée"
        scope_text = ("21/66 → 66/66 on 22 scripts run with pytest, unittest and Node.js. "
                      "Missed unresolved cases fell from 30 to 0. Both versions accepted all 21 valid outcomes. "
                      "Test runs fell from 117 to 96. Final revision reads brought total worker calls from 237 to 240. "
                      "Fixed responses, no inference or new HF spend."
                      if en else "21/66 → 66/66 sur 22 scénarios avec pytest, unittest et Node.js. "
                      "Les cas non résolus passés sous silence passent de 30 à 0. Les deux versions acceptent les 21 résultats valides. "
                      "Le nombre de tests lancés passe de 117 à 96. Les lectures finales portent les appels à la sandbox de 237 à 240. "
                      "Réponses prédéfinies, sans inférence ni dépense HF supplémentaire.")
        scope_link = "Protocol, data and limits" if en else "Protocole, données et limites"
        text += [f"### {scope_label} · #30 → #31", "", scope_text, "", f"[{scope_link}]({link}/scope/README.md)", ""]
        if path in {"README.md", "docs/fr.md", "bench/campaign/README.md"}:
            text += [f"![{scope_label} · 21/66 → 66/66]({link}/scope/scope.svg)", ""]
        delivery_label = "Completing Git requests" if en else "Livraison des modifications Git"
        delivery_text = ("Bird passed 8/34 → 34/34 scripted checks with real Git and Python. "
                         "Requested commits went from 4/24 to 24/24. Neither version committed in the eight prohibited cases. "
                         "Scripted turns rose from 236 to 260. All 66 earlier controls still pass. No new model run or HF spend."
                         if en else "Bird passe de 8/34 à 34/34 sur des scénarios prédéfinis avec Git et Python réels. "
                         "Les commits demandés passent de 4/24 à 24/24. Aucune des deux versions ne fait de commit dans les huit cas interdits. "
                         "Le nombre de tours simulés passe de 236 à 260. Les 66 contrôles précédents restent au vert. Aucun nouvel essai du modèle ni coût HF.")
        delivery_link = "Cases, CSVs and reproduction" if en else "Scénarios, données et reproduction"
        text += [f"### {delivery_label} · #29 → #30", "", delivery_text, "",
                 f"[{delivery_link}]({link}/delivery/README.md)", ""]
        if path in {"README.md", "docs/fr.md", "bench/campaign/README.md"}:
            text += [f"![{delivery_label} · 8/34 → 34/34]({link}/delivery/delivery.svg)", ""]
        runner_label = "Test verdicts" if en else "Verdicts sur les tests"
        runner_detail = ("The same 66 development checks went from 56 to 66 correct decisions. "
                         "The 18 additions cover eight recorded Jest and Vitest runs and ten constructed examples. "
                         "No new Qwen score or HF spend."
                         if en else "Sur les 66 mêmes contrôles de développement, Bird passe de 56 à 66 décisions correctes. "
                         "Les 18 ajouts couvrent huit exécutions enregistrées de Jest et Vitest et dix exemples construits. "
                         "Aucune nouvelle mesure Qwen ni dépense HF.")
        runner_link = "Recorded summaries, cases and limits" if en else "Bilans enregistrés, cas et limites"
        text += [f"### {runner_label} · #28 → #29", "", runner_detail, "", f"[{runner_link}]({link}/guards/runners.md)", ""]
        if path in {"README.md", "docs/fr.md", "bench/campaign/README.md"}:
            text += [f"![{runner_label} · 8/18 → 18/18]({link}/guards/runners.svg)", ""]
        guards = "Targeted checks" if en else "Contrôles ciblés"
        detail = ("Line selection improved from 12/30 to 30/30 and test verdicts from 9/18 to 18/18. "
                  "These synthetic cases reproduce two known bugs. No new model run or HF spend."
                  if en else "Le ciblage des lignes passe de 12/30 à 30/30 et les décisions sur les tests de 9/18 à 18/18. "
                  "Ces cas synthétiques reproduisent deux défauts connus. Aucun nouvel essai de modèle ni coût HF.")
        source = "Method, raw data and limits" if en else "Méthode, données et limites"
        text += [f"### {guards} · #27 → #28", "", detail, "", f"[{source}]({link}/guards/README.md)", ""]
        if path in {"README.md", "docs/fr.md", "bench/campaign/README.md"}:
            text += [f"![{guards} · 21/48 → 48/48]({link}/guards/comparison.svg)", ""]
        text += [f'### {heading} · Qwen4-35B-A3B · {last[0]}', '', f'![{label} · Code {code[0]} {code[1]["passed"]}/18 · Office {last[0]} {last[2]["passed"]}/24]({link}/progress.svg)', '', note, '']
        if target == ROOT / "README.md":
            text += lines + ['', 'La référence du code est 67378cc et celle des documents est la série 2 standard. '
                              'L’indice Office relatif additionne 70 × taux de réussite / meilleur taux et '
                              '30 × coût minimal / coût par essai. Il varie avec les séries incluses. '
                              'Les contrôles natifs déterminent le score. Les PDF sont vérifiés séparément. '
                              'Le temps local varie avec la charge. Une seule exécution de code par tâche ne permet pas de conclure à un gain général.', '']
            text += details
            text += ['Recalculer le suivi avec `python -B publish_results.py` depuis ce dossier.']
        else:
            text += [f'[{more}]({link}/README.md) · [Code CSV]({link}/{versions[-1].name}) · [Office]({link}/../quality/round{last[0][1:]}/README.md)']
        audit_label = "Document grading audit" if en else "Audit du barème documentaire"
        text += ["", f"[{audit_label}]({link}/../quality/audit/README.md)"]
        edits_label = "Round 26 · numbered edit feedback" if en else "Itération 26 · retour des lignes modifiées"
        text += ["", f"[{edits_label}]({link}/edits/README.md)"]
        if target != ROOT / "README.md":
            text += ["", "</details>"]
        update(target, "\n".join(text))


if __name__ == "__main__":
    run()

"""Report only measured actions. Run after trace118.py, then pass its JSONL on stdin."""
from collections import defaultdict
import csv
import json
from statistics import mean, median
import sys
from pathlib import Path

from random20 import causes114, paired88 as p


def read_counts():
    with Path(__file__).with_name("counts118.csv").open(encoding="utf-8", newline="") as stream:
        return [{k: v if k in {"harness", "task", "attempt", "verdict", "calls", "file_sha256"}
                 else int(v) for k,v in row.items()} for row in csv.DictReader(stream)]


def check(rows):
    expected = {(r["harness"], r["task"], r["attempt"]): r for r in causes114.actions()}
    for row in rows:
        other = expected.pop((row["harness"], row["task"], row["attempt"]))
        for key in ("file_sha256", "verdict", "calls"):
            p.require(row[key] == other[key], "unmatched trajectory")
        p.require(0 <= row.get("piped",0) <= row["suite"] and
                  0 < row["selections"] <= row["suite"], "bad action counters")
    p.require(not expected, "missing profile")


def report(rows):
    check(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r["harness"], r["task"]].append(r)
    lines = ["# DeepSWE · Du test local au correctif complet", "",
             "Observations sur 165 trajectoires publiques Qwen4-35B-A3B du tirage initial. "
             "Cinq harnais, onze tâches et trois essais par tâche. Les empreintes des trajectoires "
             "sont comparées aux [profils figés](action-profile.csv). Aucun code des exercices ni "
             "contenu des conversations n’est publié.", "",
             "![Comparaison des premiers essais communs](matched118.svg)", "",
             "## Quand la sortie est filtrée", "",
             "| Verdict | Essais avec filtre | Commandes de test avec filtre | Proportion |",
             "|---|---:|---:|---:|"]
    for result, label in (("pass","Réussite"), ("fail","Échec")):
        subset = [r for r in rows if r["verdict"] == result]
        filtered = sum(r.get("piped",0) for r in subset)
        total = sum(r["suite"] for r in subset)
        lines.append(f"| {label} | {sum(r.get('piped',0)>0 for r in subset)}/{len(subset)} | "
                     f"{filtered}/{total} | {100*filtered/total:.1f} % |")
    lines += ["", "Les proportions sont proches. Les filtres sont courants dans les deux groupes. "
              "Une ligne contenant une signature de suite et un filtre ne garantit pas que le filtre "
              "s’applique à cette suite. Il ne faut ni certifier le succès sur la dernière ligne "
              "ni interpréter la seule présence du filtre comme la cause de l’échec.", "",
              "| Mesure | Plus lors des réussites | Égalité | Moins | Écart médian |", "|---|---:|---:|---:|---:|"]
    for key, label in (("suite","Commandes de test"), ("distinct","Chaînes de commande distinctes"),
                       ("selections","Fragments de suite distincts"), ("tested_revs","États testés après édition"),
                       ("multiple_shells","Groupes de commandes"), ("mixed_shell","Commandes groupées avec un autre outil")):
        delta = []
        for g in groups.values():
            good, bad = ([r.get(key,0) for r in g if r["verdict"]==v] for v in ("pass","fail"))
            if good and bad:
                delta.append(mean(good)-mean(bad))
        lines.append(f"| {label} | {sum(d>0 for d in delta)}/{len(delta)} | {delta.count(0)} | "
                     f"{sum(d<0 for d in delta)} | {median(delta):+.1f} |")
    lines += ["", "Chaque comparaison reste dans le même couple tâche et harnais avec des verdicts mixtes. "
              "Les commandes sont comptées individuellement, contrairement aux tours dans [l’analyse précédente](coverage116.md). "
              "La diversité estimée diminue en retirant l’habillage shell. Les fragments sont des approximations lexicales. "
              "Une commande peut contenir plusieurs actions et des assertions peuvent manquer. "
              "Les éditions sont des appels repérés, sans preuve de changement des fichiers. Ces mesures sont exploratoires.", "",
              "## Export de graphe Go · premier essai", "",
              "| Harnais | Appels | Tests repérés | Avec sélection | Compilation ou exécution | Résolu |",
              "|---|---:|---:|---:|---:|---|"]
    for r in rows:
        if r["task"] == p.PLAN[19]["task"] and r["attempt"] == "1":
            lines.append(f"| {r['harness']} | {r['calls']} | {r['suite']} | {r.get('select',0)} | "
                         f"{r.get('go_build_run',0)} | {r['verdict']} |")
    data = p.experiments()
    for v in (107,114,115,116,117,118):
        if 19 not in data.get(v, {}):
            continue
        r = data[v][19]
        t = r["tools"]
        lines.append(f"| Bird H{v} | {r['calls']} | {t.get('go_test','—')} | {t.get('focused_go','—')} | "
                     f"{t.get('go_build',0)+t.get('go_run',0)} | {('pass' if r['reward'] else 'fail')} |")
    lines += ["", "Les cinq témoins passent le premier essai. H107 le passe avec davantage d’appels. "
              "H114 et H116 passent 19 des 20 nouveaux contrôles, avec des empreintes de noms d’échec différentes. "
              "Le nombre de compilations ne mesure pas la couverture. Les compteurs de Bird proviennent du "
              "contrôleur local et ceux des témoins des signatures d’outils. Une commande composée peut être comptée "
              "différemment. Le fournisseur de Bird diffère du serveur FP8 de référence.", "",
              "## Trois décisions d’architecture", "",
              "1. [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L265) "
              "associe observation et appel et compte les tentatives par réponse. Bird distingue maintenant les noms des tests Go en échec, y compris si la fin des deux journaux est identique.",
              "2. [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/guard/repeat-tool-reminder/src/index.ts#L179-L242) "
              "ajoute une indication à l’observation sans bloquer lui-même l’outil. Le candidat Bird propose un diagnostic unique avant arrêt si Git confirme des modifications en attente et si une assertion échoue. Il garde les seuils et les échecs. Il ne rejoue aucune commande.",
              "3. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/benchmarks/swebench.yaml#L76-L110) "
              "distingue la revue du patch et sa remise. Dans Bird, un test observé, son autorisation de réexécution et la preuve de livraison sont trois contrôles indépendants. "
              "Le conseil de vérification d’un comportement peut utiliser l’empreinte d’un test sans conserver sa commande. "
              "Cette analogie avec la configuration SWE-bench ne présume pas de son activation dans le classement.", "",
              "## Reproduction", "", "Depuis la racine du dépôt, avec Python 3.12 et un accès aux trajectoires publiques pour la régénération des compteurs.", "",
              "```sh", "export PYTHONPATH=bench:bench/campaign",
              "python -B bench/campaign/random20/report118.py --offline",
              "python -B bench/campaign/random20/trace118.py > /tmp/profiles118.jsonl",
              "python -B bench/campaign/random20/report118.py < /tmp/profiles118.jsonl", "```"]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(read_counts() if "--offline" in sys.argv else [json.loads(line) for line in sys.stdin]))

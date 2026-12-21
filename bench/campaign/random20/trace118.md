# DeepSWE · Du test local au correctif complet

Observations sur 165 trajectoires publiques Qwen4-35B-A3B du tirage initial. Cinq harnais, onze tâches et trois essais par tâche. Les empreintes des trajectoires sont comparées aux [profils figés](action-profile.csv). Aucun code des exercices ni contenu des conversations n’est publié.

![Comparaison des premiers essais communs](matched118.svg)

## Quand la sortie est filtrée

| Verdict | Essais avec filtre | Commandes de test avec filtre | Proportion |
|---|---:|---:|---:|
| Réussite | 95/96 | 1283/1410 | 91.0 % |
| Échec | 69/69 | 1119/1225 | 91.3 % |

Les proportions sont proches. Les filtres sont courants dans les deux groupes. Une ligne contenant une signature de suite et un filtre ne garantit pas que le filtre s’applique à cette suite. Il ne faut ni certifier le succès sur la dernière ligne ni interpréter la seule présence du filtre comme la cause de l’échec.

| Mesure | Plus lors des réussites | Égalité | Moins | Écart médian |
|---|---:|---:|---:|---:|
| Commandes de test | 25/33 | 0 | 8 | +2.5 |
| Chaînes de commande distinctes | 23/33 | 1 | 9 | +2.0 |
| Fragments de suite distincts | 19/33 | 0 | 14 | +0.5 |
| États testés après édition | 16/33 | 4 | 13 | +0.0 |
| Groupes de commandes | 15/33 | 3 | 15 | +0.0 |
| Commandes groupées avec un autre outil | 14/33 | 9 | 10 | +0.0 |

Chaque comparaison reste dans le même couple tâche et harnais avec des verdicts mixtes. Les commandes sont comptées individuellement, contrairement aux tours dans [l’analyse précédente](coverage116.md). La diversité estimée diminue en retirant l’habillage shell. Les fragments sont des approximations lexicales. Une commande peut contenir plusieurs actions et des assertions peuvent manquer. Les éditions sont des appels repérés, sans preuve de changement des fichiers. Ces mesures sont exploratoires.

## Export de graphe Go · premier essai

| Harnais | Appels | Tests repérés | Avec sélection | Compilation ou exécution | Résolu |
|---|---:|---:|---:|---:|---|
| claude-code | 66 | 7 | 4 | 5 | pass |
| deepseek-harness | 101 | 8 | 3 | 6 | pass |
| mini-swe-agent | 68 | 7 | 4 | 8 | pass |
| openhands-sdk | 80 | 9 | 7 | 12 | pass |
| oppi | 83 | 24 | 20 | 6 | pass |
| Bird H107 | 271 | 77 | 71 | 32 | pass |
| Bird H114 | 161 | 18 | 13 | 51 | fail |
| Bird H115 | 158 | 23 | 17 | 29 | pass |
| Bird H116 | 131 | 12 | 8 | 10 | fail |
| Bird H117 | 142 | 32 | 25 | 17 | pass |
| Bird H118 | 320 | 34 | 29 | 90 | pass |
| Bird H119 | 162 | 22 | 16 | 17 | pass |
| Bird H120 | 249 | 28 | 24 | 5 | fail |
| Bird H124 | 192 | 20 | 10 | 44 | fail |
| Bird H139 | 102 | 16 | 11 | 7 | pass |
| Bird H147 | 243 | 1 | 1 | 92 | fail |

Les cinq témoins passent le premier essai. H107 le passe avec davantage d’appels. H114 et H116 passent 19 des 20 nouveaux contrôles, avec des empreintes de noms d’échec différentes. Le nombre de compilations ne mesure pas la couverture. Les compteurs de Bird proviennent du contrôleur local et ceux des témoins des signatures d’outils. Une commande composée peut être comptée différemment. Le fournisseur de Bird diffère du serveur FP8 de référence.

## Trois décisions d’architecture

1. [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L265) associe observation et appel et compte les tentatives par réponse. Bird distingue maintenant les noms des tests Go en échec, y compris si la fin des deux journaux est identique.
2. [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/guard/repeat-tool-reminder/src/index.ts#L179-L242) ajoute une indication à l’observation sans bloquer lui-même l’outil. Le candidat Bird propose un diagnostic unique avant arrêt si Git confirme des modifications en attente et si une assertion échoue. Il garde les seuils et les échecs. Il ne rejoue aucune commande.
3. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/benchmarks/swebench.yaml#L76-L110) distingue la revue du patch et sa remise. Dans Bird, un test observé, son autorisation de réexécution et la preuve de livraison sont trois contrôles indépendants. Le conseil de vérification d’un comportement peut utiliser l’empreinte d’un test sans conserver sa commande. Cette analogie avec la configuration SWE-bench ne présume pas de son activation dans le classement.

## Reproduction

Depuis la racine du dépôt, avec Python 3.12 et un accès aux trajectoires publiques pour la régénération des compteurs.

```sh
export PYTHONPATH=bench:bench/campaign
python -B bench/campaign/random20/report118.py --offline
python -B bench/campaign/random20/trace118.py > /tmp/profiles118.jsonl
python -B bench/campaign/random20/report118.py < /tmp/profiles118.jsonl
```

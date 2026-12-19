# Bird et les 25 références sur les 12 tâches de terminal

**Bird 33 en local** obtient 24/36 et un indice simulé de 71.09 (13/26). La meilleure référence atteint 88.58. Les deux premiers totaux de résolution atteignent 29/36. Sur ces entrées, il faut au moins six réussites de plus pour les dépasser à effectif inchangé.

Cette analyse utilise le dernier panel local complet, avec ses arrêts de coût comptés en échecs. Les règles de temps et l’infrastructure diffèrent. Aucune inscription de Bird sur le classement officiel.

## Quelle combinaison de coût et de qualité viser ?

À chaque ligne, le maximum de réussites et le minimum de coût sont recalculés en incluant Bird. L’indice vaut 70 × réussites / maximum + 30 × minimum / coût. Le tarif simulé de Bird 33 est de 0.0062269 USD par essai. Les montants utilisent le tarif de référence, pas la facture du fournisseur.

| Hypothèse Bird | Indice au coût de Bird 33 | Meilleur concurrent recalculé | Rang simulé de Bird | Coût limite pour la première place, USD/essai |
|---:|---:|---|---:|---:|
| 24/36 | 71.09 | Copilot CLI · 88.58 | 13/26 | 0.0026359 |
| 28/36 | 80.74 | Copilot CLI · 88.58 | 2/26 | 0.0039029 |
| 29/36 | 83.16 | Copilot CLI · 88.58 | 2/26 | 0.0044100 |
| 30/36 | 83.16 | Copilot CLI · 86.25 | 2/26 | 0.0050433 |
| 31/36 | 83.16 | Copilot CLI · 84.06 | 2/26 | 0.0058261 |
| 32/36 | 83.16 | Copilot CLI · 82.02 | 1/26 | 0.0068182 |
| 33/36 | 83.16 | Copilot CLI · 80.09 | 1/26 | 0.0081166 |

Les seuils sont arrondis. Il faut rester en dessous du seuil exact pour gagner sans égalité. À 30/36, viser 0,0050 USD par essai. À coût simulé constant, viser 32/36. Ces objectifs ne prédisent ni une réussite ni un rang sur les 195 tâches.

## Où se concentrent les écarts ?

Chaque ligne totalise trois essais. Les médianes sont calculées sur 25 harnais. Les deux colonnes après Bird montrent les réussites des premiers en résolution sur le panel complet.

| Tâche | Bird 33 | Copilot CLI | mini-swe-agent | Appels Bird | Médiane | Sorties Bird en jetons | Médiane | Coût simulé Bird, USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| raman-fitting | 0 | 0 | 1 | 270 | 90 | 159296 | 161673 | 0.04557 |
| regex-chess | 0 | 0 | 2 | 35 | 119 | 1164796 | 725664 | 0.07574 |
| overfull-hbox | 1 | 3 | 2 | 165 | 74 | 52088 | 72962 | 0.01294 |
| sqlite-db-truncate | 1 | 3 | 3 | 124 | 31 | 292860 | 98490 | 0.02785 |
| cancel-async-tasks | 2 | 3 | 3 | 71 | 50 | 68019 | 69122 | 0.00808 |
| largest-eigenval | 2 | 2 | 1 | 161 | 130 | 95098 | 173001 | 0.02127 |
| constraints-scheduling | 3 | 3 | 3 | 38 | 17 | 29293 | 15120 | 0.00394 |
| log-summary-date-ranges | 3 | 3 | 3 | 15 | 18 | 5524 | 6758 | 0.00110 |
| merge-diff-arc-agi-task | 3 | 3 | 2 | 53 | 57 | 38203 | 41363 | 0.00473 |
| polyglot-c-py | 3 | 3 | 3 | 76 | 38 | 47758 | 69706 | 0.00620 |
| regex-log | 3 | 3 | 3 | 48 | 31 | 91032 | 71475 | 0.00825 |
| sparql-university | 3 | 3 | 3 | 67 | 64 | 52345 | 49006 | 0.00851 |

Un grand nombre de tours courts et une longue génération sans retour d’outil appellent des traitements distincts. Les compteurs décrivent ces profils sans en démontrer la cause. Les noms des tâches et les notes externes n’entrent jamais dans la décision de l’agent.

Sources disponibles dans [les métriques de référence](../next24/pricing/task_metrics.csv) et [les 36 essais locaux](../twelve/trials.csv). Depuis le répertoire campaign, exécuter `python -m round34.frontier` pour reconstruire cette page.

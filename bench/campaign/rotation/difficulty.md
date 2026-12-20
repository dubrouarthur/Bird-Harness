# Le tirage DeepSWE pénalise-t-il Bird ?

**Les 11 tâches de référence sont proches de la difficulté médiane sur le Hub.** Les 25 harnais obtiennent 52,97 % de réussite sur ces tâches contre 51,99 % sur les 108 tâches. L’écart de +0,98 point va dans le sens d’un tirage légèrement plus facile. Chaque tâche du groupe initial a été résolue par au moins 10 harnais. Les données ne permettent donc pas d’expliquer le zéro de Bird par une concentration d’exercices sans réussite.

![Taux de réussite par tâche du Hub, avec les onze tâches fixes et les trois du pilote repérées](difficulty.svg)

[Résultats agrégés par tâche](difficulty.csv) · [Calcul](difficulty.py) · [Rotation](README.md) · [Données publiques du Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z)

## Comparaison des groupes

Même modèle Qwen4‑35B‑A3B FP8, effort élevé, sur les serveurs du Hub. Chaque tâche compte 75 verdicts, soit trois tentatives pour chacun des 25 harnais. Les groupes se recouvrent.

| Groupe | Réussites Hub | Taux | Tâches à zéro réussite | Bird 52 | Bird 57 |
|---|---:|---:|---:|---:|---:|
| 11 tâches fixes | 437/825 | 52,97 % | 0 | 0/31 et 2 incidents | 0/3 et 3 incidents sur 6 tâches |
| 11 tâches supplémentaires | 431/825 | 52,24 % | 0 | — | — |
| 22 tâches de la première étape | 868/1 650 | 52,61 % | 0 | Incomplet | Incomplet |
| 108 tâches | 4 211/8 100 | 51,99 % | 1 | Incomplet | Incomplet |
| 3 tâches de diagnostic | 152/225 | 67,56 % | 0 | 0/8 et 1 incident | 0/3 |

Sur les trois tâches de diagnostic, si l’on garde uniquement la première tentative de chacun des 25 harnais, le Hub obtient 48/75 (64 %). Bird 52 et Bird 57 ont chacun obtenu 0/3 sur ces mêmes premières tentatives. Ce sous-groupe a été retenu parce que les trois verdicts de la 57 étaient disponibles. Sa difficulté ne se généralise pas à tout le banc.

## Détail des 11 tâches de référence

Les colonnes Bird indiquent les réussites divisées par le nombre de verdicts. Un incident exclu du calcul reste indiqué. Un tiret signifie que cette série n’a pas lancé cette tâche. Les [essais de la 52](../random20/trials52.csv) et le [pilote de la 57](../random20/deep-pilots.csv) ont utilisé Pearl Research. L’écart d’infrastructure interdit d’interpréter cette comparaison descriptive comme un classement officiel de Bird.

| Tâche | Réussites Hub | Harnais avec ≥ 1 réussite | Bird 52 | Bird 57 |
|---|---:|---:|---:|---:|
| boa-hierarchical-evaluation-cancellation | 46/75 | 25/25 | 0/3 | 1 incident |
| koota-pair-relation-tracking | 36/75 | 19/25 | 0/3 | 1 incident |
| bandit-structured-nosec-directives | 12/75 | 10/25 | 0/3 | 1 incident |
| clack-async-autocomplete-options | 22/75 | 15/25 | 0/3 | — |
| sqlite-utils-safe-import-checkpoints | 47/75 | 25/25 | 0/3 | 0/1 |
| eicrud-keyset-pagination-cursor | 44/75 | 23/25 | 0/2 et 1 incident | 0/1 |
| kgateway-consistent-hash-policy | 38/75 | 19/25 | 0/2 et 1 incident | — |
| fastapi-deprecation-response-headers | 51/75 | 24/25 | 0/3 | — |
| python-statemachine-state-data-scoping | 18/75 | 13/25 | 0/3 | — |
| ofetch-per-origin-circuit-breaker | 61/75 | 25/25 | 0/3 | 0/1 |
| task-task-graph-export | 62/75 | 25/25 | 0/3 | — |

## Rang exact du tirage

Pour chacun des 344 985 116 783 580 sous-ensembles possibles de 11 tâches parmi 108, on peut compter les réussites en additionnant les scores des tâches observés sur le Hub. Le [script](difficulty.py) calcule la distribution exacte par programmation dynamique. Il comptabilise chaque sous-ensemble une fois, même lorsque plusieurs tâches ont le même score.

- 54,30 % des tirages auraient obtenu strictement moins de 437 réussites.
- 54,91 % auraient obtenu au plus 437 réussites, égalités incluses.

Ces proportions décrivent cette version du Hub. Elles ne mesurent pas la probabilité de réussite future de Bird. La seule tâche sans réussite sur cette configuration, `termenv-preserve-ansi-resets`, reste à sa place dans la rotation, à l’étape 3. Zéro réussite sur 75 essais ne démontre pas qu’elle est impossible.

## Vérification

Les 25 lignes techniques `infra-excluded` du Hub sont exclues des 8 100 verdicts et conservées dans la colonne `hub_infra`. Les cases Bird vides correspondent à une absence d’essai enregistré et les zéros avec incident à une tentative sans verdict. Les scores ne servent jamais d’entrée au [tirage](schedule.py).

Depuis `bench/campaign`, les deux premières commandes travaillent hors ligne. La dernière vérifie les empreintes SHA‑256 de l’index public et des 25 CSV et compare les données recalculées au fichier publié. Elle ne lance aucune inférence et ne lit aucune trajectoire.

```sh
python -B -m rotation.difficulty
python -B -m unittest rotation.test_difficulty rotation.test_schedule
PYTHONPATH=..:. python -B -m rotation.difficulty --verify-hub
```

# Résultats du tirage fixe de 20 tâches

![Avancement, scores et positions par version](progression-fr.svg)

[English chart](progression-en.svg)

Chaque version conserve les mêmes 9 tâches de terminal et 11 tâches de dépôt, trois fois chacune. Le taux provisoire utilise les essais notés, échecs compris. Le tableau comparatif attend trois verdicts par tâche. Les points manquants ne valent jamais zéro.

| Série | Banc | Couverture | Réussis / notés | Taux | Position indicative | Meilleur score public sur le tirage |
|---|---|---:|---:|---:|---:|---|
| [Bird 35](trials35.csv) | terminal-bench-2.1 | 7/87 · 8,05 % | 12/25 | 48,00 % | — | 66,67 % · Cline, goose |
| [Bird 35](trials35.csv) | deep-swe | 11/108 · 10,19 % | 1/33 | 3,03 % | 26/26 | 72,73 % · DeepSeek Harness |
| [Bird 35](trials35.csv) | Macro | 18/195 · 9,23 % | — | — | — | 65,15 % · goose |
| [Bird 52](trials52.csv) | terminal-bench-2.1 | 0/87 · 0,00 % | 7/14 | 50,00 % | — | 66,67 % · Cline, goose |
| [Bird 52](trials52.csv) | deep-swe | 0/108 · 0,00 % | 0/17 | 0,00 % | — | 72,73 % · DeepSeek Harness |
| [Bird 52](trials52.csv) | Macro | 0/195 · 0,00 % | — | — | — | 65,15 % · goose |

Chaque position insère Bird parmi 25 harnais sur les mêmes tâches, avant arrondi. Le signe = indique une égalité. La macro fait la moyenne des deux taux. Les résultats publics proviennent des archives [Terminal-Bench](../qwen-terminal-bench-2.1.csv) et [DeepSWE](../qwen-deep-swe.csv) de Harness Hub 0.1.19. Les essais de Bird passent par Pearl Research et les sandboxes Hugging Face, avec un contrôleur indépendant. Les mesures ne constituent pas un classement officiel.

[Méthode](README.md) · [Calendrier](schedule.csv)

### Évolution à créneaux identiques

Chaque paire compare la même tâche et le même numéro d’essai, sur deux exécutions indépendantes. Les créneaux sans double verdict restent exclus. Les essais courts arrivent souvent en premier. Les écarts provisoires peuvent donc changer, même de signe. Ces résultats ne mesurent pas à eux seuls l’effet d’une modification du code.

| Bird 35 → 52 | Paires | Succès | Écart en points | Gagnés | Perdus | Appels | Minutes cumulées | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| terminal-bench-2.1 | 13 | 6/13 → 6/13 | 0,00 | 2 | 2 | 1130 → 690 | 94,4 → 50,8 | 0,2928 → 0,1798 |
| deep-swe | 17 | 0/17 → 0/17 | 0,00 | 0 | 0 | 3452 → 1831 | 179,8 → 80,9 | 1,1405 → 0,5065 |

Les appels, les durées et l’inférence s’additionnent sur les seules paires affichées. Une facture en attente masque les deux coûts de la ligne. Les incidents et l’hébergement ne sont pas compris. Une durée moindre peut aussi indiquer un arrêt prématuré.

[Contrôles Git et prototypes](experiments.md)

### Combien de changements sont arrivés au vérificateur de dépôts ?

**Bird 35** · 7/33 correctifs non vides. 26 comparaisons Git vides. Sur l’ensemble des tentatives de dépôt, les sorties inexploitables représentent 11/33 essais et les arrêts pour absence de progrès 21/33.

| Diff Git | Essais | Nouveaux tests réussis | Anciens tests préservés | Essais avec régression |
|---|---:|---:|---:|---:|
| Non vide | 7 | 169/356 | 1547/5378 | 5/7 |
| Vide | 26 | 0/1318 | 15544/15544 | 0/26 |

Les sommes de tests dépendent de la taille des dépôts. Un diff vide peut préserver tous les tests existants sans apporter de solution. Ces compteurs ne donnent aucun point partiel. Pour réussir, chaque essai doit satisfaire les deux suites intégralement.

**Bird 35** · moyenne possible de 23,74 % à 27,44 % (position théorique 26 sur 26). Ces deux extrêmes supposent que tous les verdicts manquants soient des échecs ou des succès. Ce sont des bornes arithmétiques sur ce tirage, sans estimation du résultat ni rang officiel.

**Bird 52** · 2/17 correctifs non vides. 15 comparaisons Git vides. Sur l’ensemble des tentatives de dépôt, les sorties inexploitables représentent 3/17 essais et les arrêts pour absence de progrès 14/17.

| Diff Git | Essais | Nouveaux tests réussis | Anciens tests préservés | Essais avec régression |
|---|---:|---:|---:|---:|
| Non vide | 2 | 73/206 | 3415/3416 | 1/2 |
| Vide | 15 | 0/715 | 7813/7813 | 0/15 |

Les sommes de tests dépendent de la taille des dépôts. Un diff vide peut préserver tous les tests existants sans apporter de solution. Ces compteurs ne donnent aucun point partiel. Pour réussir, chaque essai doit satisfaire les deux suites intégralement.

**Bird 52** · moyenne possible de 12,96 % à 61,28 % (position théorique 3 à 26 sur 26). Ces deux extrêmes supposent que tous les verdicts manquants soient des échecs ou des succès. Ce sont des bornes arithmétiques sur ce tirage, sans estimation du résultat ni rang officiel.

## Bird 52 · les 20 tâches

Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. Les nouvelles exigences et les tests existants sont séparés pour les dépôts. Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.

[Vérifications](checks52.csv) · [Mesures](trials52.csv)

[Incidents et réserves](incidents52.csv) · 10 essais hors score, dont 4 remplacés. Ces essais comptent 417 appels avec reçu et 0.167261120 USD observés, exclus du tableau. Seuls les incidents techniques peuvent être remplacés.

Réserve supplémentaire sur l’ensemble des essais · 0.170000000 USD. Le montant final est inconnu. Les lignes notées avec une réserve affichent — en USD. Aucun classement par coût ou score combiné.

### Terminal-Bench 2.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `bn-fit-modify` | ✓ 9/9 | × 6/9 | — | 31 | 0,00574 |
| `adaptive-rejection-sampler` | ✓ 9/9 | incident | — | 32 | 0,02791 |
| `fix-ocaml-gc` | × 0/1 · sans progrès | × 0/1 · sans progrès | — | 182 | 0,03235 |
| `sqlite-with-gcov` | ✓ 3/3 | ✓ 3/3 | — | 40 | 0,00490 |
| `configure-git-webserver` | × 0/1 | ✓ 1/1 | — | 58 | 0,01172 |
| `query-optimize` | × 5/6 | incident | — | 12 | 0,00173 |
| `code-from-image` | × 1/2 | incident | — | 107 | 0,02181 |
| `tune-mjcf` | ✓ 4/4 | ✓ 4/4 | — | 139 | 0,02929 |
| `gcode-to-text` | × 1/2 | — | — | 157 | 0,05824 |

### DeepSWE 1.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `boa-hierarchical-evaluation-cancellation` | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | — | 248 | 0,06714 |
| `koota-pair-relation-tracking` | × 0/38 · 172/172 existants · correctif vide · sans progrès | × 0/38 · 172/172 existants · correctif vide · sans progrès | — | 157 | 0,03313 |
| `bandit-structured-nosec-directives` | × 0/69 · 282/282 existants · sans progrès | × 0/69 · 282/282 existants · correctif vide · sans progrès | — | 223 | 0,05583 |
| `clack-async-autocomplete-options` | × 0/82 · 643/643 existants · correctif vide · sans progrès | × 0/82 · 643/643 existants · correctif vide · sans progrès | — | 241 | 0,06652 |
| `sqlite-utils-safe-import-checkpoints` | × 0/60 · 1038/1038 existants · correctif vide · sortie vide | incident | — | 32 | 0,01142 |
| `eicrud-keyset-pagination-cursor` | × 0/14 · 168/168 existants · correctif vide · sans progrès | incident | — | 61 | 0,01110 |
| `kgateway-consistent-hash-policy` | × 0/2 · 214/214 existants · correctif vide · sans progrès | incident | — | 42 | 0,00935 |
| `fastapi-deprecation-response-headers` | × 73/137 · 3133/3134 existants · sortie vide | × 0/137 · 3134/3134 existants · correctif vide · sans progrès | — | 355 | 0,08119 |
| `python-statemachine-state-data-scoping` | × 0/72 · 1286/1286 existants · correctif vide · sans progrès | — | — | 185 | 0,07051 |
| `ofetch-per-origin-circuit-breaker` | × 0/47 · 13/13 existants · correctif vide · sortie vide | — | — | 27 | 0,01398 |
| `task-task-graph-export` | × 0/20 · 17/17 existants · correctif vide · sans progrès | × 0/20 · 17/17 existants · correctif vide · sans progrès | — | 260 | 0,08628 |

Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. Les contrôles partiels ne rapportent aucun point de résolution.

## Bird 35 · les 20 tâches

Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. Les nouvelles exigences et les tests existants sont séparés pour les dépôts. Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.

[Vérifications](checks35.csv) · [Mesures](trials35.csv)

[Incidents et réserves](incidents35.csv) · 14 essais hors score, dont 12 remplacés. Ces essais comptent 1788 appels avec reçu et 0.531811136 USD observés, exclus du tableau. Seuls les incidents techniques peuvent être remplacés.

Réserve supplémentaire sur l’ensemble des essais · 0.170000000 USD. Le montant final est inconnu. Les lignes notées avec une réserve affichent — en USD. Aucun classement par coût ou score combiné.

### Terminal-Bench 2.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `bn-fit-modify` | × 6/9 | × 7/9 | ✓ 9/9 | 99 | 0,02056 |
| `adaptive-rejection-sampler` | ✓ 9/9 | ✓ 9/9 | ✓ 9/9 | 187 | 0,12456 |
| `fix-ocaml-gc` | × 0/1 · sans progrès | × 0/1 · sans progrès | × 0/1 · sans progrès | 935 | 0,28720 |
| `sqlite-with-gcov` | ✓ 3/3 | ✓ 3/3 | ✓ 3/3 | 68 | 0,00757 |
| `configure-git-webserver` | ✓ 1/1 | × 0/1 | ✓ 1/1 | 78 | 0,01977 |
| `query-optimize` | × 4/6 | × 5/6 | incident | 65 | 0,01688 |
| `code-from-image` | ✓ 2/2 | × 1/2 | ✓ 2/2 | 310 | 0,06418 |
| `tune-mjcf` | ✓ 4/4 | incident | × 2/4 · sans progrès | 156 | 0,03702 |
| `gcode-to-text` | × 1/2 · sortie vide | × 1/2 · sans progrès | × 1/2 | 456 | 0,13618 |

### DeepSWE 1.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `boa-hierarchical-evaluation-cancellation` | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | 1052 | 0,38727 |
| `koota-pair-relation-tracking` | × 0/38 · 172/172 existants · correctif vide · sortie vide | × 0/38 · 172/172 existants · correctif vide · sortie vide | × 0/38 · 172/172 existants · correctif vide · sortie vide | 117 | 0,01679 |
| `bandit-structured-nosec-directives` | × 0/69 · 282/282 existants · correctif vide · sortie vide | × 0/69 · 282/282 existants · correctif vide · sans progrès | × 0/69 · 282/282 existants · correctif vide · sans progrès | 353 | 0,11016 |
| `clack-async-autocomplete-options` | × 0/82 · 643/643 existants · correctif vide · sans progrès | × 0/82 · 643/643 existants · correctif vide · sortie vide | × 54/82 · 617/643 existants · sans progrès | 700 | 0,24293 |
| `sqlite-utils-safe-import-checkpoints` | × 0/60 · 1038/1038 existants · correctif vide · sans progrès | × 0/60 · 1038/1038 existants · correctif vide · sans progrès | × 0/60 · 375/1038 existants · sans progrès | 639 | 0,18561 |
| `eicrud-keyset-pagination-cursor` | × 4/14 · 164/168 existants · sans progrès | × 8/14 · 164/168 existants · sans progrès | × 0/14 · 168/168 existants · correctif vide · sortie vide | 538 | 0,11749 |
| `kgateway-consistent-hash-policy` | × 0/2 · 214/214 existants · sans progrès | × 0/2 · 214/214 existants · correctif vide · sans progrès | × 0/2 · 214/214 existants · correctif vide · sortie vide | 658 | 0,29982 |
| `fastapi-deprecation-response-headers` | × 0/137 · 3134/3134 existants · correctif vide · sortie vide | × 56/137 · 0/3134 existants · sans progrès | × 0/137 · 3134/3134 existants · correctif vide · sans progrès | 806 | 0,27367 |
| `python-statemachine-state-data-scoping` | × 0/72 · 1286/1286 existants · correctif vide · sans progrès | × 0/72 · 1286/1286 existants · correctif vide · sortie vide | × 0/72 · 1286/1286 existants · correctif vide · sortie vide | 318 | 0,08035 |
| `ofetch-per-origin-circuit-breaker` | × 0/47 · 13/13 existants · correctif vide · sans progrès | ✓ 47/47 · 13/13 existants | × 0/47 · 13/13 existants · correctif vide · sans progrès | 1019 | 0,34041 |
| `task-task-graph-export` | × 0/20 · 17/17 existants · correctif vide · sans progrès | × 0/20 · 17/17 existants · correctif vide · sans progrès | × 0/20 · 17/17 existants · correctif vide · sortie vide | 416 | 0,11055 |

Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. Les contrôles partiels ne rapportent aucun point de résolution.

# Résultats du tirage fixe de 20 tâches

![Avancement, scores et positions par version](progression-fr.svg)

[English chart](progression-en.svg)

Chaque version conserve les mêmes 9 tâches de terminal et 11 tâches de dépôt, trois fois chacune. Le taux provisoire utilise les essais notés, échecs compris. Le tableau comparatif attend trois verdicts par tâche. Les bornes supposent tous les essais manquants réussis, puis tous échoués. Aucun essai manquant ne contribue au taux observé.

| Série | Banc | Couverture | Réussis / notés | Taux | Position indicative | Meilleur score public sur le tirage |
|---|---|---:|---:|---:|---:|---|
| [Bird 35](trials35.csv) | terminal-bench-2.1 | 7/87 · 8,05 % | 12/25 | 48,00 % | Bornes 13–17/26 | 66,67 % · Cline, goose |
| [Bird 35](trials35.csv) | deep-swe | 11/108 · 10,19 % | 1/33 | 3,03 % | 26/26 | 72,73 % · DeepSeek Harness |
| [Bird 35](trials35.csv) | Macro | 18/195 · 9,23 % | — | — | Place fixée · 26/26 | 65,15 % · goose |
| [Bird 52](trials52.csv) | terminal-bench-2.1 | 8/87 · 9,20 % | 11/26 | 42,31 % | Bornes 17–19/26 | 66,67 % · Cline, goose |
| [Bird 52](trials52.csv) | deep-swe | 9/108 · 8,33 % | 0/31 | 0,00 % | Place fixée · 26/26 | 72,73 % · DeepSeek Harness |
| [Bird 52](trials52.csv) | Macro | 17/195 · 8,72 % | — | — | Place fixée · 26/26 | 65,15 % · goose |

Chaque position insère Bird parmi 25 harnais sur les mêmes tâches, avant arrondi. Le signe = indique une égalité. La macro fait la moyenne des deux taux. Les résultats publics proviennent des archives [Terminal-Bench](../qwen-terminal-bench-2.1.csv) et [DeepSWE](../qwen-deep-swe.csv) de Harness Hub 0.1.19. Les essais de Bird passent par Pearl Research et les sandboxes Hugging Face, avec un contrôleur indépendant. Les mesures ne constituent pas un classement officiel.

[Méthode](README.md) · [Calendrier](schedule.csv)

### Sensibilité aux tentatives manquantes

Chaque tâche pèse autant que les autres dans son banc, même si elle a moins de trois verdicts. La moyenne des deux bancs reste descriptive. Elle ne modifie ni le dénominateur initial ni le rang. [Audit de la méthode et prototype 72](method72.md) · [Sessions et correctifs 73](sessions73.md) · [Analyse de huit harnais](sessions76.md) · [Répétitions](sessions78.md) · [Contexte et Git](sessions79.md) · [Difficulté et rotation](../rotation/difficulty.md)

| Version | Terminal par tâche | DeepSWE par tâche | Moyenne des bancs |
|---|---:|---:|---:|
| Bird 35 | 46,30 % | 3,03 % | 24,66 % |
| Bird 52 | 40,74 % | 0,00 % | 20,37 % |

### Évolution à créneaux identiques

Chaque paire compare la même tâche et le même numéro d’essai, sur deux exécutions indépendantes. Les créneaux sans double verdict restent exclus. Les essais courts arrivent souvent en premier. Les écarts provisoires peuvent donc changer, même de signe. Ces résultats ne mesurent pas à eux seuls l’effet d’une modification du code.

| Bird 35 → 52 | Paires | Succès | Écart en points | Gagnés | Perdus | Appels | Minutes cumulées | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| terminal-bench-2.1 | 25 | 12/25 → 10/25 | -8,00 | 3 | 5 | 2354 → 2021 | 198,0 → 154,3 | 0,7139 → 0,6302 |
| deep-swe | 31 | 1/31 → 0/31 | -3,23 | 0 | 1 | 6435 → 4268 | 335,6 → 192,7 | 2,1281 → 1,2208 |

Les appels, les durées et l’inférence s’additionnent sur les seules paires affichées. Une facture en attente masque les deux coûts de la ligne. Les incidents et l’hébergement ne sont pas compris. Une durée moindre peut aussi indiquer un arrêt prématuré.

### Tâches avec trois verdicts dans chaque version

Ce contrôle a posteriori exclut toute tâche incomplète d’un côté ou de l’autre. Les 25 références sont recalculées sur cette même intersection. Les incidents peuvent modifier la composition du groupe. Ce sous-ensemble ne remplace ni le tirage enregistré ni le classement officiel.

| Banc | Tâches communes | Bird 35 | Bird 52 | Évolution | Meilleure référence |
|---|---:|---:|---:|---:|---|
| terminal-bench-2.1 | 7/87 · 8,05 % | 52,38 % · =13/26 | 38,10 % · =24/26 | -14,29 pts | goose · 76,19 % |
| deep-swe | 9/108 · 8,33 % | 3,70 % · 26/26 | 0,00 % · 26/26 | -3,70 pts | DeepSeek Harness · 74,07 % |
| Macro | 16/195 · 8,21 % | 28,04 % · 26/26 | 19,05 % · 26/26 | -8,99 pts | DeepSeek Harness · 67,99 % |

<a id="regularite"></a>

### Régularité sur les mêmes tâches

Les deux versions sont comparées sur les mêmes 16 tâches, avec trois essais par tâche et par version. La première mesure exige trois réussites. La dernière compte les tâches réussies au moins une fois. Elle suppose qu’un évaluateur sache reconnaître la bonne réponse parmi les tentatives.

| Banc | Mesure | Bird 35 | Bird 52 | Meilleure référence locale |
|---|---|---:|---:|---|
| terminal-bench-2.1 | 3 sur 3 | 28,57 % · =14/26 | 14,29 % · =24/26 | OpenClaw · 57,14 % |
| terminal-bench-2.1 | Essai moyen | 52,38 % · =13/26 | 38,10 % · =24/26 | goose · 76,19 % |
| terminal-bench-2.1 | Au moins 1 sur 3 | 71,43 % · =12/26 | 71,43 % · =12/26 | Antigravity, Qwen Code, goose, oppi · 100,00 % |
| deep-swe | 3 sur 3 | 0,00 % · =25/26 | 0,00 % · =25/26 | DeepSeek Harness, Oh My Pi · 44,44 % |
| deep-swe | Essai moyen | 3,70 % · 26/26 | 0,00 % · 26/26 | DeepSeek Harness · 74,07 % |
| deep-swe | Au moins 1 sur 3 | 11,11 % · 26/26 | 0,00 % · 26/26 | DeepSeek Harness, OpenHands SDK, fx, goose · 100,00 % |
| Macro | 3 sur 3 | 14,29 % · =25/26 | 7,14 % · 26/26 | DeepSeek Harness · 43,65 % |
| Macro | Essai moyen | 28,04 % · 26/26 | 19,05 % · 26/26 | DeepSeek Harness · 67,99 % |
| Macro | Au moins 1 sur 3 | 41,27 % · 26/26 | 35,71 % · 26/26 | goose · 100,00 % |

**terminal-bench-2.1** · Sur 7 tâches, 5 → 5 réussies au moins une fois et 2 → 1 réussies trois fois. Tâches réussies uniquement par Bird 35 · 0. Uniquement par Bird 52 · 0.

**deep-swe** · Sur 9 tâches, 1 → 0 réussies au moins une fois et 0 → 0 réussies trois fois. Tâches réussies uniquement par Bird 35 · 1. Uniquement par Bird 52 · 0.

**Évolution du score moyen** · -8,99 points, intervalle apparié à 95 % de -20,90 à +2,38 points. Cet intervalle contient zéro. Ces essais ne suffisent donc pas à départager les versions.

**Bird 52 face à DeepSeek Harness** · -48,94 points, intervalle apparié à 95 % de -62,17 à -34,91 points. Cette référence arrive en tête sur le score moyen de cet échantillon. La comparaison est descriptive et ne corrige pas la sélection du meilleur résultat parmi 25 références.

[Méthode de Harness Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py) · 2000 tirages avec remise par banc, graine 20261020. On conserve les trois tentatives de chaque tâche ensemble et on pondère les deux bancs à égalité. Les rangs bruts comptent les références strictement meilleures avant arrondi. Ils ne tiennent pas compte des groupes d’égalité statistique du classement officiel. La sélection après exclusion des incidents et les changements de contrôleur limitent l’interprétation.

#### Ressources sur ce même sous-ensemble

| Série | Essais | Succès | Appels | Minutes cumulées | Inférence USD | USD par succès |
|---|---:|---:|---:|---:|---:|---:|
| Bird 35 | 48 | 12 | 7553 | 460,3 | 2,40776 | 0,20065 |
| Bird 52 | 48 | 8 | 5727 | 295,3 | 1,71109 | 0,21389 |

Ces totaux incluent les échecs notés. Ils excluent les incidents et l’hébergement. Une réserve ouverte sur un essai retenu masque les coûts des deux versions. Le prix par succès divise le coût d’inférence total par le nombre de réussites. La durée cumulée ne mesure pas le temps d’attente d’un utilisateur. Les différences de fournisseur et de mesure ne permettent pas de classer les coûts face aux références.

[Contrôles Git et prototypes](experiments.md)

### Combien de changements sont arrivés au vérificateur de dépôts ?

**Bird 35** · 7/33 correctifs non vides. 26 comparaisons Git vides. Sur l’ensemble des tentatives de dépôt, les sorties inexploitables représentent 11/33 essais et les arrêts pour absence de progrès 21/33.

| Diff Git | Essais | Nouveaux tests réussis | Anciens tests préservés | Essais avec régression |
|---|---:|---:|---:|---:|
| Non vide | 7 | 169/356 | 1547/5378 | 5/7 |
| Vide | 26 | 0/1318 | 15544/15544 | 0/26 |

Les sommes de tests dépendent de la taille des dépôts. Un diff vide peut préserver tous les tests existants sans apporter de solution. Ces compteurs ne donnent aucun point partiel. Pour réussir, chaque essai doit satisfaire les deux suites intégralement.

**Bird 35** · moyenne possible de 23,74 % à 27,44 % (position théorique 26 sur 26). Ces deux extrêmes supposent que tous les verdicts manquants soient des échecs ou des succès. Ce sont des bornes arithmétiques sur ce tirage, sans estimation du résultat ni rang officiel.

**Bird 52** · 3/31 correctifs non vides. 28 comparaisons Git vides. Sur l’ensemble des tentatives de dépôt, les sorties inexploitables représentent 6/31 essais et les arrêts pour absence de progrès 25/31.

| Diff Git | Essais | Nouveaux tests réussis | Anciens tests préservés | Essais avec régression |
|---|---:|---:|---:|---:|
| Non vide | 3 | 73/253 | 3422/3429 | 2/3 |
| Vide | 28 | 0/1405 | 17111/17111 | 0/28 |

Les sommes de tests dépendent de la taille des dépôts. Un diff vide peut préserver tous les tests existants sans apporter de solution. Ces compteurs ne donnent aucun point partiel. Pour réussir, chaque essai doit satisfaire les deux suites intégralement.

**Bird 52** · moyenne possible de 20,37 % à 25,25 % (position théorique 26 sur 26). Ces deux extrêmes supposent que tous les verdicts manquants soient des échecs ou des succès. Ce sont des bornes arithmétiques sur ce tirage, sans estimation du résultat ni rang officiel.

### Où passe l’inférence sur DeepSWE ?

Chaque série couvre ses essais notés, y compris les échecs. Les temps agent sont additionnés. Les montants excluent machines et incidents. Une réserve sur un essai noté masque son montant de groupe et toutes les parts de cette série. Les groupes n’indiquent pas ce qui aurait pu être économisé.

| Bird | Résultat du vérificateur | Essais | Appels | Minutes | Inférence USD | Part des USD |
|---|---|---:|---:|---:|---:|---:|
| 35 | Diff vide | 26 | 4271 | 223,5 | 1,345444 | 62,1 % |
| 35 | Diff non vide en échec | 6 | 1745 | 86,2 | 0,593497 | 27,4 % |
| 35 | Réussite | 1 | 600 | 32,5 | 0,226119 | 10,4 % |
| 52 | Diff vide | 28 | 3605 | 165,9 | 1,061503 | 87,0 % |
| 52 | Diff non vide en échec | 3 | 663 | 26,8 | 0,159313 | 13,0 % |
| 52 | Réussite | 0 | 0 | 0,0 | 0,000000 | 0,0 % |

## Bird 52 · les 20 tâches

Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. Les nouvelles exigences et les tests existants sont séparés pour les dépôts. Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.

[Vérifications](checks52.csv) · [Mesures](trials52.csv)

[Incidents et réserves](incidents52.csv) · 23 essais hors score, dont 20 remplacés. Ces essais comptent 1731 appels avec reçu et 0.550088464 USD observés, exclus du tableau. Seuls les incidents techniques peuvent être remplacés.

Réserve supplémentaire sur l’ensemble des essais · 0.680000000 USD. Le montant final est inconnu. Les lignes notées avec une réserve affichent — en USD. Aucun classement par coût ou score combiné.

### Terminal-Bench 2.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `bn-fit-modify` | ✓ 9/9 | × 6/9 | ✓ 9/9 | 49 | 0,01273 |
| `adaptive-rejection-sampler` | ✓ 9/9 | × 6/9 · échéance | × 8/9 | 161 | 0,08863 |
| `fix-ocaml-gc` | × 0/1 · sans progrès | × 0/1 · sans progrès | × 0/1 · sans progrès | 427 | 0,08479 |
| `sqlite-with-gcov` | ✓ 3/3 | ✓ 3/3 | ✓ 3/3 | 66 | 0,00799 |
| `configure-git-webserver` | × 0/1 | ✓ 1/1 | × 0/1 | 68 | 0,01278 |
| `query-optimize` | × 5/6 | × 4/6 · échéance | incident | 26 | 0,00490 |
| `code-from-image` | × 1/2 | × 0/2 · sans progrès | ✓ 2/2 | 427 | 0,12877 |
| `tune-mjcf` | ✓ 4/4 | ✓ 4/4 | ✓ 4/4 | 313 | 0,08668 |
| `gcode-to-text` | × 1/2 | × 0/2 · sans progrès | × 1/2 | 552 | 0,21678 |

### DeepSWE 1.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `boa-hierarchical-evaluation-cancellation` | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | 464 | 0,12547 |
| `koota-pair-relation-tracking` | × 0/38 · 172/172 existants · correctif vide · sans progrès | × 0/38 · 172/172 existants · correctif vide · sans progrès | × 0/38 · 172/172 existants · correctif vide · sans progrès | 217 | 0,04298 |
| `bandit-structured-nosec-directives` | × 0/69 · 282/282 existants · sans progrès | × 0/69 · 282/282 existants · correctif vide · sans progrès | × 0/69 · 282/282 existants · correctif vide · sans progrès | 420 | 0,09916 |
| `clack-async-autocomplete-options` | × 0/82 · 643/643 existants · correctif vide · sans progrès | × 0/82 · 643/643 existants · correctif vide · sans progrès | × 0/82 · 643/643 existants · correctif vide · sans progrès | 410 | 0,12263 |
| `sqlite-utils-safe-import-checkpoints` | × 0/60 · 1038/1038 existants · correctif vide · sortie vide | × 0/60 · 1038/1038 existants · correctif vide · sans progrès | × 0/60 · 1038/1038 existants · correctif vide · sortie vide | 374 | 0,11577 |
| `eicrud-keyset-pagination-cursor` | × 0/14 · 168/168 existants · correctif vide · sans progrès | × 0/14 · 168/168 existants · correctif vide · sans progrès | incident | 242 | 0,05202 |
| `kgateway-consistent-hash-policy` | × 0/2 · 214/214 existants · correctif vide · sans progrès | × 0/2 · 214/214 existants · correctif vide · sortie vide | incident | 49 | 0,01017 |
| `fastapi-deprecation-response-headers` | × 73/137 · 3133/3134 existants · sortie vide | × 0/137 · 3134/3134 existants · correctif vide · sans progrès | × 0/137 · 3134/3134 existants · correctif vide · sans progrès | 464 | 0,10225 |
| `python-statemachine-state-data-scoping` | × 0/72 · 1286/1286 existants · correctif vide · sans progrès | × 0/72 · 1286/1286 existants · correctif vide · sortie vide | × 0/72 · 1286/1286 existants · correctif vide · sans progrès | 835 | 0,29379 |
| `ofetch-per-origin-circuit-breaker` | × 0/47 · 13/13 existants · correctif vide · sortie vide | × 0/47 · 13/13 existants · correctif vide · sans progrès | × 0/47 · 7/13 existants · sans progrès | 506 | 0,16295 |
| `task-task-graph-export` | × 0/20 · 17/17 existants · correctif vide · sans progrès | × 0/20 · 17/17 existants · correctif vide · sans progrès | × 0/20 · 17/17 existants · correctif vide · sans progrès | 287 | 0,09363 |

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

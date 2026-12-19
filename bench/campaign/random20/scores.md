# Résultats du tirage fixe de 20 tâches

![Avancement, scores et positions par version](progression-fr.svg)

[English chart](progression-en.svg)

Chaque version conserve les mêmes 9 tâches de terminal et 11 tâches de dépôt, trois fois chacune. Le taux provisoire utilise les essais notés, échecs compris. Le tableau comparatif attend trois verdicts par tâche. Les points manquants ne valent jamais zéro.

| Série | Banc | Couverture | Réussis / notés | Taux | Position indicative | Meilleur score public sur le tirage |
|---|---|---:|---:|---:|---:|---|
| [Bird 35](trials35.csv) | terminal-bench-2.1 | 6/87 · 6,90 % | 11/21 | 52,38 % | — | 66,67 % · Cline, goose |
| [Bird 35](trials35.csv) | deep-swe | 2/108 · 1,85 % | 0/23 | 0,00 % | — | 72,73 % · DeepSeek Harness |
| [Bird 35](trials35.csv) | Macro | 8/195 · 4,10 % | — | — | — | 65,15 % · goose |

Chaque position insère Bird parmi 25 harnais sur les mêmes tâches, avant arrondi. Le signe = indique une égalité. La macro fait la moyenne des deux taux. Les résultats publics proviennent des archives [Terminal-Bench](../qwen-terminal-bench-2.1.csv) et [DeepSWE](../qwen-deep-swe.csv) de Harness Hub 0.1.19. Les essais de Bird passent par Pearl Research et les sandboxes Hugging Face, avec un contrôleur indépendant. Les mesures ne constituent pas un classement officiel.

[Méthode](README.md) · [Calendrier](schedule.csv)

[Contrôles Git et prototypes](experiments.md)

### Combien de changements sont arrivés au vérificateur de dépôts ?

**Bird 35** · 3/23 correctifs non vides. 20 comparaisons Git vides. Arrêts sur tous les essais de dépôt notés, toutes causes de livraison confondues, dont 9 sorties inexploitables et 14 arrêts pour absence de progrès.

Si tous les essais en attente réussissaient, la moyenne de Bird 35 sur le tirage atteindrait au plus **46,63 %**. Cette borne arithmétique ne prédit pas le score final.

## Bird 35 · les 20 tâches

Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. Les nouvelles exigences et les tests existants sont séparés pour les dépôts. Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.

[Vérifications](checks35.csv) · [Mesures](trials35.csv)

[Incidents et réserves](incidents35.csv) · 12 essais hors score, dont 6 remplacés. Ces essais comptent 1594 appels avec reçu et 0.462181256 USD observés, exclus du tableau. Seuls les incidents techniques peuvent être remplacés.

Réserve supplémentaire sur l’ensemble des essais · 0.170000000 USD. Le montant final est inconnu. Les lignes notées avec une réserve affichent — en USD. Aucun classement par coût ou score combiné.

### Terminal-Bench 2.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `bn-fit-modify` | × 6/9 | × 7/9 | ✓ 9/9 | 99 | 0,02056 |
| `adaptive-rejection-sampler` | ✓ 9/9 | ✓ 9/9 | ✓ 9/9 | 187 | 0,12456 |
| `fix-ocaml-gc` | incident | × 0/1 · sans progrès | × 0/1 · sans progrès | 332 | 0,11738 |
| `sqlite-with-gcov` | ✓ 3/3 | ✓ 3/3 | ✓ 3/3 | 68 | 0,00757 |
| `configure-git-webserver` | ✓ 1/1 | × 0/1 | ✓ 1/1 | 78 | 0,01977 |
| `query-optimize` | — | incident | incident | — | — |
| `code-from-image` | ✓ 2/2 | × 1/2 | ✓ 2/2 | 310 | 0,06418 |
| `tune-mjcf` | incident | incident | × 2/4 · sans progrès | 110 | 0,02704 |
| `gcode-to-text` | × 1/2 · sortie vide | × 1/2 · sans progrès | × 1/2 | 456 | 0,13618 |

### DeepSWE 1.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `boa-hierarchical-evaluation-cancellation` | × 0/17 · 7/7 existants · correctif vide · sans progrès | × 0/17 · 7/7 existants · correctif vide · sans progrès | — | 637 | 0,21170 |
| `koota-pair-relation-tracking` | × 0/38 · 172/172 existants · correctif vide · sortie vide | × 0/38 · 172/172 existants · correctif vide · sortie vide | × 0/38 · 172/172 existants · correctif vide · sortie vide | 117 | 0,01679 |
| `bandit-structured-nosec-directives` | × 0/69 · 282/282 existants · correctif vide · sortie vide | × 0/69 · 282/282 existants · correctif vide · sans progrès | — | 245 | 0,08162 |
| `clack-async-autocomplete-options` | × 0/82 · 643/643 existants · correctif vide · sans progrès | — | — | 79 | 0,03712 |
| `sqlite-utils-safe-import-checkpoints` | × 0/60 · 1038/1038 existants · correctif vide · sans progrès | × 0/60 · 1038/1038 existants · correctif vide · sans progrès | × 0/60 · 375/1038 existants · sans progrès | 639 | 0,18561 |
| `eicrud-keyset-pagination-cursor` | × 4/14 · 164/168 existants · sans progrès | × 8/14 · 164/168 existants · sans progrès | incident | 367 | 0,08239 |
| `kgateway-consistent-hash-policy` | — | × 0/2 · 214/214 existants · correctif vide · sans progrès | × 0/2 · 214/214 existants · correctif vide · sortie vide | 263 | 0,14355 |
| `fastapi-deprecation-response-headers` | × 0/137 · 3134/3134 existants · correctif vide · sortie vide | — | × 0/137 · 3134/3134 existants · correctif vide · sans progrès | 267 | 0,06453 |
| `python-statemachine-state-data-scoping` | — | × 0/72 · 1286/1286 existants · correctif vide · sortie vide | × 0/72 · 1286/1286 existants · correctif vide · sortie vide | 267 | 0,07042 |
| `ofetch-per-origin-circuit-breaker` | × 0/47 · 13/13 existants · correctif vide · sans progrès | — | × 0/47 · 13/13 existants · correctif vide · sans progrès | 419 | 0,11429 |
| `task-task-graph-export` | × 0/20 · 17/17 existants · correctif vide · sans progrès | — | × 0/20 · 17/17 existants · correctif vide · sortie vide | 155 | 0,04355 |

Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. Les contrôles partiels ne rapportent aucun point de résolution.

# Résultats du tirage fixe de 20 tâches

![Avancement, scores et positions par version](progression-fr.svg)

[English chart](progression-en.svg)

Chaque version conserve les mêmes 9 tâches de terminal et 11 tâches de dépôt, trois fois chacune. Le taux provisoire utilise les essais notés, échecs compris. Le tableau comparatif attend trois verdicts par tâche. Les points manquants ne valent jamais zéro.

| Série | Banc | Couverture | Réussis / notés | Taux | Position indicative | Meilleur score public sur le tirage |
|---|---|---:|---:|---:|---:|---|
| [Bird 35](trials35.csv) | terminal-bench-2.1 | 0/87 · 0,00 % | 3/7 | 42,86 % | — | 66,67 % · Cline, goose |
| [Bird 35](trials35.csv) | deep-swe | 0/108 · 0,00 % | 0/6 | 0,00 % | — | 72,73 % · DeepSeek Harness |
| [Bird 35](trials35.csv) | Macro | 0/195 · 0,00 % | — | — | — | 65,15 % · goose |

Chaque position insère Bird parmi 25 harnais sur les mêmes tâches, avant arrondi. Le signe = indique une égalité. La macro fait la moyenne des deux taux. Les résultats publics proviennent des archives [Terminal-Bench](../qwen-terminal-bench-2.1.csv) et [DeepSWE](../qwen-deep-swe.csv) de Harness Hub 0.1.19. Les essais de Bird passent par Pearl Research et les sandboxes Hugging Face, avec un contrôleur indépendant. Les mesures ne constituent pas un classement officiel.

[Méthode](README.md) · [Calendrier](schedule.csv)

## Bird 35 · les 20 tâches

Chaque cellule montre le verdict puis les contrôles réussis. ✓ réussi, × échoué, — en attente. Les nouvelles exigences et les tests existants sont séparés pour les dépôts. Un correctif vide signifie que la comparaison des commits est vide. Cela ne permet pas de savoir si le modèle a modifié des fichiers sans les enregistrer dans Git.

[Vérifications](checks35.csv) · [Mesures](trials35.csv)

### Terminal-Bench 2.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `bn-fit-modify` | × 6/9 | × 7/9 | — | 69 | 0,01252 |
| `adaptive-rejection-sampler` | ✓ 9/9 | ✓ 9/9 | — | 156 | 0,08155 |
| `fix-ocaml-gc` | — | — | — | — | — |
| `sqlite-with-gcov` | — | ✓ 3/3 | — | 18 | 0,00196 |
| `configure-git-webserver` | — | × 0/1 | — | 19 | 0,00388 |
| `query-optimize` | — | — | — | — | — |
| `code-from-image` | — | — | — | — | — |
| `tune-mjcf` | — | — | — | — | — |
| `gcode-to-text` | × 1/2 · sortie vide | — | — | 89 | 0,02408 |

### DeepSWE 1.1

| Tâche | Essai 1 | Essai 2 | Essai 3 | Appels | USD |
|---|---|---|---|---:|---:|
| `boa-hierarchical-evaluation-cancellation` | — | × 0/17 · 7/7 existants · correctif vide · sans progrès | — | 315 | 0,11375 |
| `koota-pair-relation-tracking` | × 0/38 · 172/172 existants · correctif vide · sortie vide | × 0/38 · 172/172 existants · correctif vide · sortie vide | — | 40 | 0,00484 |
| `bandit-structured-nosec-directives` | — | — | — | — | — |
| `clack-async-autocomplete-options` | — | — | — | — | — |
| `sqlite-utils-safe-import-checkpoints` | — | — | — | — | — |
| `eicrud-keyset-pagination-cursor` | — | × 8/14 · 164/168 existants · sans progrès | — | 209 | 0,04217 |
| `kgateway-consistent-hash-policy` | — | — | — | — | — |
| `fastapi-deprecation-response-headers` | × 0/137 · 3134/3134 existants · correctif vide · sortie vide | — | — | 17 | 0,00611 |
| `python-statemachine-state-data-scoping` | — | — | — | — | — |
| `ofetch-per-origin-circuit-breaker` | — | — | — | — | — |
| `task-task-graph-export` | — | — | × 0/20 · 17/17 existants · correctif vide · sortie vide | 20 | 0,00263 |

Appels et montant d’inférence cumulés sur les essais notés de chaque ligne, hors hébergement. Les contrôles partiels ne rapportent aucun point de résolution.

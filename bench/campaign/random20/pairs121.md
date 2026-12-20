# 720 trajectoires publiques · Comparaisons à tâche et harnais identiques

[Lire les conclusions et les sources](study121.md) · [Données d’action](events121.csv) · [Signaux de test](signals121.csv)

Qwen4-35B-A3B-FP8, effort élevé. Panel de 20 tâches sur 195 (10,26 %). Douze harnais, trois essais par tâche. Les répétitions ne sont pas des tâches supplémentaires. Le tableau est descriptif. Bird a un seul essai par tâche et un fournisseur différent. Ses rangs locaux sur les premiers essais figurent dans [le tableau apparié](paired88.md).

| Harnais public | DeepSWE 11/108 | Terminal 9/87 | Appels médians DeepSWE | Appels médians Terminal |
|---|---:|---:|---:|---:|
| claude-code | 18/33 | 12/27 | 104 | 20 |
| openhands-sdk | 23/33 | 16/27 | 132 | 29 |
| deepseek-harness | 24/33 | 13/27 | 125 | 24 |
| grok-build | 20/33 | 10/27 | 146 | 32 |
| qwen-code | 18/33 | 16/27 | 82 | 21 |
| codex | 15/33 | 15/27 | 103 | 27 |
| copilot-cli | 13/33 | 13/27 | 93 | 18 |
| fx | 17/33 | 15/27 | 90 | 27 |
| mini-swe-agent | 16/33 | 11/27 | 78 | 31 |
| goose | 21/33 | 18/27 | 94 | 17 |
| pi | 13/33 | 11/27 | 77 | 13 |
| oppi | 15/33 | 15/27 | 90 | 21 |
| Ensemble | 213/396 | 165/324 | 100.5 | 25.0 |

## DeepSWE · Lire les résultats des commandes

Nombre de réussites officielles du vérificateur parmi les essais correspondant à chaque colonne. Les populations se recouvrent. Un marqueur positif désigne un fragment de sortie reconnu sans marqueur négatif sur la dernière version détectée. Cela ne garantit ni l’exécution intégrale ni le succès de la suite.

| Tâche | Tous | Revue et demande de commit après écriture | Marqueur local positif final sans négatif | Test apparent dans les deux premiers tours d’écriture |
|---|---:|---:|---:|---:|
| boa-hierarchical-evaluation-cancellation | 19/36 | 18/29 | 8/15 | 2/2 |
| koota-pair-relation-tracking | 19/36 | 19/32 | 7/11 | 9/13 |
| bandit-structured-nosec-directives | 8/36 | 6/26 | 4/16 | 1/3 |
| clack-async-autocomplete-options | 14/36 | 14/32 | 4/7 | 2/3 |
| sqlite-utils-safe-import-checkpoints | 21/36 | 19/31 | 17/27 | 3/4 |
| eicrud-keyset-pagination-cursor | 22/36 | 18/28 | 10/17 | 3/3 |
| kgateway-consistent-hash-policy | 20/36 | 16/28 | 8/12 | 0/5 |
| fastapi-deprecation-response-headers | 23/36 | 21/30 | 13/19 | 9/14 |
| python-statemachine-state-data-scoping | 9/36 | 7/27 | 5/21 | 2/5 |
| ofetch-per-origin-circuit-breaker | 30/36 | 28/30 | 2/2 | 2/2 |
| task-task-graph-export | 28/36 | 24/30 | 14/18 | 2/2 |
| Total | 213/396 | 190/323 | 92/165 | 35/56 |

Sur 3902 commandes à une seule sélection reconnue, 3863 ont une sortie texte associée dont 1396 sans marqueur interprétable. Les absences restent inconnues.

## Différences dans les groupes à verdicts mixtes

Un groupe réunit un harnais et une tâche. Chaque colonne compare les moyennes des réussites et échecs du même groupe, puis donne le même poids à chaque groupe où les deux existent. Écart en points pour les pourcentages. Les intervalles exploratoires à 95 % rééchantillonnent les tâches entières 4 000 fois, graine 121. Peu de tâches indépendantes, indicateurs corrélés et comparaisons multiples. Aucune conclusion causale.

### DeepSWE · 396 essais avant appariement

Les trois nombres de la dernière colonne indiquent dans combien de groupes la mesure est plus grande, égale ou plus petite en cas de réussite. Les positions et séquences sans écriture identifiée sont exclues des mesures correspondantes.

| Mesure | Groupes · tâches | Réussite | Échec | Écart | Intervalle | + / = / − |
|---|---:|---:|---:|---:|---:|---:|
| Appels du modèle | 82 · 11 | 110.7 | 111.9 | -1.2 | [-12.5, +10.2] | 41 / 0 / 41 |
| Tours avec plusieurs outils (%) | 82 · 11 | 12.5 | 12.5 | -0.0 | [-2.3, +1.8] | 39 / 10 / 33 |
| Position de la première écriture (%) | 80 · 11 | 24.7 | 27.1 | -2.3 | [-5.0, -0.1] | 35 / 0 / 45 |
| Écritures consécutives max. sans sonde | 80 · 11 | 14.6 | 14.9 | -0.3 | [-1.3, +0.9] | 38 / 2 / 40 |
| Alternances écriture → sonde → écriture | 80 · 11 | 6.8 | 6.8 | +0.0 | [-1.1, +1.0] | 41 / 3 / 36 |
| Test ou exemple après dernière écriture (%) | 80 · 11 | 84.4 | 78.1 | +6.2 | [-0.7, +12.8] | 18 / 52 / 10 |
| Suite après dernière écriture (%) | 80 · 11 | 84.4 | 76.9 | +7.5 | [+0.0, +14.4] | 19 / 51 / 10 |
| Commande de test identique rejouée sur la version finale (%) | 80 · 11 | 3.1 | 3.1 | +0.0 | [-3.0, +3.9] | 4 / 71 / 5 |
| Diff ou état Git après dernière écriture (%) | 80 · 11 | 96.9 | 87.5 | +9.4 | [+4.3, +14.8] | 13 / 64 / 3 |
| Commit demandé après dernière écriture (%) | 80 · 11 | 90.0 | 76.9 | +13.1 | [+5.3, +20.3] | 25 / 46 / 9 |
| Commandes identiques pour 100 commandes | 82 · 11 | 0.3 | 0.3 | -0.1 | [-0.3, +0.1] | 12 / 56 / 14 |
| Tours d’écriture pour 100 tours | 80 · 11 | 28.1 | 27.6 | +0.6 | [-0.4, +1.8] | 45 / 0 / 35 |

Signaux de sortie et de vérification sur 82 groupes mixtes.

| Mesure | Réussite | Échec | Écart | Intervalle |
|---|---:|---:|---:|---:|
| Commandes de test détectées | 9.44 | 9.62 | -0.18 | [-1.36, +0.95] |
| Sélections de tests distinctes | 5.55 | 5.45 | +0.10 | [-0.61, +0.70] |
| Sorties avec marqueur d’échec | 2.40 | 2.42 | -0.02 | [-0.52, +0.47] |
| Sorties sans marqueur concluant | 3.02 | 3.21 | -0.18 | [-0.74, +0.36] |
| Au moins un marqueur positif final (%) | 53.66 | 50.61 | +3.05 | [-10.00, +12.05] |
| Échec puis marqueur positif sur même sélection après modification (%) | 48.17 | 44.51 | +3.66 | [-4.60, +11.18] |
| Écritures contenant un marqueur de test | 6.42 | 6.37 | +0.05 | [-1.06, +1.07] |
| Marqueur de test dans les deux premiers tours d’écriture (%) | 17.07 | 9.76 | +7.32 | [+3.38, +10.84] |

Sensibilité de l’écart sur le premier marqueur de test avec tâche retirée à tour de rôle, de +6.0 à +8.6 points et harnais retiré à tour de rôle, de +4.6 à +9.7 points.

### DeepSWE avec revue et demande de commit après écriture · 323 essais avant appariement

Les trois nombres de la dernière colonne indiquent dans combien de groupes la mesure est plus grande, égale ou plus petite en cas de réussite. Les positions et séquences sans écriture identifiée sont exclues des mesures correspondantes.

| Mesure | Groupes · tâches | Réussite | Échec | Écart | Intervalle | + / = / − |
|---|---:|---:|---:|---:|---:|---:|
| Appels du modèle | 66 · 11 | 108.7 | 117.5 | -8.8 | [-31.3, +5.8] | 30 / 0 / 36 |
| Tours avec plusieurs outils (%) | 66 · 11 | 12.7 | 13.1 | -0.4 | [-2.1, +1.2] | 29 / 7 / 30 |
| Position de la première écriture (%) | 66 · 11 | 24.8 | 24.8 | +0.0 | [-1.5, +1.7] | 31 / 0 / 35 |
| Écritures consécutives max. sans sonde | 66 · 11 | 14.5 | 14.4 | +0.0 | [-1.0, +1.2] | 30 / 4 / 32 |
| Alternances écriture → sonde → écriture | 66 · 11 | 6.7 | 7.3 | -0.7 | [-2.8, +0.5] | 32 / 2 / 32 |
| Test ou exemple après dernière écriture (%) | 66 · 11 | 86.4 | 85.6 | +0.8 | [-6.5, +6.2] | 6 / 54 / 6 |
| Suite après dernière écriture (%) | 66 · 11 | 86.4 | 84.8 | +1.5 | [-5.9, +6.8] | 7 / 53 / 6 |
| Commande de test identique rejouée sur la version finale (%) | 66 · 11 | 3.8 | 3.8 | +0.0 | [-5.0, +6.2] | 3 / 59 / 4 |
| Diff ou état Git après dernière écriture (%) | 66 · 11 | 100.0 | 100.0 | +0.0 | [+0.0, +0.0] | 0 / 66 / 0 |
| Commit demandé après dernière écriture (%) | 66 · 11 | 100.0 | 100.0 | +0.0 | [+0.0, +0.0] | 0 / 66 / 0 |
| Commandes identiques pour 100 commandes | 66 · 11 | 0.2 | 0.3 | -0.1 | [-0.3, +0.1] | 8 / 47 / 11 |
| Tours d’écriture pour 100 tours | 66 · 11 | 28.0 | 27.8 | +0.2 | [-0.8, +1.5] | 38 / 0 / 28 |

Signaux de sortie et de vérification sur 66 groupes mixtes.

| Mesure | Réussite | Échec | Écart | Intervalle |
|---|---:|---:|---:|---:|
| Commandes de test détectées | 8.74 | 10.29 | -1.55 | [-3.16, -0.40] |
| Sélections de tests distinctes | 5.08 | 5.79 | -0.70 | [-1.56, -0.08] |
| Sorties avec marqueur d’échec | 2.20 | 2.63 | -0.42 | [-1.15, +0.13] |
| Sorties sans marqueur concluant | 2.76 | 3.48 | -0.73 | [-1.49, -0.12] |
| Au moins un marqueur positif final (%) | 54.55 | 59.85 | -5.30 | [-19.49, +4.88] |
| Échec puis marqueur positif sur même sélection après modification (%) | 46.21 | 53.03 | -6.82 | [-16.95, +2.17] |
| Écritures contenant un marqueur de test | 6.14 | 7.36 | -1.22 | [-3.83, +0.45] |
| Marqueur de test dans les deux premiers tours d’écriture (%) | 15.15 | 6.82 | +8.33 | [+0.69, +17.69] |

Sensibilité de l’écart sur le premier marqueur de test avec tâche retirée à tour de rôle, de +5.1 à +9.8 points et harnais retiré à tour de rôle, de +5.7 à +11.2 points.

### Terminal-Bench · 324 essais avant appariement

Les trois nombres de la dernière colonne indiquent dans combien de groupes la mesure est plus grande, égale ou plus petite en cas de réussite. Les positions et séquences sans écriture identifiée sont exclues des mesures correspondantes.

| Mesure | Groupes · tâches | Réussite | Échec | Écart | Intervalle | + / = / − |
|---|---:|---:|---:|---:|---:|---:|
| Appels du modèle | 47 · 8 | 38.6 | 42.9 | -4.3 | [-11.7, +2.0] | 22 / 1 / 24 |
| Tours avec plusieurs outils (%) | 47 · 8 | 6.7 | 5.1 | +1.5 | [+0.3, +2.8] | 23 / 11 / 13 |
| Position de la première écriture (%) | 44 · 7 | 34.5 | 32.3 | +2.3 | [-7.7, +11.7] | 26 / 0 / 18 |
| Écritures consécutives max. sans sonde | 44 · 7 | 5.0 | 6.3 | -1.3 | [-3.2, +0.7] | 19 / 3 / 22 |
| Alternances écriture → sonde → écriture | 44 · 7 | 0.6 | 1.8 | -1.1 | [-2.2, -0.1] | 8 / 18 / 18 |
| Test ou exemple après dernière écriture (%) | 44 · 7 | 25.0 | 21.6 | +3.4 | [-6.8, +17.1] | 8 / 28 / 8 |
| Suite après dernière écriture (%) | 44 · 7 | 0.0 | 0.0 | +0.0 | [+0.0, +0.0] | 0 / 44 / 0 |
| Commande de test identique rejouée sur la version finale (%) | 44 · 7 | 0.0 | 0.0 | +0.0 | [+0.0, +0.0] | 0 / 44 / 0 |
| Diff ou état Git après dernière écriture (%) | 44 · 7 | 0.0 | 0.0 | +0.0 | [+0.0, +0.0] | 0 / 44 / 0 |
| Commit demandé après dernière écriture (%) | 44 · 7 | 8.0 | 4.5 | +3.4 | [+0.0, +10.7] | 3 / 40 / 1 |
| Commandes identiques pour 100 commandes | 47 · 8 | 0.9 | 0.2 | +0.7 | [-0.0, +1.5] | 5 / 41 / 1 |
| Tours d’écriture pour 100 tours | 44 · 7 | 21.7 | 25.7 | -4.1 | [-6.5, -1.4] | 17 / 0 / 27 |

Sur Terminal-Bench, nombre de tâches se vérifient par d’autres moyens que les suites logicielles reconnues. Les zéros de détection ne permettent pas de conclure à l’absence de contrôle.

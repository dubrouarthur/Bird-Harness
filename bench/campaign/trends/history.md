# Bird Harness · Historique des évaluations

[Tirage aléatoire sur les deux bancs](../random20/scores.md) · [Audit Git et prototypes](../random20/experiments.md)

**Après extension à huit tâches, Bird passe de 17 à 18 réussites sur 24, soit 75 % et une 13ᵉ place ex æquo sur 26 à titre indicatif.** La [comparaison élargie](../round35/expanded.md) inclut les quatre tâches du pilote. Sur ces huit tâches, Copilot CLI, ZCode et mini-swe-agent obtiennent chacun 21 réussites sur 24. Le [tirage aléatoire sur 20 tâches](../random20/scores.md) se poursuit séparément. Les environnements diffèrent. Bird n’a pas de rang officiel sur [Harness Hub 0.1.19](../../ranking.md).

## Code avec Qwen4‑35B‑A3B, effort élevé

Chaque ligne compte uniquement les tâches de terminal ayant **trois verdicts valides pour la même version**. Une réussite ou un échec vérifié à l’échéance compte. Une interruption budgétaire ou technique écarte la tâche entière. Les pourcentages indiquent la part des 87 tâches Terminal-Bench 2.1 et des 195 tâches des deux bancs. Les adaptations locales de DeepSWE 1.1 restent hors du décompte des 108 tâches de ce banc. Les lignes se recoupent et ne s’additionnent pas.

| Série | Essais réussis | Taux | Terminal-Bench | Ensemble | Appels | USD locaux |
|---|---:|---:|---:|---:|---:|---:|
| [26](../three26.csv) | 9/12 | 75,0 % | 4/87 · 4,60 % | 4/195 · 2,05 % | 301 | 0,14005 |
| [27](../three27.csv) | 10/12 | 83,3 % | 4/87 · 4,60 % | 4/195 · 2,05 % | 291 | 0,10283 |
| [32](../six_tasks/trials.csv) | 17/18 | 94,4 % | 6/87 · 6,90 % | 6/195 · 3,08 % | 615 | 0,23658 |
| [33](../twelve/trials.csv) | 23/27 | 85,2 % | 9/87 · 10,34 % | 9/195 · 4,62 % | 694 | 0,21389 |
| [34](../round34/trials.csv) | 22/30 | 73,3 % | 10/87 · 11,49 % | 10/195 · 5,13 % | 1 355 | 0,39301 |
| [35 · stable rejouée](../round35/trials.csv) | 8/12 | 66,7 % | 4/87 · 4,60 % | 4/195 · 2,05 % | 421 | 0,20114 |
| [35 · candidate](../round35/trials.csv) | 10/12 | 83,3 % | 4/87 · 4,60 % | 4/195 · 2,05 % | 264 | 0,13049 |
| [35 · stable élargie](../round35/expanded.md) | 17/24 | 70,8 % | 8/87 · 9,20 % | 8/195 · 4,10 % | 714 | 0,31140 + réserve |
| [35 · candidate élargie](../round35/expanded.md) | 18/24 | 75,0 % | 8/87 · 9,20 % | 8/195 · 4,10 % | 557 | 0,28008 + réserve |

Une requête par version reste sans facture définitive sur Raman, avec 0,17 USD en réserve par version. Les appels sans reçu sont exclus de la colonne des appels. Les lignes élargies comprennent les lignes du pilote.

Appels et coûts portent sur les seuls essais retenus, échecs compris. Le tableau ne mesure donc pas la facture de campagne. La quantification était inconnue pour 26 et 27, puis annoncée FP8. Le [tirage de 20 tâches](../random20/README.md) fixe un objectif de couverture distinct.

### Que gagne chaque version à tâches identiques ?

- **[26 → 27](../repetitions.md)** · Une réussite de plus sur douze. La série 27 ajoute une vérification de progression. Le [rectificatif](../corrections.md) sur le fichier auxiliaire de l’épreuve asynchrone rétablit le premier passage à 2/4 puis 3/4. Ce premier passage est inclus dans les douze essais de chaque série.
- **[27 → 32](../six_tasks/README.md)** · Sur quatre tâches, 10/12 → 11/12 et 291 → 576 appels. Les deux nouvelles tâches apportent 6/6. Leur ajout explique une partie de la hausse du taux.
- **[32 → 33](../twelve/README.md)** · Sur cinq tâches complètes, 14/15 des deux côtés et 465 → 239 appels. L’archive compte les arrêts budgétaires comme échecs et donne 17/18 → 15/18 sur six tâches, puis 24/36 sur douze. Avec la règle des trois verdicts, cinq interruptions écartent SQLite, Raman et la tâche `regex-chess`.
- **[33 → 34](../round34/report.md)** · Sur les neuf tâches communes, 23/27 → 22/27 et 694 → 1 190 appels. La dixième tâche complète de la 34, Raman, donne 0/3. Les contrôles locaux sur dépôts donnent 0/8. La variante complète a été écartée.
- **[Stable → 35](../round35/report.md)** · Retour à la stable pour tester ensemble le rejet des lots invalides, la conservation des diagnostics au compactage et la lecture par plage de lignes. Le coût local par réussite passe de 0,02514 à 0,01305 USD. Sur quatre tâches, impossible d’isoler l’effet de chaque mécanisme.

- **[Extension à huit tâches](../round35/expanded.md)** · Sur les quatre tâches supplémentaires, la stable réussit 9/12 et la candidate 8/12. La perte sur regex-log réduit de moitié le gain observé sur le pilote. Sur l’ensemble, le gain d’un essai reste compatible avec la dispersion entre répétitions.

Sur les **trois tâches communes à toutes les séries** (annulation, planification et SPARQL), le [calcul à références fixes](fixed_score.py) utilise neuf essais par version. Le score simulé 70/30 combine résolution et coût aux tarifs du classement, normalisés sur les mêmes 25 harnais publics.

| Mesure | 26 | 27 | 32 | 33 | 34 | 35 stable | 35 candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Réussites sur 9 | 7 | 7 | 8 | 8 | 7 | 6 | 7 |
| Indice 70/30 | — | — | 69,32 | 82,09 | 64,64 | 58,37 | 75,16 |

Les séries 26 et 27 manquent de données sur le cache. Sur ce périmètre fixe, la 35 améliore la stable rejouée et reste derrière la 33.

## Premières campagnes sous d’autres limites

| Source | Résultat conservé | Limite de comparaison |
|---|---|---|
| [Pilote initial](../../pilot.md) | 1/4 pour chacun des trois modèles | Un essai par tâche et par modèle |
| [Qwen, 14 puis 48 étapes](../../qwen.csv) | 3/12 avec rappels à 14 étapes, 5/12 à 48 étapes sur les mêmes quatre tâches | Le temps et le volume de sortie changent aussi |
| [Extension Qwen et annexe](../../qwen.md) | 10/27 sur neuf tâches dont les quatre précédentes. Annexe distincte, Qwen et GLM 7/9 chacun, Inkling 1/4 | Cinq interruptions chez Inkling. Les anciennes séries conservent leurs règles de notation |
| [Essais exploratoires](../other-local.csv) | `u9-base` 5/9, `u9-test` 6/9, `u10-qwen` 10/12, `u11-qwen` 0/4 | Périmètres différents. Sur les deux tâches complètes de u9, 5/6 → 6/6 |
| [Rappel de limite de commandes](../../resultats.md) | G-code 0/3 → 0/3 | Une tâche choisie après échec |
| [Référence](../trials.csv), [20](../round20.csv), [21](../round21.csv) | 8/18 → 8/18 puis 8/17 → 7/17 sur les tâches communes. Totaux élargis de 12/26 et 9/25 pour 20 et 21 | Une tentative par tâche de terminal. Incidents et diagnostics exclus |
| [22, 23 et 25](../long-runs.md) | Essais longs de 22 à 23, 2/2 → 1/2 terminés à temps. Tomlkit, aucun commit et 0/12 contrôles locaux pour chacune des trois variantes | Horloge et limites modifiées. Aucun score DeepSWE |

## Outils et livraison Git

Ces contrôles évaluent les décisions du harnais avec des réponses prédéfinies. Ils ne mesurent pas la résolution par Qwen.

| Versions | Résultat sur les mêmes cas |
|---|---|
| [Contrôle Git](../git/README.md) | 13/17 → 15/17 sur des dépôts de test, puis 17/17 avec chemin et contenu explicitement fournis |
| [v024 → v026](../edits/README.md) | Retour des lignes éditées ou signalement de troncature 2/6 → 6/6. Contenu final correct dans les six cas des deux versions |
| [27 → 28](../guards/README.md) | Ciblage des lignes 12/30 → 30/30 et verdicts de tests 9/18 → 18/18 |
| [28 → 29](../guards/runners.md) | Jest et Vitest 8/18 → 18/18, ensemble élargi 56/66 → 66/66 |
| [29 → 30](../delivery/README.md) | Livraison Git 8/34 → 34/34. Aucun commit dans les huit cas interdits |
| [30 → 31](../scope/README.md) | Vérification de la bonne révision 21/66 → 66/66 |
| [31 → 32p](../six_tasks/selection/README.md) | Interprétation des sélections partielles de pytest 8/36 → 36/36 |
| [Relecture Git](../git-review/README.md) | Quatre rappels superflus éliminés en CLI. Contrôles web 12/18 → 18/18 |
| [34](../round34/delivery/README.md) | Sur 21 scénarios, sept travaux corrects à l’écran sont incomplets ou incorrects dans le commit |
| [35](../round35/concurrency/README.md) | Le contrôle de reprise détecte 16 défauts simulés sur 16. Deux [entrées discriminantes](../round35/contrast/README.md) séparent trois paires de variantes |

**[Suivi expérimental 35 à 38](../round35/followup.md)**

- **35 → 36, avec Qwen.** Le rappel de livraison Git reste sans effet démontré sur Tomlkit. Une tentative par variante, zéro commit, 0/12 contrôles locaux et 94 → 224 appels (0,02402 → 0,07141 USD). Le déclenchement du rappel n’est pas établi.
- **37, sans modèle.** Les deux rappels, diagnostic après échec puis livraison, sont les seuls à couvrir toute la séquence dans la simulation. Les quatre configurations passent les 32 contrôles de protection.
- **37 → 38, sans modèle.** Distinguer détection et émission du rappel et retirer les couleurs des sorties porte les décisions correctes de 5/9 à 9/9. Aucun commit effectué.

## Documents

La [première grille](../../documents/README.md) donne 17/18 en référence, 16/18 avec relance et 15/18 avec consigne de relecture. La [deuxième série](../../quality/README.md) porte sur huit nouvelles demandes répétées trois fois. Une consigne de critique supplémentaire y obtient 13/24. Le tableau conserve le barème initial et la référence standard.

| Format | Référence standard | [20](../../quality/round20/README.md) | [21](../../quality/round21/README.md) | [22](../../quality/round22/README.md) |
|---|---:|---:|---:|---:|
| PowerPoint | 8/12 | 7/12 | 5/12 | 8/12 |
| Word | 6/12 | 6/12 | 7/12 | 6/12 |
| Total natif | 14/24 | 13/24 | 12/24 | 14/24 |
| Rendu PDF | 24/24 | 24/24 | 22/24 | 24/24 |

L’[audit de la grille](../../quality/audit/README.md) distingue fidélité des chiffres, présentation et structure modifiable. En [série 35](../round35/office/README.md), les neuf fichiers issus de scénarios fixes passent les contrôles de réouverture. Ce test de non-régression ne prolonge pas les scores avec modèle.

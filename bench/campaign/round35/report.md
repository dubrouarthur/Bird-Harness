# Bird 35 · pilote apparié sur Qwen4‑35B‑A3B

**8/12 pour la stable et 10/12 pour la candidate (+16,7 points).** Quatre tâches de Terminal-Bench 2.1, trois essais par tâche et par version. Aucun classement officiel de Bird.

Tâches en progrès 2 · en recul 0 · à égalité 2. Les flèches indiquent le passage de la stable à la candidate.

![Comparaison des deux versions](paired.svg)

## Changements testés

La série 35 repart de la stable. Bird vérifie les lots d’appels d’outils avant de les exécuter, retient les diagnostics lors du compactage et peut demander une plage de lignes précise. Ces mécanismes sont testés ensemble. La route mesurée reçoit des réponses JSON sans flux SSE. Les données ne permettent pas d’attribuer un gain à l’un d’eux. Les [exports Office](office/README.md), les [interruptions simulées](concurrency/README.md) et les [essais Git](followup.md) restent hors du score.

## Effet par tâche

| Tâche | Stable | Candidate | Écart en réussites | Appels | USD locaux |
|---|---:|---:|---:|---|---|
| `cancel-async-tasks` | 1/3 | 1/3 | 0 | 127 → 69 | 0,067166 → 0,025128 |
| `constraints-scheduling` | 3/3 | 3/3 | 0 | 32 → 24 | 0,009389 → 0,008262 |
| `sparql-university` | 2/3 | 3/3 | +1 | 120 → 85 | 0,031935 → 0,026610 |
| `sqlite-db-truncate` | 2/3 | 3/3 | +1 | 142 → 86 | 0,092655 → 0,070492 |

En retirant une tâche à la fois, l’écart de résolution varie de +11,1 à +22,2 points. Cette plage mesure la sensibilité à la sélection des tâches. Elle ne constitue pas un intervalle de confiance.

**Seulement quatre tâches distinctes.** Sur les 16 inversions possibles des étiquettes par tâche, 8 donnent un écart absolu au moins aussi grand que celui observé. Même sous hypothèse d’échangeabilité des versions, la plus petite proportion bilatérale possible est 2/16, soit 12,5 %. Le plan alterné ne garantit pas cette hypothèse. Les douze paires ne sont pas douze tâches indépendantes.

## Repères indicatifs sur ces quatre tâches

| Mesure | Stable | Position | Candidate | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 25,0 % | =24/26 | 75,0 % | =4/26 | 100,0 % · Copilot CLI, ZCode, mini-swe-agent |
| USD simulés/essai | 0,00512 | 25/26 | 0,00326 | 18/26 | 0,00163 · pi |
| USD simulés/réussite | 0,00768 | 26/26 | 0,00391 | 17/26 | 0,00177 · pi |
| Indice simulé 70/30 | 56,19 | 26/26 | 73,29 | 15/26 | 94,17 · pi |
| Appels/essai | 35,1 | 26/26 | 22,0 | 25/26 | 8,9 · Crush |
| Secondes/essai | 219,0 | 10/26 | 143,0 | 2/26 | 142,7 · oppi |

Chaque position compare une seule version de Bird aux 25 harnais publics sur ces mêmes tâches. Le signe = indique une égalité exacte. Le coût par réussite exclut les harnais sans réussite. L’indice commun additionne 70 fois le taux de réussite divisé par le meilleur taux et 30 fois le coût minimal par essai divisé par celui du harnais, sur les 25 contrôles et les deux versions de Bird.

Les prix simulés appliquent la [grille du classement](../next24/comparison.md) aux volumes de Bird. Le cache est reconstitué à partir de chaque reçu Pearl soldé. Les différences de fournisseur, de machine, de chronométrage et de règles d’arrêt avec Harbor empêchent d’en déduire un rang ou un gain de vitesse.

## Consommation observée

| Version | USD soldés | USD/essai | USD/réussite | Entrées | En cache | Sorties | Appels | Lectures bornées/lectures | Commandes | Écritures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Stable | 0,201144684 | 0,016762 | 0,025143 | 4 216 137 | 3 335 808 | 519 747 | 421 | 0/16 | 300 | 97 |
| Candidate | 0,130492004 | 0,010874 | 0,013049 | 2 393 053 | 1 779 968 | 335 429 | 264 | 1/7 | 188 | 56 |

Les 24 essais totalisent **0,331636688 USD** de reçus d’inférence. Les lectures, commandes et écritures comptent des propositions du modèle. Une lecture bornée indique un argument entier `to_line` dans `project_read`. Le nombre d’actions effectivement exécutées peut différer.

## Les douze paires

Dans chaque cellule, la version stable précède la candidate. ✓ réussite, × échec. Les USD sont les montants locaux soldés.

| Tâche | Essai | Verdict | Appels | Secondes | USD | Lectures bornées/lectures proposées |
|---|---:|---|---|---|---|---|
| `cancel-async-tasks` | 1 | ✓ → × | 95 → 19 | 900,0 → 99,8 | 0,055897 → 0,006968 | 0/12 → 0/0 |
| `constraints-scheduling` | 1 | ✓ → ✓ | 18 → 9 | 58,0 → 36,4 | 0,004741 → 0,003138 | 0/0 → 0/0 |
| `sparql-university` | 1 | ✓ → ✓ | 43 → 14 | 155,2 → 61,2 | 0,012019 → 0,004830 | 0/0 → 0/2 |
| `sqlite-db-truncate` | 1 | ✓ → ✓ | 16 → 31 | 190,1 → 288,4 | 0,016828 → 0,026599 | 0/0 → 0/0 |
| `cancel-async-tasks` | 2 | × → × | 19 → 10 | 132,4 → 86,2 | 0,008216 → 0,005264 | 0/0 → 0/0 |
| `constraints-scheduling` | 2 | ✓ → ✓ | 6 → 6 | 31,4 → 31,8 | 0,002313 → 0,002129 | 0/0 → 0/0 |
| `sparql-university` | 2 | × → ✓ | 19 → 9 | 95,9 → 66,1 | 0,005917 → 0,004548 | 0/2 → 0/0 |
| `sqlite-db-truncate` | 2 | × → ✓ | 43 → 40 | 232,3 → 347,0 | 0,020367 → 0,034359 | 0/0 → 0/0 |
| `cancel-async-tasks` | 3 | × → ✓ | 13 → 40 | 54,5 → 286,6 | 0,003053 → 0,012896 | 0/0 → 1/3 |
| `constraints-scheduling` | 3 | ✓ → ✓ | 8 → 9 | 32,2 → 33,0 | 0,002334 → 0,002995 | 0/0 → 0/0 |
| `sparql-university` | 3 | ✓ → ✓ | 58 → 62 | 181,6 → 268,6 | 0,014000 → 0,017231 | 0/2 → 0/2 |
| `sqlite-db-truncate` | 3 | ✓ → ✓ | 83 → 15 | 564,4 → 111,6 | 0,055460 → 0,009535 | 0/0 → 0/0 |

## Protocole et limites

Les deux versions ont été programmées en alternant l’ordre de soumission d’une paire à l’autre, avec exécution parallèle. L’ordre de fin et les conditions de cache peuvent donc varier. Le plan reprend les quatre premières tâches Terminal du calendrier. Chaque paire partage tâche, numéro d’essai, effort élevé, route Pearl et délai. Aucune graine commune n’est supposée. Les verdicts vérifiés à l’échéance sont conservés. Une interruption, un incident technique, une réserve non soldée ou une paire incomplète empêche le calcul.

Stable `93098a191da36d73cfc5d9cc19bdec9343b095bc` · candidate `2cec4ec8c5e7a18bc5f0b59ac3cb8ce8008d6762`.

Ces tâches de développement déjà utilisées ne représentent ni les 195 tâches du classement ni les capacités de Bird sur DeepSWE ou les documents.

[Paires](trials.csv) · [Plan](../next24/schedule.csv) · [Références 0.1.19](../next24/pricing/task_metrics.csv) · [Calcul](report.py)

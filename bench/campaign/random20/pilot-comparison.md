# Dépôts · six essais ciblés

[Tirage de référence](scores.md) · [Méthode et limites](experiments.md)

Les six tâches portent sur des demandes de modification de dépôts. Koota est l’un de ces dépôts. Les essais 53, 57, 58, 59 et 67 servent à diagnostiquer les échecs. Leurs résultats restent hors classement. Les chiffres indiquent les tests réussis sur les nouvelles exigences, puis les tests existants préservés. Un seul test en échec suffit à invalider la tâche. Une case vide indique un verdict indisponible.

| Tâche | Bird 52 | Pilote 53 | Pilote 57 | Pilote 58 | Pilote 59 | Pilote 67 |
|---|---|---|---|---|---|---|
| boa-hierarchical-evaluation-cancellation | ✗ 0/17 · 7/7 · vide | incident | incident | incident | — | incident |
| koota-pair-relation-tracking | ✗ 0/38 · 172/172 · vide | incident | incident | incident | — | — |
| bandit-structured-nosec-directives | ✗ 0/69 · 282/282 | incident | incident | incident | — | — |
| sqlite-utils-safe-import-checkpoints | ✗ 0/60 · 1038/1038 · vide | incident | ✗ 0/60 · 1038/1038 | — | — | — |
| eicrud-keyset-pagination-cursor | ✗ 0/14 · 168/168 · vide | incident | ✗ 0/14 · 168/168 · vide | — | — | — |
| ofetch-per-origin-circuit-breaker | ✗ 0/47 · 13/13 · vide | incident | ✗ 44/47 · 13/13 | — | — | — |

[Compteurs par essai noté](pilot-comparison.csv)

La mention « vide » indique une différence Git de zéro octet. Le nouveau contrôle de transmission et les compteurs d’historique des requêtes sont disponibles sur les pilotes 57, 58, 59 et 67. Un compteur absent ne vaut pas zéro. Les premières exécutions du pilote 53, interrompues sans verdict, figurent dans les [incidents du pilote](pilots.csv).

[Activité et coût de chaque tentative 58 terminée](attempts58.csv). Les contrôles qa58 utilisent trois dépôts synthétiques et restent distincts des six essais run58. Les colonnes vides indiquent une mesure indisponible. Les réserves ne sont pas des dépenses confirmées.

[Activité et coût de chaque tentative 67 terminée](attempts67.csv). Les contrôles qa67 utilisent trois dépôts synthétiques et restent distincts des six essais run67. Les colonnes vides indiquent une mesure indisponible. Les réserves ne sont pas des dépenses confirmées.

## Suivi des pilotes par version

Chaque créneau désigne une tâche fixée avant exécution. Le premier essai des mêmes six tâches est utilisé. Une différence Git non vide peut échouer aux contrôles. Les incidents restent hors score et leurs dépenses figurent dans le journal.

| Série | Résolus / notés | Diff non vide / notés | Incidents | Appels notés | Durée cumulée notée | Inférence notée |
|---|---:|---:|---:|---:|---:|---:|
| 57 | 0/3 | 2/3 | 3 | 1856 | 5349,1 s | 0,667636 USD |
| 58 | — | — | 3 | — | — | — |
| 67 | — | — | 1 | — | — | — |

[Journal des pilotes sur dépôts](deep-pilots.csv). Les durées additionnent les temps agent. Un tiret indique une donnée absente ou une facture en attente. Les frais de machines restent à part.

### Trois tentatives appariées sur de vrais dépôts

La 57 résout **0/3**, comme la 52 sur les mêmes tâches et indices d’essai. Les trois autres tentatives de la 57 ont subi un incident et restent hors de ce calcul. Les deux correctifs non vides sont arrivés intacts dans un autre environnement et ont pu y être appliqués.

| Tâche | Nouveaux contrôles en 52 | Nouveaux contrôles en 57 | Contrôles existants préservés par les deux | Appels 52 → 57 |
|---|---:|---:|---:|---:|
| sqlite-utils | 0/60 | 0/60 | 1 038/1 038 | 32 → 693 |
| Eicrud | 0/14 | 0/14 | 168/168 | 61 → 717 |
| ofetch | 0/47 | 44/47 | 13/13 | 27 → 446 |

Sur ces trois essais, le nombre total d’appels passe de 120 à 1 856 et le coût d’inférence de 0,036499 à 0,667636 USD, soit environ 18,3 fois plus. Les trois contrôles manquants sur ofetch suffisent à invalider l’essai. Le progrès partiel ne compense pas le surcoût. Aucune promotion de la 57. [Détail 52](trials52.csv) · [Détail 57 et frais des incidents](deep-pilots.csv).

## Trois dépôts synthétiques sur Qwen4‑35B‑A3B

Ces trois essais utilisent à chaque fois le même modèle en FP8, effort élevé, sur la route Pearl Research. Le modèle modifie un fichier et doit livrer son travail sur une branche locale. Le contrôleur exécute des cas supplémentaires sur une copie issue du commit et vérifie le périmètre Git. Les cas portent sur les bornes numériques, la déduplication ordonnée et l’arrondi de montants. Les durées sont cumulées, les frais de machines restent séparés.

| Version | Réussites | Appels | Temps agent | Inférence en USD |
|---|---:|---:|---:|---:|
| 57 | 3/3 | 43 | 102,5 s | 0,005051448 |
| 58 | 3/3 | 52 | 114,2 s | 0,006688376 |
| 67 | 3/3 | 47 | 102,5 s | 0,005711196 |
| 72 | 3/3 | 42 | 140,2 s | 0,005152884 |

[Mesures par essai](qa-comparison.csv). Un seul passage par tâche et par version. Ces cas courts vérifient le chemin de livraison. Ils ne permettent pas de prévoir le résultat d’un grand dépôt. Aucun n’entre dans le classement.

## Incidents des pilotes 58 et 67

Le 20 décembre 2026, une requête HTTP 402 et l’arrêt des appels en cours ont interrompu les créneaux 3, 4 et 7 de la 58 et le créneau 3 de la 67. Les quatre environnements sont fermés. Aucun verdict de vérification n’a été obtenu. Ces essais restent hors des taux de résolution et des comparaisons appariées. L’inférence confirmée sur ces essais représente 170 appels pour 0,049603432 USD. Une réservation distincte de 0,17 USD reste comptabilisée par prudence. Elle ne constitue pas une dépense confirmée. [Relevé des essais](deep-pilots.csv).

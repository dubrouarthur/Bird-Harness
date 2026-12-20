# Dépôts · six essais ciblés

[Tirage de référence](scores.md) · [Méthode et limites](experiments.md)

Les six tâches portent sur des demandes de modification de dépôts. Koota est l’un de ces dépôts. Les essais 53, 57, 58 et 59 servent à diagnostiquer les échecs. Leurs résultats restent hors classement. Les chiffres indiquent les tests réussis sur les nouvelles exigences, puis les tests existants préservés. Un seul test en échec suffit à invalider la tâche. Une case vide indique un verdict indisponible.

| Tâche | Bird 52 | Pilote 53 | Pilote 57 | Pilote 58 | Pilote 59 |
|---|---|---|---|---|---|
| boa-hierarchical-evaluation-cancellation | ✗ 0/17 · 7/7 · vide | incident | incident | — | — |
| koota-pair-relation-tracking | ✗ 0/38 · 172/172 · vide | incident | incident | — | — |
| bandit-structured-nosec-directives | ✗ 0/69 · 282/282 | incident | incident | — | — |
| sqlite-utils-safe-import-checkpoints | ✗ 0/60 · 1038/1038 · vide | incident | ✗ 0/60 · 1038/1038 | — | — |
| eicrud-keyset-pagination-cursor | ✗ 0/14 · 168/168 · vide | incident | ✗ 0/14 · 168/168 · vide | — | — |
| ofetch-per-origin-circuit-breaker | ✗ 0/47 · 13/13 · vide | incident | — | — | — |

[Compteurs par essai noté](pilot-comparison.csv)

La mention « vide » indique une différence Git de zéro octet. Le nouveau contrôle de transmission et les compteurs d’historique des requêtes sont disponibles sur les pilotes 57, 58 et 59. Un compteur absent ne vaut pas zéro. Les premières exécutions du pilote 53, interrompues sans verdict, figurent dans les [incidents du pilote](pilots.csv).

[Activité et coût de chaque tentative 58 terminée](attempts58.csv). Les contrôles qa58 utilisent trois dépôts synthétiques et restent distincts des six essais run58. Les colonnes vides indiquent une mesure indisponible. Les réserves ne sont pas des dépenses confirmées.

## Suivi des pilotes par version

Chaque créneau désigne une tâche fixée avant exécution. Le premier essai des mêmes six tâches est utilisé. Une différence Git non vide peut échouer aux contrôles. Les incidents restent hors score et leurs dépenses figurent dans le journal.

| Série | Résolus / notés | Diff non vide / notés | Incidents | Appels notés | Durée cumulée notée | Inférence notée |
|---|---:|---:|---:|---:|---:|---:|
| 57 | 0/2 | 1/2 | 3 | 1410 | 3860,4 s | 0,502012 USD |

[Journal des pilotes sur dépôts](deep-pilots.csv). Les durées additionnent les temps agent. Un tiret indique une donnée absente ou une facture en attente. Les frais de machines restent à part.

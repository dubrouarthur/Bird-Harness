# Bird 35 · huit tâches de terminal avec Qwen4‑35B‑A3B

**17/24 pour la stable et 18/24 pour Bird 35** (+4,2 points). Sur huit tâches, Bird 35 progresse sur 2, recule sur 1 et conserve le même nombre de réussites sur 5. Toutes les flèches vont de la stable vers Bird 35.

![Réussites et appels par tâche, par vague et au total](expanded.svg)

## Le résultat du pilote se retrouve-t-il dans la seconde vague ?

| Tâches | Réussites | Écart en points | Retrait d’une tâche, en points | Permutations extrêmes |
|---|---|---:|---|---:|
| Ensemble | 17/24 → 18/24 | +4,2 | 0,0 à +9,5 | 256/256 |
| Pilote | 8/12 → 10/12 | +16,7 | +11,1 à +22,2 | 8/16 |
| Extension | 9/12 → 8/12 | -8,3 | -11,1 à 0,0 | 16/16 |

Chaque vague réunit quatre tâches distinctes, avec trois répétitions par version. Le total reprend les 24 essais du [pilote](report.md) et les 24 essais suivants, sans double comptage. Le retrait d’une tâche mesure la sensibilité de l’écart à la sélection. Cette plage ne constitue pas un intervalle de confiance.

Pour chaque combinaison, on échange ou on conserve les versions sur une tâche entière. La dernière colonne compte les écarts absolus au moins aussi grands que celui observé parmi toutes les combinaisons. L’interprétation comme test bilatéral suppose des versions échangeables. L’ordre alterné de soumission ne garantit pas cette hypothèse. Il reste seulement huit tâches.

## Montants provisoires et durée

| Panel | Version | USD hors réserves | Réserves USD | Engagement maximal USD | Appels | s/essai | Entrées | Sorties |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Ensemble | Stable | 0,311398384 | 0,170000000 | 0,481398384 | 714 | 187,5 | 7 065 703 | 760 930 |
| Ensemble | Bird 35 | 0,280079312 | 0,170000000 | 0,450079312 | 557 | 172,4 | 6 225 360 | 680 284 |
| Pilote | Stable | 0,201144684 | 0,000000000 | 0,201144684 | 421 | 219,0 | 4 216 137 | 519 747 |
| Pilote | Bird 35 | 0,130492004 | 0,000000000 | 0,130492004 | 264 | 143,0 | 2 393 053 | 335 429 |
| Extension | Stable | 0,110253700 | 0,170000000 | 0,280253700 | 293 | 156,1 | 2 849 566 | 241 183 |
| Extension | Bird 35 | 0,149587308 | 0,170000000 | 0,319587308 | 293 | 201,8 | 3 832 307 | 344 855 |

Sur les 48 essais, **0,591477696 USD hors réserves** et **0,340000000 USD de réserves** représentent un engagement maximal de **0,931477696 USD**. Une réserve correspond à un appel interrompu sans facture confirmée. Elle reste décomptée du budget. Les volumes de jetons et les montants observés peuvent être incomplets.

- Stable · `raman-fitting` · essai 1 · 0,170000000 USD en réserve à l’échéance
- Bird 35 · `raman-fitting` · essai 3 · 0,170000000 USD en réserve à l’échéance

## Positions indicatives sur les mêmes tâches

Chaque version est insérée séparément parmi les 25 harnais publics. Le signe = indique une égalité exacte. Chaque sélection recalcule ses propres repères.

Les comparaisons financières et l’indice combiné restent suspendus pour les trois sélections tant que les appels à l’échéance ne sont pas rapprochés de leurs factures.

### Ensemble · 8 tâches

| Mesure | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 24 | 17 | =21/26 | 18 | =13/26 | 21 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 50,0 % | =20/26 | 62,5 % | =7/26 | 87,5 % · Copilot CLI, ZCode |
| Appels/essai | 29,8 | 26/26 | 23,2 | 25/26 | 11,1 · Mistral Vibe |
| Secondes/essai | 187,5 | 2/26 | 172,4 | 1/26 | 185,9 · oppi |

### Pilote · 4 tâches

| Mesure | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 25,0 % | =24/26 | 75,0 % | =4/26 | 100,0 % · Copilot CLI, ZCode, mini-swe-agent |
| Appels/essai | 35,1 | 26/26 | 22,0 | 25/26 | 8,9 · Crush |
| Secondes/essai | 219,0 | 10/26 | 143,0 | 2/26 | 142,7 · oppi |

### Extension · 4 tâches

| Mesure | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 9 | =1/26 | 8 | =19/26 | 9 · Antigravity, Bionic, Claude Code, Cline, Copilot CLI, Crush, DeepSeek Harness, Grok Build, Hermes Agent, Kimi Code, OpenClaw, OpenHands SDK, Qwen Code, Reasonix, ZCode, fx, mini-swe-agent, pi |
| Tâches à 3/3 | 75,0 % | =1/26 | 50,0 % | =17/26 | 75,0 % · Antigravity, Bionic, Claude Code, Cline, Copilot CLI, Crush, DeepSeek Harness, Grok Build, Hermes Agent, Kimi Code, OpenClaw, OpenHands SDK, Reasonix, ZCode, fx, pi |
| Appels/essai | 24,4 | 25/26 | 24,4 | 25/26 | 11,8 · Mistral Vibe |
| Secondes/essai | 156,1 | 2/26 | 201,8 | 2/26 | 151,8 · goose |

## Les trois essais de chaque tâche

✓ réussite · × échec. Les symboles suivent l’ordre des essais. Un arrêt à l’échéance conserve le verdict vérifié sur les fichiers figés.

| Vague | Tâche | Stable | Bird 35 | Appels | USD hors réserves |
|---|---|---|---|---|---|
| 1 | `cancel-async-tasks` | ✓ × × | × × ✓ | 127 → 69 | 0,067166 → 0,025128 |
| 1 | `constraints-scheduling` | ✓ ✓ ✓ | ✓ ✓ ✓ | 32 → 24 | 0,009389 → 0,008262 |
| 1 | `sparql-university` | ✓ × ✓ | ✓ ✓ ✓ | 120 → 85 | 0,031935 → 0,026610 |
| 1 | `sqlite-db-truncate` | ✓ × ✓ | ✓ ✓ ✓ | 142 → 86 | 0,092655 → 0,070492 |
| 2 | `regex-log` | ✓ ✓ ✓ | × ✓ ✓ | 31 → 32 | 0,025414 → 0,027780 |
| 2 | `log-summary-date-ranges` | ✓ ✓ ✓ | ✓ ✓ ✓ | 66 → 17 | 0,012432 → 0,003173 |
| 2 | `raman-fitting` | × × × | × × × | 148 → 202 | 0,047553 → 0,107523 |
| 2 | `merge-diff-arc-agi-task` | ✓ ✓ ✓ | ✓ ✓ ✓ | 48 → 42 | 0,024855 → 0,011112 |

## Protocole et limites

Le [calendrier](../next24/schedule.csv) fixe les huit premières tâches Terminal-Bench 2.1. Les deux vagues utilisent la même route Pearl, un effort élevé et les mêmes deux révisions. L’ordre des soumissions alterne entre les deux versions. Les essais sont parallèles, sans garantie de graine commune. Un incident, une interruption pour budget ou un trio incomplet bloque le calcul. Une réserve à l’échéance suspend uniquement les comparaisons financières.

Le pilote était connu avant l’extension. Ces tâches de développement déjà exposées couvrent 8 des 195 tâches du classement. Aucun rang officiel de Bird. L’environnement local, le cache et le chronométrage diffèrent de Harbor. On ne peut pas attribuer l’écart à un mécanisme précis ni déduire une supériorité générale de ce panel. Les documents et DeepSWE restent hors de ce calcul.

Stable `93098a191da36d73cfc5d9cc19bdec9343b095bc` · Bird 35 `2cec4ec8c5e7a18bc5f0b59ac3cb8ce8008d6762`.

[Pilote](trials.csv) · [Extension](stage2.csv) · [Références publiques](../next24/pricing/task_metrics.csv) · [Recalcul](expanded.py)

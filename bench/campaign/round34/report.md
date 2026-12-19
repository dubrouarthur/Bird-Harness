# Bird 34 · Qwen4‑35B‑A3B · effort élevé

**43/72 créneaux documentés.** Deux panels locaux distincts. Aucun rang officiel de Bird sur Harness Hub.

## Terminal-Bench 2.1 · tâches communes

**9/12 tâches comparables. Bird 33 obtient 23/27, Bird 34 obtient 22/27 (-3,7 points).** En hausse sur 1, en baisse sur 2, inchangé sur 6.

| Mesure | 33 | Position | 34 | Position | Meilleure référence |
|---|---:|---:|---:|---:|---|
| Réussites sur 27 | 23 | =7/26 | 22 | =9/26 | 26 · Copilot CLI |
| Tâches à 3/3 | 66,7 % | =7/26 | 66,7 % | =7/26 | 88,9 % · Copilot CLI |
| USD simulés/essai | 0,00278 | 1/26 | 0,00579 | 26/26 | 0,00284 · Codex |
| USD simulés/réussite | 0,00326 | 1/26 | 0,00710 | 25/26 | 0,00340 · fx |
| Indice simulé 70/30 | 91,92 | 4/26 | 73,64 | 22/26 | 92,81 · pi |
| Appels/essai | 25,7 | 25/26 | 44,1 | 26/26 | 12,5 · Hermes Agent |
| Secondes/essai | 130,1 | 1/26 | 228,4 | 5/26 | 183,9 · Codex |

![Tâches et appels comparés](paired.svg)

Chaque position insère une version de Bird parmi les 25 références sur ces seules tâches. Le signe = indique une égalité exacte. Le coût par réussite exclut les harnais sans réussite. L’indice commun rapporte la résolution au maximum (70 %) et le coût minimal par essai au coût de chacun (30 %) sur les 25 références et les deux versions de Bird.

Les coûts simulés utilisent les [tarifs du classement](../next24/comparison.md) et le cache reconstitué à partir des reçus Pearl. Une réserve ou un reçu incompatible empêche la simulation pour la version concernée et le calcul de l’indice commun.

Le score historique de Bird 33 reste 24/36. Ses arrêts pour budget, archivés en échecs, sont ici des interruptions comme pour Bird 34. Une seule interruption, absence ou erreur technique écarte la tâche entière des deux côtés. Un essai vérifié à l’échéance conserve le verdict du vérificateur. Un blocage de l’agent reste un échec si le vérificateur le constate.

✓ réussite · × échec · B budget · I infrastructure · Ø aucun appel soldé · « · » créneau absent. Les trois symboles de chaque série suivent l’ordre des essais.

| Tâche | 33 | 34 | Écart en réussites |
|---|---|---|---:|
| `cancel-async-tasks` | × ✓ ✓ | ✓ × ✓ | 0 |
| `constraints-scheduling` | ✓ ✓ ✓ | ✓ ✓ ✓ | 0 |
| `sparql-university` | ✓ ✓ ✓ | ✓ ✓ × | -1 |
| `sqlite-db-truncate` | ✓ B × | ✓ B ✓ | — |
| `regex-log` | ✓ ✓ ✓ | ✓ ✓ ✓ | 0 |
| `log-summary-date-ranges` | ✓ ✓ ✓ | ✓ ✓ ✓ | 0 |
| `raman-fitting` | × B × | × × × | — |
| `merge-diff-arc-agi-task` | ✓ ✓ ✓ | ✓ ✓ ✓ | 0 |
| `regex-chess` | B B B | I · · | — |
| `overfull-hbox` | × ✓ × | × × × | -1 |
| `largest-eigenval` | × ✓ ✓ | ✓ ✓ ✓ | +1 |
| `polyglot-c-py` | ✓ ✓ ✓ | ✓ ✓ ✓ | 0 |

## Dépôts · contrôles locaux sur des tâches DeepSWE 1.1

Pour un dépôt, la comparaison Git porte sur la base et le dernier commit. Les modifications non commitées sont absentes du patch évalué. Une différence vide ne dit pas si le travail est resté dans les fichiers ou si aucune modification n’a été effectuée. [Tests du mécanisme](delivery/README.md)

Les trois dernières colonnes comptent les essais notés avec livraison Git, tous les tests publics réussis et tous les contrôles locaux réussis, respectivement. Ces contrôles ne reproduisent pas le vérificateur officiel. Aucune comparaison avec les scores DeepSWE publics.

| Tâche | 34 | Livré | Public | Contrat |
|---|---|---:|---:|---:|
| `tomlkit-toml-table-converters` | × × × | 0/3 | 3/3 | 0/3 |
| `mobly-grouped-test-barriers` | × B × | 1/2 | 2/2 | 0/2 |
| `koota-deferred-mutation-buffer` | × · · | 0/1 | 1/1 | 0/1 |
| `anko-typed-variable-bindings` | × · · | 0/1 | 0/1 | 0/1 |
| `true-myth-iterable-collection-combinators` | · · · | — | — | — |
| `anko-default-function-arguments` | · · · | — | — | — |
| `fd-deterministic-multi-key-sorting` | · · · | — | — | — |
| `kea-atomic-signal-selectors` | · · · | — | — | — |
| `opa-rego-rule-profiling` | · · · | — | — | — |
| `adaptix-name-mapping-aliases` | × · · | 0/1 | 1/1 | 0/1 |
| `valibot-recursive-schema-composition` | · · · | — | — | — |
| `scriggo-method-declarations` | · · · | — | — | — |

## Couverture et coûts réels en USD

| Série | Lignes | Réussis/notés | B | I | Ø | Soldé | Réservé | Avec réserves |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 34 · Terminal | 34 | 24/32 | 1 | 1 | 0 | 0,455048376 | 0,170000000 | 0,625048376 |
| 34 · Dépôts | 9 | 0/8 | 1 | 0 | 0 | 0,371285040 | 0,000000000 | 0,371285040 |
| 33 · Terminal comparable | 27 | 23/27 | 0 | 0 | 0 | 0,213885904 | 0,000000000 | 0,213885904 |
| 34 · Terminal comparable | 27 | 22/27 | 0 | 0 | 0 | 0,346221328 | 0,000000000 | 0,346221328 |

**34 · lignes exportées uniquement.** 0,826333416 USD soldés et 0,170000000 USD réservés, soit 0,996333416 USD avec réserves. Les coûts incluent les incidents et les interruptions. Les deux dernières lignes isolent des sous-ensembles et ne s’ajoutent pas au total.

Candidat de recherche `1008e8046746bdd778e06d4099cea7c63a7c39f7` · Qwen4‑35B‑A3B FP8 sur Pearl Research via Hugging Face. Le correcteur Terminal utilise les consignes et les tests publics épinglés dans une image locale allégée. La seconde vague prend uniquement des emplacements encore vierges. Le fichier répertorie les appels dont le plafond de sortie a été abaissé lors de la réservation sous les anciennes règles de coût. Les colonnes de commandes et d’écritures comptent les propositions et ne garantissent pas leur exécution.

Ne retenir que les tâches complètes peut favoriser les tâches courtes. L’échantillon est restreint, la réservation des appels a changé, les machines, la route et les chronomètres diffèrent de Harbor. Ces écarts descriptifs ne démontrent ni gain causal ni avantage de vitesse.

[Essais 33](../twelve/trials.csv) · [Essais 34](trials.csv) · [Plan](../next24/schedule.csv) · [Références 0.1.19](../next24/pricing/task_metrics.csv) · [Calcul](report.py)

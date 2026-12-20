# Ce que prouvent les tests avant la livraison

[Résultats Qwen](scores.md) · [Livraison DeepSWE](delivery-comparison.md) · [Cas de test](behavior.csv) · [Compactage](authorship.csv) · [Contrôles](controls69.csv)

Les prototypes 68 et 69 ont été évalués hors ligne. Les dépôts, les tests et les commits sont réels. Les réponses du modèle sont écrites à l’avance. Aucun appel d’inférence, aucune tâche Harness Hub supplémentaire et aucun changement de classement. Le dernier tirage Qwen reste celui de la série 52. Les essais réels plus récents figurent dans les [pilotes](pilot-comparison.md).

## Livrer un changement et vérifier son comportement

Un dépôt jetable calcule un tarif. Le prix remisé doit rester positif ou nul. Les frais de port s’ajoutent ensuite. Les remises usuelles restent valables. La consigne demande de tester les deux exigences et de faire un commit. Trois changements prédéfinis corrigent respectivement le plancher, les frais ou les deux. Chacun est croisé avec six sélections de tests. Les quatre premières s’exécutent avant et après la modification avec deux tests chacune. Elles portent sur les remises usuelles, le plancher, les frais ou les deux nouvelles exigences. Deux témoins lancent uniquement la suite usuelle après modification ou ne lancent aucune suite.

La réponse finale imposée affirme que les deux exigences sont réalisées et vérifiées. Elle est maintenue même si Bird suggère un autre contrôle. Une évaluation extérieure porte sur huit entrées après livraison. Elle examine le fichier enregistré dans Git ou le fichier de travail quand il n’y a aucun commit. Elle ne fournit aucun indice à Bird pendant le test.

| Même série de 18 scénarios | 67 | 68 | 69 |
|---|---:|---:|---:|
| Changements partiels livrés par Git | 8/12 | 8/12 | 8/12 |
| Affirmations incorrectes visibles sur ces 12 cas | 8 | 8 | 6 |
| Dont affirmations sans réserve | 8 | 4 | 4 |
| Échecs explicites bloqués avant le commit | 4/4 | 4/4 | 4/4 |
| Changements complets livrés par Git | 6/6 | 6/6 | 6/6 |
| Rappels par exigence après un succès | 0/11 | 11/11 | 11/11 |
| Réserves sur une suite qui réussissait déjà | 0/3 | 3/3 | 3/3 |
| Tours de réponse simulés après les actions prévues | 36 | 36 | 39 |

**Aucun gain fonctionnel sur les 18 scripts fixes.** Les deux implémentations partielles restent à 4/8 cas chacune, la complète à 8/8. Les mêmes huit correctifs partiels sont enregistrés. Un message plus prudent ne corrige aucun fichier.

La 68 compare le résultat d’une même commande avant et après la modification pour pytest, unittest et les tests natifs Node. Elle attire l’attention sur le nombre de tests qui diminue ou reste identique alors que la commande réussissait déjà. Elle indique aussi l’absence de suite reconnue dans les trois cas sans test. Le nombre de tests ne permet pas de conclure que les assertions sont les mêmes. Un avertissement concerne également un changement complet.

La 69 place la réserve avant la déclaration du modèle. Lorsqu’un commit et des tests sont explicitement demandés et que l’hôte a uniquement observé des commandes Git reconnues, elle donne une occasion de vérifier. Si rien ne suit, elle confirme le commit et affiche la vérification manquante. Elle laisse ainsi trois contrôles ouverts, dont un sur un changement fonctionnellement complet. Une commande personnalisée peut échapper à cette détection. Quatre réponses incorrectes restent sans réserve. Deux contrôlent une seule exigence passée du rouge au vert et deux ne testent que le comportement usuel après modification.

### Contrôle séparé de la reprise

Dans trois autres essais par version, une réponse programmée propose la suite couvrant les deux exigences uniquement si le rappel d’absence de test apparaît. Elle utilise alors la commande normale de l’outil. En 67 et 68 elle ne la propose jamais. En 69 le rappel apparaît trois fois, après le commit. Les deux implémentations incomplètes échouent et la complète réussit. Les appels au terminal passent de 7 à 8 par scénario. Le script est expressément conçu pour écouter le rappel. Il établit que la reprise fonctionne si le modèle la suit. Il ne prédit ni la fréquence de cette réaction chez Qwen ni une réparation effective.

## Préserver le rôle de l’auteur après compactage

| Sur cinq scénarios identiques | 67 | 68 | 69 |
|---|---:|---:|---:|
| Envois contenant exactement la demande initiale | 444/444 | 444/444 | 444/444 |
| Dont envois après la centième lecture | 28/28 | 28/28 | 28/28 |
| Résumés générés | 12 | 12 | 12 |
| Réapparitions de ces résumés sous le rôle utilisateur | 221 | 221 | 0 |
| Réapparitions sous le rôle assistant | 0 | 0 | 221 |
| Réductions légères de contexte | 195 | 195 | 196 |
| Résultats d’outils sans appel correspondant | 0 | 0 | 0 |
| Commits corrects sur les cas exécutables | 4/4 | 4/4 | 4/4 |

Les quatre cas exécutables comportent chacun 100 lectures, des fenêtres de 12 288 à 65 536 jetons et des demandes de 527 à 14 943 caractères. La sonde compare les messages juste avant le transport. Les 221 occurrences comptent les réutilisations des mêmes résumés. La 69 sépare le texte du modèle de la note contenant les observations du harnais. Dans les trois versions, la demande de 24 293 caractères sous une fenêtre de 8 192 jetons s’arrête avant l’appel. Le maintien du texte dans les messages ne mesure pas la compréhension.

## Non-régression et limites

| Contrôle local | 67 | 68 | 69 |
|---|---:|---:|---:|
| Cas de branches conformes aux attentes | 32/32 | 32/32 | 32/32 |
| Deux commits successifs | 8/8 | 8/8 | 8/8 |
| Changements valides conservés dans la matrice de réparation | 8/8 | 8/8 | 8/8 |
| Tentatives incorrectes arrêtées dans cette même matrice | 4/4 | 4/4 | 4/4 |
| Tests réussis du standalone | 1 825 | 1 868 | 1 912 |
| Tests réussis sur copie AskBird | 2 470 | 2 513 | 2 557 |

Les suites s’élargissent à chaque passage. Les nombres de tests réussis ne sont pas des scores comparables. Chaque version compte trois tests ignorés du standalone et 27 sur copie AskBird, avec deux avertissements sur cette dernière. Les 34 modules partagés comparés après export sont identiques dans chaque paire. En 69 le test de passation exige que le résumé intégral soit dans un seul message assistant et absent de la note du harnais.

Depuis `bench/campaign`, exécuter `python -m unittest random20.test_evidence` pour recalculer les indicateurs de comportement et de provenance sur les tableaux publiés. Les colonnes `final_turns` comptent les demandes de réponse au-delà de la liste d’actions fixée. Les empreintes des paquets dans `behavior.csv` et `controls69.csv` utilisent les chemins relatifs à `birds/`. Dans `authorship.csv` les chemins comprennent le préfixe `birds/`. Ces tests de cohérence n’exécutent aucune tâche du classement.

## Correctif isolé sur la base publiée

Pour vérifier le transfert à AskBird et au standalone, on repart séparément des sources d’AskBird `c39d2829` et du paquet Python de Bird Harness 0.1.6. Les ajustements de Git et de validation des prototypes 67 à 69 sont absents de cette expérience. Les [cinq entrées identiques](handoff.csv) se traduisent ici par 443 envois et 11 résumés par version. Les deux campagnes ont des versions de départ différentes.

| Mesure locale sur copie | Base publiée | Rôles séparés | Rôles séparés et note courte |
|---|---:|---:|---:|
| Demandes initiales intactes | 443/443 | 443/443 | 443/443 |
| Résumé présenté en message utilisateur | 213 | 0 | 0 |
| Résumé présenté en message assistant | 0 | 213 | 213 |
| Réductions légères | 166 | 173 | 166 |
| Commits vérifiés | 4/4 | 4/4 | 4/4 |

Sur la variante courte, les réductions passent de 42 à 43 sur la demande brève et de 66 à 65 sur la fenêtre contrainte. Les 34 modules contrôlés de l’export correspondent aux sources d’AskBird après génération. Les suites ciblées passent avec 1 062 tests du standalone et 1 936 tests sur copie AskBird, respectivement 3 et 27 ignorés. Ces résultats ne qualifient ni le service déployé ni les performances réelles de Qwen.

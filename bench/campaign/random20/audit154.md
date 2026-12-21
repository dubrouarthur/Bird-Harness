# H154 · Quelles décisions absorbent les appels ?

La comparaison [H139 avec OpenHands](audit146.md) situe 1 451 des 1 733 appels de Bird entre le premier ordre d'écriture et la dernière sauvegarde. Les anciens agrégats ne permettent pas d'identifier, pour chaque appel, une commande refusée avant exécution, un nouveau résultat ou un essai de réparation. Un même ordre peut produire une nouvelle observation. Le [rapprochement de la publication du Hub et du Space](https://github.com/dubrouarthur/Bird-Harness/blob/5613876500d002bbaf301dcf38b9864b5135b9fc/bench/campaign/random20/analyser152.md) distingue aussi les essais repris des essais originaux.

H154 conserve la [correction de couverture H153](audit153.md). Sa nouveauté est un instrument de mesure facultatif, sans changement intentionnel de la politique de décision. Tout écart avec H117 porte sur l'ensemble des différences entre les deux versions.

## Utilisation dans un banc interne

Avec `birds.standalone.session(..., record_decisions=True)`, le dictionnaire de retour inclut `decision_log`. La valeur par défaut laisse ce champ absent. Seuls les codes de catégories admis et des numéros locaux sont retenus. Le journal est distinct de la trajectoire ATIF, qui peut contenir le texte des échanges, et des totaux facturés par le fournisseur.

| Événement | Ce que le journal indique |
|---|---|
| request | Numéro de demande, mode normal, lecture isolée ou correction isolée |
| rejected | Erreur de décodage du lot d'actions, avant exécution |
| refused | Motif du refus de la commande par le contrôleur |
| action | Famille d'outil, résultat observé et éventuel changement de révision |
| recovery | Reprise après édition ou après une réécriture confirmée |

Une commande terminée avec le code zéro ne donne aucun verdict fonctionnel. Le journal distingue un résultat neuf d'un ancien reçu et une couverture insuffisante d'une commande en erreur. Un événement automatique est associé au dernier numéro de demande observé, sans lui imputer un appel supplémentaire. La fin de session garde le nombre de demandes, le motif de fin et le nombre d'événements au-delà de la capacité de 4 096. Un processus tué avant le retour de la session ne livre pas ce journal.

Le [test de parité](../../../tests/test_decisions154.py) compare les requêtes, exécutions, compteurs, réponses et étapes ATIF avec et sans journal. Il simule une erreur de schéma, un appel avec code de sortie non nul, une sauvegarde et des refus. Il contrôle également la limite et l'absence de contenu des requêtes. Ces tests à réponses imposées ne mesurent pas l'efficacité d'un modèle.

[Contrôleur](../../../birds/canvas/work.py) · [Session](../../../birds/standalone.py) · [Journal](../../../birds/standalone_trace.py)

Validation du 21 décembre 2026 avec Python 3.12 et Node 24. La suite de la CLI donne 5 129 tests réussis, dont 11 nouveaux sur le journal. Quatre tests ignorés concernent les deux installations avec téléchargement et les deux intégrations facultatives Harbor. Aucun de ces résultats ne donne une note Qwen4.

# Quelles limites empêchent de comparer les agents ?

Les chiffres ci-dessous viennent des [essais publics de Harness Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard) sur Qwen4‑35B‑A3B FP8, effort élevé. Le [tableau agrégé](reference-budgets.csv) regroupe 2 340 essais notés sur les 195 tâches de quatre harnais. Les sous-ensembles se chevauchent. Les compteurs de durée indiquent le temps de l’agent. Les médianes et les dépassements sont calculés uniquement sur les solutions qui ont réussi. L’observation de nombreux appels ne prouve pas qu’accorder davantage de temps ferait réussir Bird.

| DeepSWE 1.1 | Réussites | Appels médians | Réussites au-delà de 48 appels | Au-delà de 120 000 jetons de sortie | Plus de 20 min |
|---|---:|---:|---:|---:|---:|
| DeepSeek Harness | 197/324 | 104 | 195 | 119 | 183 |
| Claude Code | 196/324 | 98 | 190 | 136 | 186 |
| OpenHands SDK | 184/324 | 105 | 175 | 56 | 132 |
| Codex | 144/324 | 96,5 | 138 | 17 | 48 |

## Pourquoi refaire les essais

Les campagnes de développement 20 et 21 accordent 48 étapes, 120 000 jetons de sortie cumulés et une durée cible de 1 200 s. Il peut y avoir une réponse finale en plus des étapes et une commande en cours peut déborder. Le nombre d’appels du proxy et le nombre d’étapes sont distincts. La [recette Harbor](../community/build_manifest.py) délègue déjà les limites au superviseur. Les essais locaux avaient des plafonds plus bas.

Sur les 18 tâches fixes, les cinq sorties vides de la série 20 suivent une réponse tronquée. Le [test sur trois cas difficiles](long20.csv) a relevé la limite par génération de 16 384 à 49 152 jetons et le délai HTTP de 180 à 550 s. Résultat, **0/3** pour 0,10374 USD. Deux cas ont atteint le plafond cumulé de 120 000 jetons. Le troisième a produit une réponse qui échoue au test. Les deux réglages ont changé ensemble.

L’[extension Oppi](https://github.com/huggingface/oppy) retourne les lignes modifiées à l’agent. Le terminal stable de Bird n’indiquait que le nom et la taille. L’essai suivant porte sur des fragments numérotés et bornés, ainsi que sur une indication des positions à relire en cas de refus. Les contrôles de contenu Git nécessitent des critères donnés par la tâche ou par l’appelant.

## Comparaisons à périmètre identique

* `all108` et `all87` désignent les deux séries complètes. Ne pas additionner leurs pourcentages sans préciser la pondération.
* `initial18` correspond aux 18 tâches fixes du graphique. `fixed27` ajoute neuf tâches. `usable20` exclut la tâche dont la collecte de tests a échoué. `empty20` est une analyse sur les cinq sorties vides sélectionnées après observation.
* Sur les 26 tâches de terminal effectivement notées localement dans la série 20, Bird réussit 12/26, Codex 60/78 et Kimi Code 57/78. Ces deux références sont issues de trois essais officiels par tâche. Les images, le matériel, le fournisseur et le nombre d’essais diffèrent. Aucune position officielle de Bird ne peut en être déduite.
* Les mesures de coûts publiées pour Bird emploient les décomptes du fournisseur et les réserves non soldées. Le classement emploie les tarifs et les compteurs d’un autre proxy.

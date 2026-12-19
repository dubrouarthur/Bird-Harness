# Quelles idées conserver après la série 35 ?

L’essai sur dépôt pose deux questions distinctes. Bird peut-il sortir d’un cycle de corrections sans progrès ? Quand les tests réussissent, a-t-il livré la révision Git demandée ? Ces expériences ne participent pas au [score sur quatre tâches](report.md).

## Tomlkit avec Qwen4‑35B‑A3B

Une tentative par version sur la même adaptation locale, avec le même fournisseur Pearl et un effort élevé. La 36 ajoute un rappel en lecture seule lorsque l’utilisateur demande un commit, que le dépôt était propre au départ et qu’une suite de tests réussit sur la révision en cours sans livraison correspondante. Le rappel ne donne aucune autorisation d’écriture.

| Version | Appels | Inférence USD | Secondes | Commits | Contrat satisfait |
|---|---:|---:|---:|---:|---:|
| 35 | 94 | 0,024016236 | 272,029 | 0 | 0/12 |
| 36 | 224 | 0,071409200 | 610,359 | 0 | 0/12 |

Deux arrêts pour absence de progrès. Chaque espace de travail contenait des changements non livrés. Les 964 tests publics réussis sur la base inchangée ne valident pas ces changements. Aucun déclenchement du rappel n’est établi. Une seule paire ne permet pas de relier le surcoût au mécanisme. Les tests de contrat sont locaux et ne donnent aucun score DeepSWE.

## Le même scénario avec quatre configurations

La 37 réutilise la détection d’une même assertion en échec sur deux révisions différentes de la série 34. Elle propose de construire un cas qui départage deux explications avant de retenter une correction. Le second mécanisme est le rappel Git de la série 36.

| Configuration | Corriger après nouvel échec | Livrer après tests réussis | Les deux de suite |
|---|---|---|---|
| 35 sans rappel | Non | Non | Non |
| Rappel Git | Non | Oui | Non |
| Rappel après échec | Oui | Non | Non |
| Les deux rappels | Oui | Oui | Oui |

[35 scénarios par configuration](followup.csv). Les trois scénarios ci-dessus réagissent explicitement au texte des rappels. Ils vérifient que les étapes s’enchaînent. Les 32 autres vérifient les garde-fous. Aucune violation du protocole simulé détectée. Le modèle n’intervient pas dans ces simulations.

**Décision** — Garder les deux mécanismes en expérimentation. Un essai avec sorties colorées a révélé une non-détection. Il faut également différencier une condition reconnue, une suggestion autorisée et une suggestion effectivement émise, puis mesurer l’effet sur de nouvelles tâches.

## Vérifier les combinaisons avant publication

La variante 38 distingue la détection du problème et l’émission effective du rappel. Si un contrôle Git est indisponible ou si un autre outil est en attente, elle exige un nouveau constat sur la bonne révision. Elle retire aussi les codes de couleur avant de lire les noms de tests en échec.

Sur neuf simulations supplémentaires, la [variante 37](guards37.csv) respecte le résultat attendu dans cinq cas et la [variante 38](guards38.csv) dans neuf. La colonne `matches` indique si le comportement observé correspond à celui attendu. Aucun de ces parcours n’autorise un commit et aucun n’en a produit. Les compteurs internes d’émission sont disponibles uniquement pour la variante 38. Sur les 35 simulations précédentes, une lecture Git de plus a été constatée lorsque Git reste indisponible. Tous ces résultats restent expérimentaux.

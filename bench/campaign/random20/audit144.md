# H144 · Retrouver le test qui a échoué

[Comparaison et graphiques](../../../docs/fr.md) · [Expérience H144](https://github.com/dubrouarthur/Bird-Harness/tree/46da126cae904d7623f1de82616d889d869b7b4b) · [Résultats H139](audit143.md) · [Reçus notés](receipts89.json)

**H117 reste stable.** H139 a résolu 6 des 19 tâches communes contre 8 pour H117. H144 corrige trois défauts de suivi reproduits localement. Son effet sur le score Qwen reste à mesurer.

## Ce qui a changé dans Bird

Après un échec sur A, un succès sur B et un contrôle Git, H143 gardait la bonne ligne dans son registre. Mais le modèle recevait seulement « pytest (échec) ». Si A repassait puis C échouait sur les mêmes fichiers, le texte restait identique. La déduplication pouvait supprimer la nouvelle alerte. Une autre séquence consommait une relance sur un ancien succès avant de traiter un échec actuel.

| Situation reproduite | Réponse de H144 |
|---|---|
| Deux échecs distincts sous le même lanceur | Un numéro local relie la sortie au rappel. Le résumé indique si un échec de test est explicite, si la cause reste à confirmer et si la sortie est partielle. |
| Compactage anticipé | Les diagnostics courts encore ouverts sur la révision courante sont prioritaires dans les deux emplacements existants. Un texte qui imite le numéro ne peut pas sélectionner une sortie. |
| Échec actuel et succès périmé | Bird demande un diagnostic avant toute relance automatique de l’ancien succès. |
| Seuls des résultats anciens subsistent | Bird demande de revérifier le comportement sur les fichiers actuels avant de décider d’une nouvelle modification. |

Les identifiants sont attribués aux échecs en contexte long. Un succès ou une tentative non concluante retire la référence active. L’historique compact peut toujours être réduit si nécessaire. Le numéro ne confère aucun droit d’exécution et le résultat d’un autre contrôle ne vaut pas validation.

## L’indice fourni par les trajectoires

[Analyse reproductible](triage144.py) · [720 trajectoires sous forme de compteurs](events121.csv) · [Marqueurs Go](go123.csv)

Sur le créneau DeepSWE 18, H139 a observé une sortie non nulle à l’appel 316, puis un test direct positif au 317. À la fin, un contrôle reste en échec sur la version courante et 17 autres portent sur des versions précédentes. Le vérificateur donne 42/47 nouveaux tests et 12/13 existants. H117 avait obtenu 47/47 et 13/13. Le créneau 12 de H139 présente aussi un succès après un échec et des contrôles anciens, tout en étant résolu. Ces signaux guident le diagnostic. Seul le vérificateur décide du score.

Sur les 59 premiers essais DeepSWE notés de H117 à H139, 53 renseignent les deux compteurs de contrôles anciens et d’échecs actuels. Sept réunissent les deux signaux, dont un succès. Les six autres observations sans télémétrie restent inconnues.

Sur le seul créneau 18, douze harnais publics ont chacun trois essais. La médiane est de 12 appels de suite de tests parmi les 30 succès et les 6 échecs. Après la dernière édition détectée, un nouveau test ou exemple apparaît dans 26/30 succès et 2/6 échecs. Ce marqueur ne garantit ni la couverture du bon cas ni une relation causale. Le créneau a été choisi après la régression.

Sur les deux tâches Go étudiées séparément, les douze trajectoires de DeepSeek Harness et OpenHands SDK incluent un contrôle après modification. Des sorties de succès et d’échec coexistent dans onze trajectoires.

| Harnais | Tâches × essais | Réussites | Appels Go | Échec détecté | Sortie « ok » | Trajectoires avec les deux |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek Harness | 2 × 3 | 6/6 | 95 | 25 | 53 | 6/6 |
| OpenHands SDK | 2 × 3 | 5/6 | 76 | 32 | 38 | 5/6 |

[OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/condenser/prompts/summarizing_system.j2#L16-L20) demande de conserver les cas défaillants et leurs messages. [DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/compaction/compaction-basic/src/summarizer.ts#L46-L66) demande de résumer les erreurs et leurs corrections, avec [des références de session pour les sorties volumineuses](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/spill/spill-policy/src/index.ts#L91-L151). Dans Bird le lien entre observation et contrôle provient du registre local. L’étude utilise les compteurs d’actions publics sans récupérer de solution.

## Clôture des trois lots H139

Le [tirage fixe](schedule.csv) couvre 20/195 tâches (10,26 %). Les 19 verdicts couvrent 9,74 %. DeepSWE 1.1 s’exécute hors Internet avec boucle locale et Terminal-Bench 2.1 en ligne. Le rang local porte sur les premiers essais communs avec 25 harnais publics. La version publique [Harness Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard) v0.1.20 porte sur trois essais par tâche. Le [contrôle des données](feedback84/check_hub.py) retrouve 14 625 verdicts Qwen4-35B-A3B-FP8 à effort élevé et 1 500 entrées témoins. La route Pearl Research de Bird n’atteste pas indépendamment l’identité des poids. Bird n’a pas de rang officiel.

| Essais H139 | H117 | H139 | Premier témoin | Rang local H139 | Appels H139 | Inférence H139 en USD |
|---|---:|---:|---|---:|---:|---:|
| DeepSWE · 10/108 | 4/10 | 3/10 | OpenHands SDK 9/10 | =23/26 | 2 517 | 1,159929128 |
| Terminal · 9/87 | 4/9 | 3/9 | Qwen Code 7/9 | =21/26 | 544 | 0,195338776 |
| Créneau 3 interrompu | — | — | — | — | 330 | 0,127303376 |

Le [lot DeepSWE B](https://huggingface.co/jobs/adubrou/6b28c7741ba84414f288500e) s’est arrêté le 21 décembre 2026 à 08 h 42 UTC sur une erreur fournisseur 401. Le nettoyage a également signalé une authentification expirée. La machine de travail s’est arrêtée à 09 h 12 UTC. Le dernier compteur d’incident remplace celui de l’appel 320. Il n’existe aucun verdict sur le créneau 3. Les cinq verdicts précédents de ce lot restent valides. L’inférence observée des trois lots atteint 1,482571280 USD, hébergement exclu. Aucune dépense supplémentaire pour cette analyse.

Le [collecteur](collect139.py) relie le [relevé d’incident](incident139.json) au lot, au créneau et à la révision. La [réconciliation](ledger144.py) refuse les doubles comptes. Le [contrôle de durée](admission144.py) est destiné aux futurs lanceurs. Il ne lance rien et exige les échéances attestées du job, du fournisseur et de la sandbox, ainsi que les durées réservées à la préparation, au modèle, à la notation et au nettoyage. Il reste à le raccorder au lanceur avant une nouvelle campagne. Les essais historiques conservent leur protocole.

## Reproduction sans inférence

Depuis la racine de main avec les dépendances de test installées, puis dans une copie distincte de la branche expérimentale pour les tests du cœur.

```sh
export PYTHONPATH=bench:bench/campaign
python -m random20.ledger144
python -m random20.triage144
python -m pytest -q bench/campaign/random20/test_{incident139,triage144}.py
python bench/campaign/release_check.py
```

```sh
# Dans la copie expérimentale H144
python -m pytest -q tests/test_{triage,session}144.py
python -m pytest -q tests
```

La suite H144 compte 4 467 tests réussis et 4 ignorés. Les 20 nouveaux tests incluent trois sessions CLI avec Git et unittest réels, transport du modèle simulé. Les trois cas ont échoué sur H143. H144 les réussit, ainsi que les six reproductions bilingues portant sur la déduplication, la transmission du contexte et la priorité des contrôles. Les outils de mesure et de publication ont passé 511 tests et 143 sous-tests.

Pour une future comparaison payante, garder le même effort, les mêmes règles réseau et les mêmes vérificateurs. Mesurer aussi les pertes par tâche, les relances inutiles et le coût d’inférence. Le panel réutilisé pour diagnostiquer ces défauts demande une confirmation indépendante avant toute promotion.

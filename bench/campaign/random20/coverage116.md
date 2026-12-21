# Bird · Vérifier les comportements et récupérer après un refus

Relevé de développement du 20 décembre 2026. **Aucun rang officiel.** Qwen4-35B-A3B sur Pearl, effort élevé. La révision exacte des poids et le serveur FP8 du Hub ne sont pas attestés identiques. Les premiers essais portent sur un tirage fixe de 11 tâches parmi 108. H115 et la reprise FastAPI de H117 exploitent des tâches déjà observées. H117 reprend les onze tâches du tirage. Les prix mentionnés concernent uniquement l’inférence.

## Ce qui a changé

- **[H114](diagnostic114.md)** a résolu eicrud lors du [premier essai](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f5) puis du [diagnostic séparé](https://huggingface.co/jobs/adubrou/6b2835edb24e6835cb5c8a2a). Les deux ont réussi 14/14 nouveaux tests et 168/168 anciens. Le premier a coûté 310 appels et 0,0934 USD. Le second ne compte pas comme un nouvel exercice.
- **[H115 sur FastAPI](https://huggingface.co/jobs/adubrou/6b283b12b24e6835cb5c8dc9)** a réussi 137/137 nouveaux tests et 3 134/3 134 anciens en 345 appels pour 0,1223 USD. H114 en avait manqué huit en 148 appels. Le marqueur du conseil de comparaison n’a pas été observé. On ne peut pas attribuer le succès à ce conseil. Les 26 entrées de contrôle restées ouvertes concernaient des états antérieurs. Cette différence entre le registre interne et le correcteur externe mérite un suivi séparé.
- **[H116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9)**, [3 673 tests](https://huggingface.co/jobs/adubrou/6b283e231ba84414f287f6a5), rend navigables les diagnostics en couleur, convertit les positions en octets vers les décalages de caractères et propose un contre-exemple après modification sans mesure initiale. Un ancien succès reste périmé. Sur [FastAPI](https://huggingface.co/jobs/adubrou/6b283f61b24e6835cb5c916b), cinq lots mixtes refusés, 14 appels, aucune écriture. Ce zéro reste enregistré.
- **[H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa)**, [3 677 tests réussis](https://huggingface.co/jobs/adubrou/6b284151b24e6835cb5c9322), expérimente une reprise limitée à la lecture quand le lot rejeté mélange lecture et commande. Le modèle reformule sa demande. Aucun préfixe du lot refusé n’est joué. Les quatre simulations échouaient sur H116. Les 74 tests ciblés passent après modification. Un test simulé n’est pas une réussite DeepSWE. Les quatre lots du tirage sont [1](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa70), [2](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa72), [3](https://huggingface.co/jobs/adubrou/6b2842881ba84414f287fa74), [4](https://huggingface.co/jobs/adubrou/6b2842891ba84414f287fa76).

## Points de comparaison

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/definition.py#L177-L199) distingue le statut de la commande de son affichage. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L113-L126) garde les extrémités d’une longue sortie. Bird ajoute un accès direct aux diagnostics masqués, sans nouvelle exécution. Le [guide de revue DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/.agents/skills/dsh-code-review/SKILL.md#L54-L66) motive une expérience avec un cas réel et un cas voisin négatif. Un mécanisme documenté ne prouve pas son activation lors du classement.

Le [premier lot Go](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad) a échoué avant l’agent sur kgateway en voulant vérifier la chaîne de compilation. Pour la [reprise](https://huggingface.co/jobs/adubrou/6b283ec4b24e6835cb5c90e3), le préparateur copie aussi le point de contrôle de la base de sommes Go. La vérification hors ligne des modules et Go 1.26.1 ont abouti. Le correctif rendu a ensuite échoué sur les deux nouveaux tests et préservé les 214 anciens. La machine agent et le correcteur restent hors Internet, avec boucle locale. Une erreur de préparation n’est jamais convertie en échec ou réussite de l’agent.

Recalculer les tableaux avec `python -B coverage116.py`. Les sources sont les [profils d’actions](action-profile.csv), les [verdicts](receipts89.json) et les témoins publics contrôlés par empreinte. Les résultats d’un unique essai sont très sensibles à la trajectoire.

## Ce qui sépare l’observation du résultat

[Évolution H107–H114 sur les mêmes exercices](matched118.svg) · [Analyse des 165 traces revérifiées](trace118.md)

[H117 sur ofetch](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa72) résout la tâche en 158 appels avec 47/47 nouveaux tests et 13/13 anciens, après un appel de reprise repéré dès le troisième tour. H116 n’avait remis aucun patch sur cet exercice. Les conditions ne permettent pas d’attribuer l’écart à cette seule intervention. Sur [Clack](https://huggingface.co/jobs/adubrou/6b283b11b24e6835cb5c8dc7), H115 réussit 78/82 nouveaux tests contre 65/82 pour H114, mais ne préserve que 617/643 tests existants. Cette régression empêche une promotion.

Le candidat H118 répare le déclenchement du conseil après des suites non autorisées à la relance automatique, distingue les assertions Go et ajoute un diagnostic au seuil d’arrêt. Il ne valide pas une commande dont la preuve est insuffisante. Le même scénario est évalué sur les mêmes tâches en conservant les échecs et les erreurs d’infrastructure séparés.

[H117 sur l’export de graphe Go](https://huggingface.co/jobs/adubrou/6b2842881ba84414f287fa74) passe 20/20 nouveaux tests et 17/17 existants en 142 appels. Un rappel de lecture a été observé au treizième appel. Les 32 commandes reconnues comme des tests Go incluent un filtre de sortie. Au terme du travail, les 24 entrées de contrôle interne concernent des états plus anciens. Le correcteur externe a réussi sur le patch livré. Le verdict externe ne doit pas servir à certifier rétroactivement les contrôles internes.

[FastAPI](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa70) réussit également avec 137/137 nouveaux tests et 3 134/3 134 existants en 231 appels. Sur ses trois premiers verdicts, H117 réussit les trois tâches en 531 appels. H116 les avait toutes manquées. Onze des vingt-cinq témoins réussissent également les trois au premier essai. Ces tâches représentent 3/108 du banc (2,8 %). Les premières à finir peuvent être plus courtes. Aucun rang officiel ni effet causal ne se déduit de ces trois observations.

### Appels sur les trois premières tâches notées de H117

| Harnais | FastAPI | ofetch | Export Go | Total | Réussites |
|---|---:|---:|---:|---:|---:|
| mini-swe-agent | 49 | 40 | 68 | 157 | 3/3 |
| Oppi | 59 | 46 | 83 | 188 | 3/3 |
| OpenHands SDK | 70 | 68 | 80 | 218 | 3/3 |
| Bird H116 | 14 | 75 | 131 | 220 | 0/3 |
| Claude Code | 94 | 68 | 66 | 228 | 3/3 |
| DeepSeek Harness | 125 | 50 | 101 | 276 | 3/3 |
| Bird H117 | 231 | 158 | 142 | 531 | 3/3 |

Premier essai, mêmes tâches. Les appels viennent des [profils publics](action-profile.csv) et des [mesures Bird](receipts89.json). Les fournisseurs et l’instrumentation diffèrent. On ne peut pas convertir ces rapports en écarts de temps ou de coût. Sur FastAPI, H117 écrit 24 fois et n’active pas le rappel de lecture observé sur les deux autres exercices. La récupération seule n’explique donc pas les trois réussites. La prochaine mesure doit séparer les appels qui apportent une information nouvelle des inspections répétées du même état.

### Campagne suivante

[H118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) passe [3 702 tests logiciels](https://huggingface.co/jobs/adubrou/6b28448ab24e6835cb5c9617). Le nouveau diagnostic de répétition conserve le compteur d’échecs, demande un changement de méthode et refuse de valider une sortie filtrée seule. Les essais indépendants sont [Go, Clack, statemachine](https://huggingface.co/jobs/adubrou/6b2845b01ba84414f287fc52), [ofetch, Koota, kgateway](https://huggingface.co/jobs/adubrou/6b2845b0b24e6835cb5c96fc), [FastAPI](https://huggingface.co/jobs/adubrou/6b2845b11ba84414f287fc54) et [eicrud, Bandit, sqlite-utils, Boa](https://huggingface.co/jobs/adubrou/6b2845b1b24e6835cb5c96ff). Aucun résultat de test logiciel n’entre dans le score du banc.

### Lecture du point de contrôle H117

Sur les six premiers verdicts DeepSWE reçus (Koota, Clack, eicrud, FastAPI, ofetch et Task), H117 résout quatre tâches. H86 en résout zéro sur les mêmes emplacements. DeepSeek Harness et OpenHands SDK en résolvent six. Les quatre succès ne suffisent donc pas pour prendre la tête. Le graphique porte sur l’intersection des trois séries H86, H117 et H118, qui évolue à chaque verdict.

- **Koota** termine sans correctif livré après 567 appels, dont 270 commandes. Les 43 contrôles encore ouverts portent sur des révisions périmées. Sur 200 commandes identifiées par une signature de test, 128 ont coïncidé avec un changement de révision. Ces signatures ne prouvent pas que 200 suites ont tourné. La trace ne distingue pas un fichier généré d’une modification intentionnelle.
- **Clack** passe 38/82 nouveaux tests et 643/643 anciens. H118 y atteint 78/82 sans résoudre la tâche. Cette progression justifie de conserver les diagnostics pour analyse.
- **Mode d’exécution**. Le banc de développement donne au contrôleur une preuve de la base Git pour les copies hors ligne. La CLI communautaire isolée ne reçoit pas systématiquement cette preuve. La version 0.1.9 adapte la reprise à une base vérifiée localement. Les scores du tableau restent ceux des commits expérimentaux. Ils ne mesurent ni la version installable ni le service web.
- **Incidents**. Pour H117, les premiers démarrages de Clack (75 appels mesurés, modèle non confirmé) et python-statemachine (25 appels, erreur 503) sont sans verdict. Pour H118, ofetch a rencontré une erreur 503 après 7 appels. Les redémarrages conservent leurs emplacements. La dépense des trois interruptions, 0,04023 USD mesuré hors hébergement, est distincte du coût des essais notés. Les échecs ayant un verdict restent des échecs.

## Poursuite de la comparaison

[H119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) signale les changements répétés de révision pendant les tests. La présence d'un rappel ne prouve aucune correction. Sur Bandit, H117 passe 66/69 nouveaux tests et 281/282 tests existants en 142 appels. H119 en passe 64/69 et 277/282 en 228 appels. Les deux verdicts sont négatifs. Les autres résultats apparaissent dans le tableau une fois disponibles.

Sur Koota, H117 ne livre aucun correctif et passe 0/38 nouveaux tests en 567 appels. H119 livre un correctif et passe 24/38 nouveaux tests en 344 appels. Toutes deux préservent les 172 tests existants. La tâche reste non résolue pour les deux versions. Cette différence ne permet pas d’isoler l’effet du rappel sur un essai unique.

[H120](https://github.com/dubrouarthur/Bird-Harness/blob/0d9c53b8ca40648e802adb2fe405e78b411ef922/docs/experiment-120.md) distingue les échecs Go par nom de test, reconnaît un succès ciblé avant masquage et conserve le statut incomplet d’un journal tronqué. Le tirage fixé comporte 11 exercices DeepSWE et 9 Terminal-Bench. Toute cellule sans verdict reste vide de score.

Les erreurs d'infrastructure sans verdict restent distinctes des échecs fonctionnels. Une nouvelle exécution de Bandit a fourni le verdict H117 après une indisponibilité. Le délai d'inactivité de certaines VM a été porté de 600 à 1 800 secondes sans modifier le délai des tâches. Le coût affiché couvre l'inférence des essais notés. Les frais de VM et les essais interrompus ne sont pas inclus. DeepSWE 1.1 est exécuté hors ligne, avec accès à la boucle locale. Terminal-Bench 2.1 conserve Internet.

## Retester le comportement pendant les modifications

Sur les 96 trajectoires publiques réussies, 49 présentent une première suite repérée après la première édition et une suite après la dernière édition. Une comparaison exigeant une mesure avant écriture ne couvre donc pas tous ces parcours.

Pour chaque couple harnais et tâche ayant à la fois des réussites et des échecs parmi ses trois essais, on soustrait la moyenne des échecs de celle des réussites. Chaque couple a le même poids.

| Mesure | Plus lors des réussites | Égalité | Moins | Écart médian | Écart moyen |
|---|---:|---:|---:|---:|---:|
| Tours avec signature de test | 25/33 | 0 | 8 | +2.5 | -1.4 |
| Appels | 17/33 | 0 | 16 | +0.5 | -8.9 |
| Tours de revue | 18/33 | 3 | 12 | +0.5 | +0.9 |
| Tours avec édition | 21/33 | 1 | 11 | +2.0 | +2.5 |

Les catégories sont des indices lexicaux. Elles ne prouvent ni l’exécution ni la couverture d’un cas distinct. Les valeurs extrêmes modifient la moyenne. Plusieurs catégories ont été examinées après observation des résultats. Aucune conclusion causale.

## Premiers essais par tâche

Chaque cellule indique les nouveaux tests réussis, les anciens tests préservés et le verdict. La note porte sur la tâche entière. Les tirets indiquent l’absence de verdict. H115 vise trois cas de développement sélectionnés sur les échecs de H114.

| Tâche | H114 | H115 | H116 | H117 | H118 | H119 | H120 | H124 | H126 | H139 | H147 | Réussites publiques au même essai |
|---|---|---|---|---|---|---|---|---|---|---|---|---:|
| boa-hierarchical-evaluation-cancellation | 0/17 · 7/7 · diff vide | — | 0/17 · 7/7 · diff vide | — | 0/17 · 7/7 · diff vide | 17/17 · 7/7 · résolu | 0/17 · 7/7 · diff vide | — | — | — | — | 16/25 |
| koota-pair-relation-tracking | 24/38 · 172/172 · nouveaux tests incomplets | — | 0/38 · 172/172 · nouveaux tests incomplets | 0/38 · 172/172 · diff vide | — | 24/38 · 172/172 · nouveaux tests incomplets | 0/38 · 172/172 · nouveaux tests incomplets | — | — | 0/38 · 172/172 · diff vide | 0/38 · 172/172 · diff vide | 12/25 |
| bandit-structured-nosec-directives | 67/69 · 282/282 · nouveaux tests incomplets | — | — | 66/69 · 281/282 · régression observée | 64/69 · 281/282 · régression observée | 64/69 · 277/282 · régression observée | 67/69 · 282/282 · nouveaux tests incomplets | 63/69 · 282/282 · nouveaux tests incomplets | — | 63/69 · 282/282 · nouveaux tests incomplets | 68/69 · 282/282 · nouveaux tests incomplets | 4/25 |
| clack-async-autocomplete-options | 65/82 · 643/643 · nouveaux tests incomplets | 78/82 · 617/643 · régression observée | 81/82 · 643/643 · nouveaux tests incomplets | 38/82 · 643/643 · nouveaux tests incomplets | 78/82 · 643/643 · nouveaux tests incomplets | 46/82 · 617/643 · régression observée | 79/82 · 643/643 · nouveaux tests incomplets | 73/82 · 643/643 · nouveaux tests incomplets | — | 80/82 · 643/643 · nouveaux tests incomplets | 63/82 · 643/643 · nouveaux tests incomplets | 5/25 |
| sqlite-utils-safe-import-checkpoints | 42/60 · 1038/1038 · nouveaux tests incomplets | — | 57/60 · 1038/1038 · nouveaux tests incomplets | 54/60 · 1038/1038 · nouveaux tests incomplets | 47/60 · 1038/1038 · nouveaux tests incomplets | 60/60 · 1038/1038 · résolu | 54/60 · 1038/1038 · nouveaux tests incomplets | — | — | 46/60 · 1038/1038 · nouveaux tests incomplets | 59/60 · 1038/1038 · nouveaux tests incomplets | 16/25 |
| eicrud-keyset-pagination-cursor | 14/14 · 168/168 · résolu | — | 14/14 · 168/168 · résolu | 14/14 · 168/168 · résolu | 14/14 · 168/168 · résolu | 10/14 · 164/168 · régression observée | 0/14 · 168/168 · diff vide | 14/14 · 168/168 · résolu | — | 14/14 · 168/168 · résolu | 14/14 · 168/168 · résolu | 13/25 |
| kgateway-consistent-hash-policy | 0/2 · 214/214 · nouveaux tests incomplets | — | 0/2 · 214/214 · nouveaux tests incomplets | 0/2 · 214/214 · nouveaux tests incomplets | 0/2 · 214/214 · nouveaux tests incomplets | 2/2 · 214/214 · résolu | 0/2 · 214/214 · nouveaux tests incomplets | 0/2 · 214/214 · nouveaux tests incomplets | — | 0/2 · 214/214 · nouveaux tests incomplets | 0/2 · 214/214 · nouveaux tests incomplets | 12/25 |
| fastapi-deprecation-response-headers | 129/137 · 3134/3134 · nouveaux tests incomplets | 137/137 · 3134/3134 · résolu | 0/137 · 3134/3134 · diff vide | 137/137 · 3134/3134 · résolu | 137/137 · 3134/3134 · résolu | 127/137 · 3134/3134 · nouveaux tests incomplets | 137/137 · 3134/3134 · résolu | 0/137 · 3134/3134 · diff vide | — | 137/137 · 3134/3134 · résolu | 126/137 · 3134/3134 · nouveaux tests incomplets | 17/25 |
| python-statemachine-state-data-scoping | 45/72 · 1286/1286 · nouveaux tests incomplets | — | 60/72 · 1286/1286 · nouveaux tests incomplets | 59/72 · 1286/1286 · nouveaux tests incomplets | 52/72 · 1286/1286 · nouveaux tests incomplets | 57/72 · 1286/1286 · nouveaux tests incomplets | 48/72 · 1286/1286 · nouveaux tests incomplets | — | — | 51/72 · 1286/1286 · nouveaux tests incomplets | 45/72 · 1286/1286 · nouveaux tests incomplets | 5/25 |
| ofetch-per-origin-circuit-breaker | 39/47 · 13/13 · nouveaux tests incomplets | — | 0/47 · 13/13 · diff vide | 47/47 · 13/13 · résolu | 47/47 · 13/13 · résolu | 42/47 · 12/13 · régression observée | 43/47 · 13/13 · nouveaux tests incomplets | 0/47 · 13/13 · diff vide | — | 42/47 · 12/13 · régression observée | 0/47 · 13/13 · diff vide | 19/25 |
| task-task-graph-export | 19/20 · 17/17 · nouveaux tests incomplets | 20/20 · 17/17 · résolu | 19/20 · 17/17 · nouveaux tests incomplets | 20/20 · 17/17 · résolu | 20/20 · 17/17 · résolu | 20/20 · 17/17 · résolu | 17/20 · 17/17 · nouveaux tests incomplets | 17/20 · 17/17 · nouveaux tests incomplets | — | 20/20 · 17/17 · résolu | 0/20 · 17/17 · diff vide | 21/25 |

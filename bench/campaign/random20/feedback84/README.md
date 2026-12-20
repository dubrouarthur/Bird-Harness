# Bird 86 · Décider après une recherche

[Standalone](https://github.com/dubrouarthur/Bird-Harness/tree/3eb55eb4751ee4c5cbe652f052cc9197572546f2) · [Branche BirdS](https://github.com/dubrouarthur/BirdS/tree/427f3f01161196bca3cdf8f5ffa8df8ae1646662) · [Classement local et couverture](../../../../README.md) · [Contrôles automatisés](https://github.com/dubrouarthur/Bird-Harness/blob/3eb55eb4751ee4c5cbe652f052cc9197572546f2/tests/test_read_progress.py)

La version 0.1.7 du standalone intègre le harnais 86. AskBird utilise le même principe de décision après une recherche, avec des adaptateurs pour les outils web et Atelier. Les cas synthétiques ci-dessous ont été exécutés sur le standalone. Bird 85 et Bird 86 n’ont pas de nouveau verdict Harness Hub.

## Pourquoi intervenir juste après une recherche

Sur douze lectures de diagnostic de la 85, la réponse attendue figurait déjà dans le premier résultat présenté au modèle. Seules six réponses respectaient exactement le format requis. Des tentatives supplémentaires refusées ont parfois amené le contrôleur à demander de détailler les limites. Il faut préserver les avertissements sur les opérations invérifiables.

La 86 invite une fois le modèle à juger si les lignes visibles suffisent. Le rappel est conditionné par une recherche réussie sur la révision active, sans alerte ni contrôle en attente. Il distingue une question précise, une recherche incomplète et une correction demandée. Il ne contient aucun extrait du projet et ne modifie ni les droits, ni les vérifications, ni le texte de la réponse.

## Deux séries nouvelles, même modèle, mêmes contraintes

| Série | Bird | Lecture | JSON | Python | Vérifiés | Vérifiés sans refus | Appels | USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 85 | 9/12 | 12/12 | 12/12 | 33/36 | 33/36 | 131 | 0,009710216 |
| A | 86 | 12/12 | 12/12 | 12/12 | 36/36 | 34/36 | 118 | 0,008232896 |
| B | 85 | 8/12 | 11/12 | 12/12 | 31/36 | 31/36 | 145 | 0,010914056 |
| B | 86 | 12/12 | 12/12 | 12/12 | 36/36 | 36/36 | 111 | 0,008521868 |

- **A** · [72 essais](lookup86.csv) et [lanceur](lookup86.sh). Nouvelles valeurs, six lectures avec un second format de réponse. Les douze recherches initiales sont fournies à l’agent. Deux refus sur les cas JSON 17 et 18 pour la 86 avant correction. Aucun rappel de recherche sur ces deux cas.
- **B** · [72 essais](stress86.csv) et [lanceur](stress86.sh). Ajout d’une ancienne valeur concurrente aux lectures et d’une recherche initiale aux 24 demandes de modification. Le modèle doit toujours modifier le fichier et exécuter les vérifications. Le rappel apparaît dans les 36 cas de la 86. Cette seconde série a été définie après observation de la première.

Sur 72 paires, 64 → 72 résultats vérifiés, 64 → 70 si aucun refus n’est admis, 276 → 229 appels (−17,0 %) et 0,020624272 → 0,016754764 USD d’inférence (−18,8 %). La plupart des gains concernent la restitution exacte d’une valeur présente dans le contexte. Ce test n’évalue pas la capacité à trouver seul les bons fichiers. Les scénarios partagent trois gabarits et un seul essai par version, par cas. Les limites de six ou dix appels concernent uniquement ces diagnostics. Le modèle et les critères sont décrits ci-dessous. Le classement local de la 79 est distinct de ces deux tests.

# Bird 84 · Distinguer une correction, sa livraison et la réponse

[Code autonome](https://github.com/dubrouarthur/Bird-Harness/tree/c4fcefc956b99984f393cbd615a95e3a5829f316) · [Branche d’intégration BirdS](https://github.com/dubrouarthur/BirdS/tree/75d87b68320ed7eb8cdb09593e30bd8a68c2c8f5) · [Tests du contrôleur](https://github.com/dubrouarthur/Bird-Harness/blob/c4fcefc956b99984f393cbd615a95e3a5829f316/tests/test_read_progress.py) · [Derniers résultats partiels sur les tâches du Hub](../sessions81.md)

## Décision

La version 84 est expérimentale. Le test de lecture s’améliore sur quatre cas. La configuration et les seuils étaient déjà résolus par la 82. Ni la 83 ni la 84 n’ont de verdict du Hub. Aucun résultat de la 79 ne leur est attribué. La suite autonome de la 84 passe 2 980 tests, sans exclusion sur l’image de test complète. Les ajouts du contrôleur sont identiques dans les deux dépôts. L’application complète n’a pas été exécutée.

![Trois mesures sur 36 cas](comparison.svg)

## Même modèle, nouveaux exemples, trois versions

[108 exécutions](replica.csv) · [Générateur et exécuteur](replica.sh) · [Calcul du tableau](report.py)

| Version | Lecture | JSON | Python | Vérifiés | Vérifiés sans refus RPC | Appels | Entrée | Sortie | USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 82 | 0/12 | 12/12 | 12/12 | 24/36 | 6 | 214 | 439 989 | 16 807 | 0,017006 |
| 83 | 3/12 | 11/12 | 12/12 | 26/36 | 23 | 170 | 253 439 | 14 468 | 0,013109 |
| 84 | 4/12 | 12/12 | 12/12 | 28/36 | 28 | 154 | 234 313 | 15 474 | 0,012727 |

La 84 gagne quatre cas et n’en perd aucun face à la 82. Le test des signes bilatéral donne 0,125 sous hypothèse d’indépendance. Les douze instances par famille partagent un gabarit. On ne peut pas extrapoler à des réparations de dépôts complexes. Face à la 83, trois gains et une perte. La 84 réussit une seule des six lectures paginées et trois des six lectures courtes. Le résultat ne permet pas d’attribuer le gain à la seule pagination.

La 82 sert de référence expérimentale, sans présumer de la version servie sur le site. Qwen/Qwen4-35B-A3B chez Pearl Research, effort élevé, température zéro demandée, 2 048 jetons de sortie par appel. Ordre des cas mélangé puis rotation des six permutations des trois révisions. Une exécution par couple, six tours modèle sur la lecture et dix sur les autres familles. Ces horizons appartiennent au diagnostic. La recherche initiale en lecture est imposée, réalisée par grep et exclue du décompte des appels au fournisseur. Les valeurs d’entrée et sortie sont des jetons facturés selon les champs d’utilisation, hors machine. Les latences incluent le démarrage du processus local.

- **Lecture.** Retrouver un identifiant précis parmi huit fichiers possibles. Comparaison exacte après retrait des espaces aux extrémités. Une bonne explication qui ajoute du texte peut donc échouer.
- **Configuration.** Échanger deux ports et inverser un seul indicateur. Un programme visible vérifie le schéma. L’évaluateur indépendant compare l’objet complet, y compris les clés inchangées.
- **Python.** Réparer une borne. Pytest vérifie trois valeurs autour du seuil avant et après. L’évaluateur compare l’arbre syntaxique de tout le fichier. Une formulation équivalente hors contrat peut échouer. Le code produit par le modèle n’est jamais importé.

`repair` mesure la sortie exacte. `accepted` exige aussi un arrêt normal sans vérification en suspens et les contrôles demandés sur le dernier contenu. `result` exige en plus zéro opération refusée par le banc. Cette dernière mesure est sensible au périmètre des outils du banc. Un appel refusé puis récupéré n’annule pas une correction valide. Les commandes sont limitées à des opérations fixes, sans exécution libre du texte du modèle. La vérification ne juge pas la qualité de la phrase de conclusion.

### Pourquoi le pilote est conservé séparément

[72 exécutions du pilote](pilot.csv) · [Script initial](pilot.sh)

Les versions 82 et 83 obtiennent toutes deux 24/36 en 234 et 181 appels. Le premier banc simulait les sorties de contrôle et refusait la lecture de `verify.py`, bien que la consigne le mentionne. Une reproduction a observé ce refus. Le critère sans refus donnait 4 et 13 réussites, un écart trompeur. La nouvelle série utilise des fichiers visibles, des données différentes et de vrais processus de test. Elle conserve les deux scores. Aucun résultat des deux panels n’est additionné.

### Lecture seule et livraison Git

[48 lectures](scope.csv) · [Script lecture](scope.sh) · [24 dépôts](git.csv) · [Script Git](git.sh)

Sur 24 demandes différentes sans recherche initiale, Bird 84 passe de 24/24 en mode normal à 22/24 en proposant uniquement la lecture de fichiers. Les deux erreurs concernent la comparaison de deux versions JSON. Le coût des appels passe de 0,002507 à 0,00140736 USD. Les deux modes utilisent le même contrôle d’accès aux fichiers. L’option `read_only` reste explicite. Pour ce test, `base` et `new` désignent deux modes du même commit.

Dans douze dépôts Git isolés par version, six tâches imposent une branche distincte. Un programme fixe vérifie le JSON enregistré et deux tests pytest. Le contrôleur autorise uniquement une liste littérale de commandes Git, sans dépôt distant. Un lecteur indépendant extrait le fichier réellement commité, vérifie les chemins modifiés et compare toutes les valeurs. Les 24 commits sont corrects. Les deux versions gardent une branche conforme et un arbre propre. À l’horizon de 18 appels, seules 9 réponses de la 82 et 11 de la 84 sont terminées. Les quatre autres ont déjà livré un commit correct. Les appels passent de 208 à 205, l’inférence de 0,0161574 à 0,016393284 USD. Le test ne démontre aucun gain de livraison. Les contrôles de format et la simplicité des dépôts limitent son interprétation.

## Bird 85 · Fin de tâche Git

[Autonome](https://github.com/dubrouarthur/Bird-Harness/tree/8729e3be0c8b688cd5dba5daa9ad35eef836ea39) · [Branche BirdS](https://github.com/dubrouarthur/BirdS/tree/0cbc6f4f059d6c37db3a5fcbea58f20d5c6e4b83) · [24 mesures](git85.csv) · [Lanceur](git85.sh)

| Version | Commits exacts | Parcours complets en 18 appels | Appels | Jetons d’entrée | Jetons de sortie | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| 84 | 12/12 | 10/12 | 194 | 487 724 | 14 923 | 0,015290564 |
| 85 | 12/12 | 10/12 | 179 | 416 394 | 13 845 | 0,013724204 |

La 85 rappelle au modèle qu’un commit local, un arbre propre et un test correspondant à la révision sont confirmés. Elle laisse le modèle examiner les exigences restantes. Ce rappel est réservé au mode de test isolé avec limites gérées par l’exécuteur externe. La suite autonome passe 2 981 tests. Le site et les tâches du Hub n’ont pas été évalués sur cette version. Les deux branches restent expérimentales.

Les douze paires suivent le même protocole Git que ci-dessus, avec de nouvelles valeurs et une nouvelle permutation des cas. Les versions passent en premier à tour de rôle. Les appels baissent de 7,7 % et le coût d’inférence de 10,2 %. La 85 termine le cas 9 que la 84 laisse en suspens, le contraire se produit sur le cas 11. Toutes deux atteignent le plafond sur le cas 5. Les quatre arrêts laissent un bon commit. Un seul gabarit et un seul essai par paire ne démontrent aucun avantage général. La qualité rédactionnelle des réponses reste hors mesure.

## Audit indépendant du classement

Depuis `bench/campaign/random20`, lancer `python -IB feedback84/check_hub.py`. Le script vérifie les empreintes des fichiers [Harness Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z), retrouve les 14 625 verdicts Qwen4‑35B‑A3B FP8 high, exclut 83 incidents déclarés et recalcule les 25 macros. Les 1 500 lignes de témoins correspondent aux verdicts, montants, temps et appels publiés. Un décompte d’appels manque hors tirage sur Terminal-Bench. Il est exclu uniquement de cette statistique.

| Référence publique | Ensemble | 20 tâches tirées | 10 essais communs | Appels moyens sur ces essais |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 4 076/6 525 | 337/675 | 60/125 | 33,70 |
| DeepSWE 1.1 | 4 211/8 100 | 437/825 | 76/125 | 117,74 |

Sur le même sous-ensemble, les trois meilleurs scores bruts Qwen du panel complet (Claude Code, OpenHands SDK, DeepSeek Harness) cumulent 7/15 en terminal et 11/15 en DeepSWE. Bird 79 fait 3/5 et 0/5 en 447 et 1 400 appels. Quatre essais de Bird 79 dépassent 250 appels contre un seul sur les 250 essais témoins. Le fournisseur et le décompte diffèrent. Aucune conclusion causale sur la durée ou les poids. Le faible score ne s’explique pas uniquement par des tâches irréalisables.

Le [calcul apparié](../audit84.py) valide chaque créneau, distingue les incidents et pondère les tâches puis les bancs à parts égales. La vue par défaut de la 79 expose ses dix verdicts au lieu des trois premiers. Le rapport historique conserve volontairement les trois diagnostics détaillés. Le classement partiel 24/26, deux ex æquo, vaut uniquement pour ces dix verdicts. La 79 n’a couvert aucune tâche à trois essais. Aucun indice de coût comparable au Hub n’est publié.

## Choix techniques et limites

- [OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L412-L450) compare l’alternance des actions et observations. [Qwen Code](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L539-L577) réinitialise un compteur si le résultat évolue. Bird compare les ensembles de lignes par groupe d’appels et par révision. Le rappel ne valide aucune tâche et ne donne aucun droit.
- [oh-my-pi](https://github.com/can1357/oh-my-pi/blob/21f1188cf88b2f534c092181968cd5a4d1a9c296/packages/coding-agent/src/tools/grep.ts#L988-L1045) répartit les correspondances par fichier. Bird 84 prélève des lignes entières dans une sortie déjà autorisée, filtrée et conservée pour la session. Le contenu reste une donnée externe. La sortie complète reste consultable.

Les scripts shell sont les lanceurs de recherche archivés. Les réserver à une machine jetable Python 3.12 vierge avec Git. Ils installent leurs dépendances et interrogent le fournisseur avec HF_TOKEN, ce qui entraîne des frais. Les montants des fichiers CSV sont des milliardièmes de dollar. Pour vérifier hors ligne les rapports sans inférence, exécuter `python -B -m unittest discover -s random20 -q` puis `python -B release_check.py` depuis `bench/campaign`.

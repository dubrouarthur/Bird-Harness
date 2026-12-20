# Où Bird perd du temps sur DeepSWE

**Sur l’export du graphe Go, Bird 100 passe 19 nouveaux tests sur 20 et les 17 tests existants. La tâche vaut zéro.** Le premier test détecté arrive à l’appel 156 sur 201. Les 25 essais réussis du groupe public Qwen ont fini en 51 à 146 appels, médiane 76. Cette comparaison porte sur les appels au modèle, pas sur la durée ni sur le débit.

![Nombre d’appels au modèle, commandes Go et verdict indépendant par harnais](go102.svg)

Pour le contexte, voir le [tirage et les 8 100 verdicts publics](deepswe99.md). Sur 11 tâches DeepSWE sur 108 (10,19 %), Bird 86 obtient 0/11 au premier essai, OpenHands SDK 10/11 et DeepSeek Harness 9/11. L’échantillon ne paraît pas exceptionnellement difficile pour les 25 contrôles. Les essais suivants servent au développement. Ils ne constituent ni un nouveau passage complet ni un classement officiel.

## Un même problème, plusieurs trajectoires

Tâche publique `task-task-graph-export`, premier essai de chaque version. Les appels et les octets proviennent des [reçus de vérification](receipts89.json).

| Bird | Appels | Première écriture demandée | Premier test détecté | Commandes avec go test | Diff collecté | Nouveaux tests | Existants | Résolue |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 99 | 214 | 39 | — | 0 | 0 | 0/20 | 17/17 | Non |
| 100 | 201 | 29 | 156 | 13 | 28015 | 19/20 | 17/17 | Non |
| 101 | 39 | 32 | — | 0 | 0 | 0/20 | 17/17 | Non |
| 102 | 108 | 29 | 45 | 28 | 26749 | 17/20 | 17/17 | Non |

* **99** effectue 17 écritures. On compte 114 commandes contenant au moins un des termes `go build`, `go run`, `go test` ou `go list`. Le détecteur de suite ne repère aucun `go test` littéral. Il y a trois lots mixtes refusés, 16 exécutions refusées et un dépassement de délai. La révision finale n’incorpore pas les deux fichiers non suivis et les trois modifications non indexées. Le vérificateur reçoit zéro octet. Ces données ne permettent pas de mesurer la qualité du travail resté sur disque.
* **100** effectue 15 commandes contenant `go build` et 13 contenant `go test`, dont huit ciblées par `-run`. Le premier test arrive après 77 % des appels. Quatre refus de `project_commit` indiquent un désaccord sur le fichier. Un commit en ligne de commande échoue faute d’identité. Un autre aboutit. Le diff fait 28 015 octets, l’arbre est propre et un nouveau test échoue. La version n’a fusionné aucune paire d’éditions sur cet essai. On ne peut pas attribuer les 19 tests réussis au regroupement.
* **101** s’arrête avec `empty_output` et un fichier non suivi. Les compteurs indiquent cinq rejets liés à la lecture et deux lots mixtes avec une commande. Aucun appel Go détecté. L’incitation à passer des compilations répétées à un test ciblé n’a jamais été déclenchée. L’essai ne dit donc rien sur son efficacité. Les agrégats ne permettent pas de reconstituer le dernier appel invalide.
* **102** produit un commit local vérifié au premier appel à l’outil dédié. Le compteur relève 28 commandes contenant `go test`, dont 24 ciblées. Le premier test arrive à l’appel 45. La 102 consomme 108 appels, 4 616 428 jetons d’entrée cumulés et 0,030258 USD d’inférence déclarée, contre 201 appels, 13 304 965 jetons et 0,067712 USD pour la 100. Soit 46,3 % d’appels et 55,3 % de coût d’inférence en moins sur cet essai. La couverture des nouveaux tests descend toutefois de 19 à 17 sur 20. Le compteur de relance restreinte ne se déclenche pas. Un seul rejet de lecture est observé, sans indice de borne initiale inférieure à 1. La première vérification précède le seuil de trois compilations. Cette comparaison ne permet donc pas d’attribuer l’économie à ces modifications.

**Décision** · Aucune promotion sur ce résultat. Les nouvelles versions ont été testées sur un cas connu. La 102 est plus rapide ici (376 s contre 789 s hors vérificateur). La 100 passe davantage de tests indépendants. Les deux obtiennent zéro tâche résolue. Les montants excluent la machine, le vérificateur et les essais interrompus.

Les classes de commandes se chevauchent. Un compteur indique la présence de texte dans une commande proposée à l’exécuteur. Il ne prouve ni l’exécution d’un test ni son succès. Le compteur de la 99 cherche un espace littéral dans `go test`. Depuis la 100, les compteurs par verbe acceptent tout espace blanc. Les étapes publiques ci-dessous sont numérotées par tour avec outil. Un tour peut contenir plusieurs actions et leur nombre est distinct du nombre d’appels au modèle.

## La boucle observée dans les traces

Sur le même problème, les neuf harnais Qwen réussissent dès leur premier essai. Le tableau montre trois des [27 trajectoires](sequence100.csv).

| Premier essai | Appels modèle | Première édition | Premier test | Dernière édition | Dernier test | Dernière commande de commit |
|---|---:|---:|---:|---:|---:|---:|
| DeepSeek Harness | 101 | 22 | 57 | 91 | 94 | 97 |
| Claude Code | 66 | 19 | 34 | 54 | 65 | 64 |
| OpenHands SDK | 80 | 36 | 61 | 71 | 74 | 78 |

Sur les trois essais, les 25 réussites et **les deux échecs** contiennent `go test`. Parmi les 25 réussites, 24 comportent un test ciblé. La médiane est de sept commandes avec `go test`, dont quatre ciblées. Les 25 comportent aussi une compilation. Compiler est utile, mais la compilation seule renseigne peu sur le comportement demandé.

Nous avons [relié 180 des 199 commandes aux observations](go102.csv) par identifiant explicite. Les 19 restantes proviennent de mini-swe-agent et restent sans attribution. Un détecteur conservateur reconnaît 54 sorties contenant un marqueur d’échec Go et 75 avec un marqueur de paquet réussi. Pour les 51 autres sorties reliées, il ne tranche pas. Un paquet réussi ne prouve pas une suite verte.

Dans les **17 trajectoires** où un marqueur d’échec est visible, on voit ensuite une édition et un test avec au moins un paquet réussi. Quinze aboutissent, deux échouent au vérificateur. Ce comptage ne garantit ni le même test ni le même paquet. Il montre pourquoi Bird doit conserver la sélection précise du test, observer son résultat sur la nouvelle révision puis vérifier ce qui reste à couvrir.

Le contrôle plus strict recherche, après une édition, une commande au texte identique avec les mêmes arguments explicites de répertoire. Il retrouve ce motif après un échec dans **6 des 17** trajectoires. Ces six ont ensuite un marqueur positif pour cette commande, et réussissent au vérificateur. Sur 199 commandes, seules sept répètent exactement une précédente de la même trajectoire. Les variations de syntaxe, les répertoires implicites et les nouveaux filtres limitent cette analyse. Un changement de commande peut être utile pour préciser une erreur. Il n’équivaut pas à une validation du test initial.

## Koota et le coût du contexte sur une trajectoire longue

Les [35 points de mesure](koota105.csv) proviennent du même essai Koota de la [100](https://github.com/dubrouarthur/Bird-Harness/tree/dc5f01d93907b690c97b99af37446b1877ea8c12). Le segment s’arrête au 680ᵉ appel pour permettre une comparaison des compteurs. Il ne représente ni un nouvel essai ni un verdict. Les jetons sont les cumuls déclarés par le fournisseur, y compris les entrées répétées. Ils ne mesurent ni la quantité d’information nouvelle, ni le volume réellement recalculé en présence d’un cache.

| Appels | Entrée moyenne par appel | Sortie moyenne par appel | Lectures de fichier | Commandes | Écritures réussies | Commandes déjà vues |
|---|---:|---:|---:|---:|---:|---:|
| 1 à 200 | 74 462 | 509 | 101 | 87 | 45 | 2 |
| 201 à 400 | 158 277 | 205 | 94 | 105 | 27 | 10 |
| 401 à 600 | 227 034 | 217 | 115 | 85 | 31 | 25 |
| 601 à 680 | 293 551 | 199 | 35 | 43 | 14 | 6 |

Les entrées moyennes par appel ont presque quadruplé. À l’appel 680, la 100 atteint 115 438 567 jetons en entrée et 202 187 en sortie, contre 40 040 668 et 196 497 pour le [premier essai réussi de DeepSeek Harness](calls99.csv) en 194 appels. Bird n’a pas encore observé de commit. Les deux rejets de lots mixtes et le rejet de lecture sont tous antérieurs au 100ᵉ appel. Ils n’expliquent pas directement les centaines de tours suivants. Les commandes déjà vues peuvent être des tests légitimement relancés après correction.

Une expérience pertinente consiste à regrouper les lectures réellement indépendantes, conserver les références des fichiers et les résultats de tests pertinents, et sortir du contexte actif les anciennes sorties qui n’ont pas changé. Pour comparer à charge identique, mesurer les appels jusqu’au premier échec reproductible, le coût d’entrée cumulé jusqu’au premier commit, les retours à un test précédemment échoué et le verdict externe.

## Contre-exemple sur Koota

Sur les 27 essais publics Qwen du problème `koota-pair-relation-tracking`, 16 réussissent. Leur médiane est de 180 appels au modèle, contre 147 pour les échecs. Sur Go, les 25 réussites ont une médiane de 76 appels. Une limite fixe à la médiane de Go écarterait les **16 réussites** de Koota, dont la plus courte demande 106 appels.

| Koota, premier essai | Appels | Nouveaux tests | Tests existants | Verdict |
|---|---:|---:|---:|---|
| DeepSeek Harness | 194 | — | — | Réussi |
| OpenHands SDK | 179 | — | — | Réussi |
| Claude Code | 141 | — | — | Échec |
| Bird 96 | 418 | 31/38 | 172/172 | Échec |
| Bird 97 | 539 | 22/38 | 172/172 | Échec |

Les nombres de tests par catégorie ne sont pas extraits pour les harnais publics. Les 27 trajectoires publiques contiennent une commande de commit détectable, y compris les onze échecs.  La priorité est de repérer une boucle qui ne produit plus de nouvelle observation, en distinguant les véritables changements de code, les tests dont le périmètre change et les répétitions à résultat identique.

## Comparer à tâche et harnais constants

Le [panel Qwen](sequence100.csv) couvre onze tâches, trois essais et neuf harnais, soit 297 traces. On retient les sept premiers sur DeepSWE avec ce modèle, Hermes et mini-swe-agent. Dans 53 des 99 groupes (tâche, harnais), il existe au moins un succès et un échec. Pour chaque groupe on soustrait la moyenne des échecs de celle des réussites.

| Mesure | Différence positive | Nulle | Négative | Médiane des différences |
|---|---:|---:|---:|---:|
| Appels au modèle | 23 | 0 | 30 | −6 |
| Tour du premier test | 21 | 1 | 31 | −2 |
| Tours comportant un test | 33 | 3 | 17 | +2 |
| Retours du test à une édition | 27 | 8 | 18 | +0,5 |
| Paires visant le même fichier | 18 | 21 | 14 | 0 |

Il s’agit d’associations descriptives. Des tours manquants sont codés zéro. Les 297 traces contiennent toutes un signal de test. La priorité expérimentale est d’obtenir **plus tôt une observation qui distingue deux comportements possibles**, de la rattacher à la version des fichiers et de vérifier à nouveau après la correction. Augmenter indistinctement le nombre d’appels n’est pas étayé par ces résultats.

## Les autres modèles

Le [second panel](models100.csv) prend, pour chaque couple modèle et effort, le harnais ayant réussi le plus d’essais sur les 108 tâches (324 tentatives). La sélection est donc favorable aux harnais retenus et ne sert pas à estimer une performance future. Elle couvre six modèles et huit configurations de la [publication du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json). Le modèle Ripple compte 21 harnais dans cette publication, les autres en comptent 25.

| Modèle | Effort | Harnais | Réussites sur 324 | Sur les 33 essais du tirage | Appels médians sur le tirage |
|---|---|---|---:|---:|---:|
| Qwen4-35B-A3B-FP8 | high | DeepSeek Harness | 197 | 24 | 125 |
| Flint | default | Crush | 39 | 6 | 171 |
| DeepSeek-V4.1-Flash | high | DeepSeek Harness | 224 | 22 | 144 |
| DeepSeek-V4.1-Flash | low | OpenCode | 216 | 22 | 112 |
| Ripple-65B-Preview | default | Kimi Code | 157 | 14 | 218 |
| Inkling-2-Mini | max | DeepSeek Harness | 144 | 14 | 176 |
| GLM-5.3-Flash | high | Oppi | 207 | 19 | 95 |
| GLM-5.3-Flash | low | mini-swe-agent | 180 | 22 | 96 |

Sur Go, 22 des 24 essais de ce panel réussissent. Les 22 comportent un `go test`, tout comme un des deux échecs. Les deux panels se recoupent sur les 33 traces DeepSeek Harness avec Qwen. L’union contient **528 empreintes distinctes** (297 + 264 − 33). Bird a été évalué ici uniquement sur Qwen4-35B-A3B à effort élevé via `pearl-research`. Le Hub utilise la variante FP8 sur son propre serveur. Il n’y a pas d’équivalence établie des poids, du serveur, de la mesure de coût ou de la vitesse.

## Pourquoi les paires d’éditions sont refusées

Nous avons [rejoué](replay100.py) 818 lots composés de deux appels explicites d’édition, issus du premier panel. La comparaison emploie les décodeurs réels [99](rpv99.csv) et [100](rpv100.csv). Les arguments sont convertis en remplacements exacts quand le protocole le permet. Aucune commande des traces n’est exécutée.

| Mesure | Nombre de paires |
|---|---:|
| Même fichier | 595 |
| Fichiers différents, aucune admission | 223 |
| Même fichier, conversion fidèle possible | 542 |
| Acceptées par Bird 99 après conversion | 0 |
| Acceptées par Bird 100 en conservant le chemin reçu | 17 |
| Acceptées par Bird 100 après passage de `/app/` à la racine relative du projet | 541 |

La dernière ligne est une simulation de conversion des chemins, limitée au rejeu hors ligne. Elle ne modifie pas les droits du harnais. Les 541 paires se répartissent sur 123 trajectoires. Une paire convertible reste refusée. Rien ici ne mesure combien de paires le modèle proposerait à Bird ni combien de tâches supplémentaires il résoudrait.

Le [second rejeu](matches100.csv) essaie les 541 paires en mémoire sur la révision Git de départ. Le regroupement produit le même texte que deux remplacements successifs dans 328 cas. Pour 137 paires, il manque une source exploitable à cette révision. Pour 75, aucune méthode ne s’applique. Une paire ne marche qu’en séquence. Sur les **208 premières éditions apparentes** d’un fichier, 197 donnent le même texte, neuf échouent des deux façons, une n’a pas de source exploitable et une exige deux étapes. La méthode ne reconstruit pas l’état exact au tour concerné. Une commande shell peut avoir modifié un fichier sans appel d’édition structuré.

## Pourquoi une lecture valide ailleurs peut échouer ici

[Qwen Code 0.25.2](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/read-file.ts#L650-L666) commence ses lignes à zéro. [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/fs/tool-fs/src/read.ts#L48-L85) commence à un. Tous deux appellent ce paramètre `offset` et utilisent `limit` comme longueur. Bird utilise `start` et `to_line` comme première et dernière lignes incluses à partir de un.

Le [comptage des lectures](offsets104.csv) porte sur 99 traces déjà incluses dans les 297, avec quatre noms d’outils explicites et seulement des valeurs entières pour les paramètres. Sur 1 133 lectures détectées chez Qwen Code, 550 précisent un décalage entier. **35 utilisent zéro dans 15 essais sur neuf tâches**. DeepSeek Harness n’en utilise aucun sur 171 décalages entiers (441 lectures). Claude Code n’en utilise aucun sur 271 (684 lectures). Aucun des trois essais Go de Qwen Code ne contient de décalage nul. Ces mesures ne permettent pas d’attribuer l’arrêt de Bird 101 à une erreur de ligne zéro. Il faut connaître le protocole de départ pour convertir les plages. Bird ne devine pas une origine de ligne à partir d’un champ ambigu.

## Ce que les autres font dans leur code

| Source examinée | Comportement vérifié | Conséquence pour Bird |
|---|---|---|
| DeepSeek Harness, [ordonnancement](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/tools/src/batch.ts#L109-L221) | Réévalue les actions avant le départ et sérialise les écritures exclusives. | [Bird 100](https://github.com/dubrouarthur/Bird-Harness/blob/dc5f01d93907b690c97b99af37446b1877ea8c12/birds/standalone.py#L1089-L1118) peut regrouper deux ou trois remplacements explicites sur le même fichier. Il vérifie l’unicité, le chevauchement et l’empreinte avant l’écriture unique. Il ne lance pas un lot mixte de commandes. |
| DeepSeek Harness, [lecture](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/fs/tool-fs/src/read.ts#L48-L85) | Définit l’origine des lignes et les valeurs par défaut de `offset` et `limit`, puis contrôle les bornes. | Bird utilise deux bornes inclusives. Son ancien schéma acceptait zéro pour `start`, alors que son décodeur le refusait. La [102](https://github.com/dubrouarthur/Bird-Harness/commit/bfc9a958e6172aeb90321c9d9ff4611dc4b8992f) explicite le minimum et le chemin non vide. En reprise Git restreinte, une lecture avec plage reste rejetée, avec une seule nouvelle demande limitée au chemin. |
| Qwen Code, [lectures initiales](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L1559-L1588) et [inspections shell](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L931-L967) | Distingue la découverte initiale d’une concentration de lectures plus tard. Il compte aussi les inspections successives de même nature. | Mesurer le progrès après une écriture et la nouveauté des observations, sans pénaliser une exploration initiale utile. Les seuils de cette implémentation ne sont pas un résultat de benchmark. |
| OpenHands SDK, [erreurs répétées](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L305) et [boucle](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L808-L831) | Regroupe les erreurs par type et chemin de validation, puis avertit avant d’arrêter une répétition. | La 102 différencie les refus de format, de lecture et de reprise restreinte dans les compteurs d’arrêt. Il reste à comparer des signatures d’erreur sur une même révision. |
| OpenHands SDK, [adaptateur du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/openhands_run.py#L64-L94) | Le contrôle des répétitions est actif, le critique et ses raffinements sont désactivés. | On ne peut pas attribuer le score public à une deuxième passe de critique. |
| DeepSeek Harness, [durée des commandes](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/index.ts#L296-L366) | Une commande enregistrée peut rester en cours avec une récupération ultérieure du résultat. | Un seul dépassement de délai observé sur le Go de la 99. Conserver un résultat en cours mérite une expérience séparée avec identifiant, annulation et révision de départ. |

La [101](https://github.com/dubrouarthur/Bird-Harness/commit/67c2b5a625f0d6a1d841a01b0ee56ecfd9eb9d9f) ajoute un conseil de test ciblé après trois compilations ou inspections reconnues et réussies dans le même contexte de travail. Elle n’exécute pas de commande à la place du modèle. La [103](https://github.com/dubrouarthur/Bird-Harness/commit/216892b0af252f1e63fa82babd8a585deca9628a) distingue un écart de contenu d’un refus portant sur la nature du fichier, les liens, la taille ou le mode. La relecture seule ne renouvelle pas l’empreinte. Les quatre refus de la 100 partageaient l’ancien message, leur cause individuelle reste inconnue.

### Un seuil interne qui faussait le diagnostic

La 100 termine avec 12 contrôles ouverts dont 10 attachés à des révisions anciennes. La 102 en a 12 sur d’anciennes révisions. Aucun compteur de dépassement n’est actif. Une expérience indépendante sur la [103](https://github.com/dubrouarthur/Bird-Harness/blob/216892b0af252f1e63fa82babd8a585deca9628a/birds/canvas/work_evidence.py#L655-L722) montre un problème pour **le treizième contrôle distinct** et les suivants. La trace d’exécution d’une suite Go complète et vérifiable était ignorée pour le résumé positif parce que le harnais ne conservait plus sa commande pour une éventuelle relance. La douzième position n’avait pas ce défaut.

Le [test de régression](https://github.com/dubrouarthur/Bird-Harness/blob/641c512cd4d0575dadcb27838c19af9e5dfe1a03/tests/test_late_evidence104.py) injecte des reçus synthétiques structurés, change de révision, enregistre une suite complète, puis revalide chaque contrôle sur la nouvelle révision. La 103 échoue avec 12, 13, 35 et 127 contrôles préalables, alors que le cas à 11 passe. La [104](https://github.com/dubrouarthur/Bird-Harness/commit/641c512cd4d0575dadcb27838c19af9e5dfe1a03) reconnaît le résumé positif après les revalidations. Le stockage de commandes au-delà des douze premières reste interdit, ainsi que leur relance automatique. Une erreur, un changement de fichiers pendant le test, une sortie ambiguë ou une ancienne révision ne peut pas valider le scénario. Les 237 tests ciblés et les 3 373 tests de la suite complète passent. Ce défaut de suivi est reproductible. Les compteurs de la 100 et de la 102 s’arrêtent à douze contrôles distincts et ne démontrent pas qu’elles l’ont rencontré.

### Quand l’agent suit le conseil de Bird et reste bloqué

Les [199 commandes Go publiques](go102.csv) contiennent 186 fois le caractère `|`. Dans 184 cas, le motif correspond à un filtre de sortie tel que `head`, `tail`, `grep`, `sed` ou `awk`. On détecte `cd` dans 169 commandes. Ces motifs peuvent se chevaucher et ne constituent pas une analyse syntaxique du shell.

Chez Bird 102, sur 58 requêtes de commande, 57 contiennent un terme d’inspection et 28 contiennent `go test`. Par inclusion-exclusion, 27 au minimum contiennent les deux. Ce compteur ne permet pas de savoir lesquelles emploient un filtre. Les journaux ne conservent pas les chaînes de commande. Les douze contrôles périmés de la 102 ne peuvent donc pas être imputés à ce mécanisme.

Le [conseil de Bird](https://github.com/dubrouarthur/Bird-Harness/blob/641c512cd4d0575dadcb27838c19af9e5dfe1a03/birds/canvas/work_evidence.py#L1280-L1296) invite à retirer le filtre de sortie pour obtenir le vrai code de retour du test. Nous avons reproduit un cas avec `go test -v ./... 2>&1 | tail -20`, puis `go test -v ./...` dans le même dossier. Le premier contrôle restait en attente après le succès vérifié du second, car les deux commandes avaient des empreintes distinctes.

La [105](https://github.com/dubrouarthur/Bird-Harness/commit/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) rattache l’incertitude créée par le filtre à l’empreinte de la commande directe attendue. Elle attend une nouvelle exécution explicite, sur les fichiers actuels et dans le même dossier. La sortie doit contenir un résumé Go complet et cohérent. Un test ciblé n’atteste pas le succès de toute la suite. Les contrôles sans rapport restent ouverts. Le code n’exécute pas la commande pour l’agent. [Treize scénarios échouaient auparavant](https://github.com/dubrouarthur/Bird-Harness/blob/2d0e917bb76413b5af4e3148a81ab7d17cc9e917/tests/test_go_recheck105.py). Les 330 tests ciblés et les 3 421 tests de la suite complète passent.

La grammaire expérimentale est volontairement étroite. Elle reconnaît le filtre final simple sur seulement deux des 199 commandes publiques, avant même d’exiger la preuve de relance. La mesure de 184 filtres ne représente donc pas 184 réparations. Une expérience plus générale devrait séparer l’exécution du test et la lecture paginée de la sortie pour conserver un statut fiable sans réinterpréter un programme shell.

Le code des autres harnais établit ce qu’ils savent faire. Il ne prouve pas qu’un mécanisme particulier a causé une réussite. Les changements Bird sont expérimentaux. La prochaine comparaison doit conserver les mêmes tâches, les mêmes essais et le même fournisseur, avec des rejouages sur des tâches de contrôle distinctes. Les nouveaux tests réussis, les régressions et les refus expliquent le résultat. Seul le verdict indépendant compte pour le classement.

## Périmètre et reproduction

Les versions 103 à 105 ont été vérifiées par les tests du logiciel uniquement. Aucune d’elles ne reçoit de rang ni de score DeepSWE à ce stade.

Cinq interruptions d’authentification sans verdict ont touché les essais 87 sur Go et Boa, 98 et 99 sur Koota, et un contrôle mini-swe-agent sur Koota. Elles sont exclues des taux. Les appels avant incident ne sont pas inclus dans les coûts des essais notés. Les reçus ne constituent donc pas une facture. Le dernier rang comparable est celui des versions avec un panel commun dans le [tableau des résultats](paired88.md).

Depuis la racine, avec un environnement Python de test de Bird et Git, les analyses suivantes ne lancent ni modèle ni commande provenant des traces.

```sh
d=bench/campaign/random20
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -B "$d/phases100.py"
python -B "$d/graph102.py"
python -B -m unittest discover -s "$d" -q
```

Pour reconstruire les agrégats, prévoir le téléchargement des traces publiques et des objets Git des projets. Les dépôts sont lus sans exécuter leur code. Les fichiers publiés ne contiennent ni prompts, ni texte de réflexion, ni réponses, ni chemins ou remplacements extraits des appels.

```sh
set -eu
d=bench/campaign/random20
out=$(mktemp -d)
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -B "$d/audit99.py" --refresh
for name in sequence100 models100 go102 offsets104
do
  python -B "$d/$name.py" > "$out/$name.csv"
  cmp "$out/$name.csv" "$d/$name.csv"
done
for item in 99-f4bca7d539e5dad64399cdb52cad5e0309eeab67 100-dc5f01d93907b690c97b99af37446b1877ea8c12
do
  version=${item%%-*}
  commit=${item#*-}
  git init -q "$out/$version"
  git -C "$out/$version" fetch -q --depth=1 https://github.com/dubrouarthur/Bird-Harness.git "$commit"
  git -C "$out/$version" checkout -q --detach FETCH_HEAD
  PYTHONPATH="$out/$version:$PYTHONPATH" python -B "$d/replay100.py" > "$out/rpv$version.csv"
  cmp "$out/rpv$version.csv" "$d/rpv$version.csv"
done
python -B "$d/bases100.py" "$out/base"
PYTHONPATH="$out/100:$PYTHONPATH" python -B "$d/snapshot100.py" "$out/base" > "$out/matches100.csv"
cmp "$out/matches100.csv" "$d/matches100.csv"
```

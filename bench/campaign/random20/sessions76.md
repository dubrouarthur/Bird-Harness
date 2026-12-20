# Qwen4‑35B‑A3B · Que font les harnais qui livrent le correctif ?

[Classement de Bird](scores.md) · [Difficulté des 108 tâches](../rotation/difficulty.md) · [Calendrier tournant](../rotation/) · [Expériences 72 et 73](sessions73.md)

**Le dernier score comparable de Bird reste 19,05 % sur les 16 tâches communes, 26e sur 26 localement.** Sur DeepSWE, les 11 tâches de référence sont de difficulté moyenne. Les 25 harnais obtiennent **437 réussites sur 825**. Bird 52 obtient **0/31 et deux incidents**. Les prototypes 74 à 77 ont des tests locaux, sans score DeepSWE attribuable à ces versions.

## Mesurer le retard

Le [Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z) donne 61,86 % à Claude Code sur Qwen, 61,54 % à OpenHands SDK et 60,09 % à DeepSeek Harness, en moyenne sur les deux bancs. **Bird n’a pas de résultat complet sur les 195 tâches.** Le maximum brut de DeepSWE seul est de 197/324 pour DeepSeek Harness. Les incertitudes et ex æquo du Hub s’appliquent.

Le tableau ci-dessous porte uniquement sur les 11 tâches DeepSWE du tirage initial, avec trois tentatives par tâche. Les huit références servent à examiner des stratégies différentes. Elles ne représentent ni un classement mondial ni un tirage aléatoire de harnais.

| Harnais | Réussites | Appels médians | Maximum par essai |
|---|---:|---:|---:|
| DeepSeek Harness | 24/33 | 125 | 216 |
| OpenHands SDK | 23/33 | 132 | 364 |
| Grok Build | 20/33 | 146 | 287 |
| ZCode | 19/33 | 128 | 230 |
| Claude Code | 18/33 | 104 | 192 |
| Qwen Code | 18/33 | 82 | 188 |
| mini-swe-agent | 16/33 | 78 | 188 |
| Oppi | 15/33 | 90 | 282 |
| **Bird 52** | **0/31 + 2 incidents** | **109** | **374** |
| **Bird 57** | **0/3 sur les trois premières tentatives disponibles** | **693** | **717** |
| **Bird 74 à 77** | Non évalués sur ce banc | — | — |

[264 essais du Hub](turns77.csv) · [Série 52](trials52.csv) · [Pilotes](deep-pilots.csv) · [Comparaison sur les trois mêmes tâches](sessions73.md)

Les références utilisent Qwen4‑35B‑A3B FP8 avec effort élevé sur le serveur du Hub. Bird passe par Pearl Research. La précision des poids servis, la révision du moteur et le traitement des outils sur cette route restent à vérifier. Les appels du tableau viennent des relevés des fournisseurs et du compteur externe du Hub. La durée et le prix ne sont pas directement comparables.

### Pourquoi les seuls doublons exacts ne suffisent pas

Sur les 264 journaux publics, quatre contiennent un groupe d’outils et d’arguments identique trois fois de suite. Un seul répète six fois un groupe identique au cours de l’essai. Aucun ne présente six groupes consécutifs de la forme ABABAB avec A différent de B. Ce comptage conserve l’ordre dans un groupe et ignore les identifiants de requête. Deux commandes différentes peuvent afficher exactement les mêmes lignes. La mesure ne détecte pas ce cas. Une répétition peut aussi être utile, par exemple pour revérifier un correctif.

Pour cinq références, nous avons aussi classé les [types d’outils](action-profile.csv) et les [groupes](groups77.csv). Un groupe désigne plusieurs appels dans une étape du journal. Cette observation ne permet pas de déduire une exécution simultanée.

| Harnais | Essais avec un groupe | Groupe de lectures détecté | Plan détecté | Plan dans les dix premières étapes avec outils |
|---|---:|---:|---:|---:|
| DeepSeek Harness | 33/33 | 32/33 | 32/33 | 3/33 |
| OpenHands SDK | 29/33 | 23/33 | 32/33 | 11/33 |
| Claude Code | 33/33 | 32/33 | 0/33 | 0/33 |
| mini-swe-agent | 31/33 | 31/33 | 0/33 | 0/33 |
| Oppi | 31/33 | 31/33 | 0/33 | 0/33 |
| **Bird 52 à 76** | Mesure incompatible | — | — | — |
| **Bird 77** | Instrumentation vérifiée hors ligne | — | — | — |

Sur 165 trajectoires, 157 ont un groupe et 149 ont un groupe classé en lecture. Dans 92 essais, un groupe contient une consultation Git et chaque outil du groupe porte au moins une étiquette de lecture ou de consultation. Seuls trois essais ont une étape à plusieurs appels avec une proposition de mise en index ou de commit détectée. Un appel shell peut contenir plusieurs actions. Ces étiquettes sont des approximations descriptives. Elles ne déterminent jamais les permissions et ne prouvent aucun lien causal entre plan, regroupement et réussite. Un plan écrit en prose peut être absent du décompte.

## Du code concurrent aux décisions de Bird

Nous avons vérifié les [versions lancées par le Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/2058142a15d32288d112851f443a672ad5816bd3/hlb/data/harnesses.json) avant de lire les sources. [Harness Lens](https://huggingface.co/spaces/harness-hub/harness-lens) décrit parfois une autre version, notamment Qwen Code 0.25.3 et ZCode 3.14.3. Les références ci-dessous pointent vers les versions étudiées. Pour Claude Code et Grok Build, la comparaison repose ici sur les résultats publics et les journaux d’actions.

| Source et mécanisme vérifié | Décision expérimentale |
|---|---|
| DeepSeek Harness [classe chaque action](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/tools/src/pipeline.ts#L101-L114) puis [réévalue le groupe suivant](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/tools/src/batch.ts#L74-L92). Son [test lecture, écriture, lecture](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/agent-loop/tests/tool-calls.spec.ts#L139-L163) impose l’ordre. | Bird vérifie le lot complet avant le premier effet. Le CLI sur dépôt propre avec demande de commit admet jusqu’à trois lectures. Une seule consultation Git littérale peut remplacer l’une d’elles. Les actions sont traitées dans l’ordre et repassent par les contrôles habituels. Les lots ambigus ne lancent rien. |
| OpenHands SDK [conserve l’ordre](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/parallel_executor.py#L95-L126) et [verrouille les ressources](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/parallel_executor.py#L337-L357). Sa [concurrence par défaut vaut un](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/base.py#L304-L312). Le [suivi des tâches](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/task_tracker/definition.py#L29-L69) remplace la liste entière. | On économise les allers-retours avec le modèle en conservant une exécution séquentielle. Le suivi du plan reste facultatif. Une ligne blanche ne peut plus effacer le plan existant. Les étapes cochées ne prouvent jamais que les tests passent. |
| Qwen Code 0.25.2 [sépare innocuité du regroupement et permission](https://github.com/QwenLM/qwen-code/blob/v0.25.2/packages/core/src/core/coreToolScheduler.ts#L1550-L1598). Son [détecteur](https://github.com/QwenLM/qwen-code/blob/v0.25.2/packages/core/src/services/loopDetectionService.ts#L145-L172) distingue exploration initiale, répétitions globales et alternance. ZCode 3.17.2 [ordonne les dépendances](https://github.com/zai-org/ZCode/blob/v3.17.2/apps/zcode-cli/packages/core/src/tool/scheduler.ts#L95-L121). | Dans Bird, un échec de lot mixte impose un tour de réparation sans regroupement. Deux commandes shell ne deviennent jamais un lot valide dans ce mode. Aucune exécution automatique de la partie valide. Les boucles de lecture demandent aussi de comparer les résultats. |
| mini-swe-agent [reproduit, modifie et rejoue](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L9-L20). Il [traite séquentiellement les actions d’une réponse](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L154-L160). | Après une assertion en échec avant modification, Bird rappelle une fois de vérifier le même comportement. L’agent choisit la suite. Un autre test vert ne retire pas l’obligation initiale. |

## Expériences locales

Les réponses du modèle sont **scriptées**. Les changements de politique entraînent parfois un résultat négatif. Un arrêt pour absence de progrès ne constitue jamais une réussite. Les volumes ci-dessous mesurent la taille locale du JSON en octets. Ils ne permettent pas de déduire le coût facturé ou le temps de calcul.

| Scénario | 73 | 74 | 75 |
|---|---:|---:|---:|
| Lectures de démonstration exécutées par erreur, XML, JSON et Python | 3 | 0 | 0 |
| Lecture native structurée demandée | 1 | 1 | 1 |
| Appels par boucle de relecture imbriquée | 98 | 10 | 10 |
| Lectures utiles sur 96, fenêtres glissantes numériques | 9 | 96 | 96 |
| Octets pour les deux parcours glissants ordinaires | 6 380 241 | 6 521 943 | 5 957 193 |

[Série de relectures](sessions75.csv) · [Script](replay74.py). La 74 sépare démonstrations et appels sur le transport natif, avec une réparation bornée. La 75 évite de répéter dans le contexte les extraits identiques dont le fichier et la révision sont connus. Elle conserve les reçus. Sur les fenêtres glissantes ordinaires, le volume baisse de 8,66 % par rapport à la 74.

| Dépôt réel, douze fichiers lus | Requêtes simulées | Actions | Octets JSON | Commit |
|---|---:|---:|---:|---:|
| 75, lecture unitaire | 21 | 19 | 168 049 | 1 |
| 76, lecture unitaire | 21 | 19 | 189 308 | 1 |
| 76, lectures par trois | 13 | 19 | 125 832 | 1 |
| 76, lectures par trois avec plan | 15 | 21 | 156 385 | 1 |

[Mesures](git76.csv) · [Script Git et pytest](repo_e2e.py). Chaque exécution échoue sur le test initial, corrige un seul fichier, rejoue le même test et termine avec un arbre propre. **Sans regroupement, la 76 transmet 12,65 % d’octets supplémentaires.** Le regroupement est imposé par le script. Son adoption par le modèle reste à mesurer.

### Livraison et instrumentation en 77

[Quatre paires et un contrôle supplémentaire](git77.csv) · [Reproduction](repo77.py) · [Tests de trace](https://github.com/dubrouarthur/Bird-Harness/blob/758bc6b58fc8fdcd1e571652a17531dc5435505e/tests/test_trace_groups.py)

Après huit inspections, le filtre d’inactivité de la 76 refusait un message de commit local contenant une référence de ticket telle que `fix #123`. Avec la 77, ce cas passe de zéro à un commit. Les trois autres paires livrent un commit dans les deux versions. Le statut final demandé par le modèle reste refusé au seuil dans les deux scénarios longs de la 77. La vérification indépendante du dépôt confirme le commit et l’arbre propre. Le regroupement d’inspections Git et de lectures économise une requête sur quinze dans le contrôle supplémentaire.

Le journal ATIF indiquait une ancienne version en dur et séparait les outils d’une même réponse. La 77 enregistre la version du client, distingue tentatives de transport et actions observées, et conserve les groupes. Les quatre groupes attendus réapparaissent dans les quatre cas appariés. Le compteur de transport n’est pas une preuve de facturation. La télémétrie historique ne permet pas de reconstruire les groupes de Bird.

### Publications d’essai

| Version | Standalone | BirdS |
|---|---|---|
| 74 | [d0c7d8f](https://github.com/dubrouarthur/Bird-Harness/tree/d0c7d8f7bf949f5bee2b1467146d0403ed3a3861) | [170c589](https://github.com/dubrouarthur/BirdS/tree/170c5890dce2a36726b4c95d027bd64097b79ff2) |
| 75 | [0767209](https://github.com/dubrouarthur/Bird-Harness/tree/076720907d4b16f0d6945f65177128c5c8efc566) | [d145174](https://github.com/dubrouarthur/BirdS/tree/d145174b672a042d066f9048f87b8141aeac1411) |
| 76 | [da32423](https://github.com/dubrouarthur/Bird-Harness/tree/da32423046255246f97e87493d0d163469af36a4) | [2eedd2e](https://github.com/dubrouarthur/BirdS/tree/2eedd2e49a8804b626636f97f175df66349dcbd7) |
| 77 | [758bc6b](https://github.com/dubrouarthur/Bird-Harness/tree/758bc6b58fc8fdcd1e571652a17531dc5435505e) | [3d5fbf2](https://github.com/dubrouarthur/BirdS/tree/3d5fbf27dc43d52916c63722fec73f3d786a79f0) |

Sur la 77, 2 479 tests CLI réussissent et 4 sont omis. Dans l’intégration locale BirdS, 3 289 réussissent et 28 sont omis. Les quatre contrôles des traces passent séparément en présence de Harbor. La génération compare 34 modules communs. Les deux produits ont des adaptateurs distincts. Aucune de ces branches d’essai ne modifie la production.

### Reproduire et décider

Depuis la racine du standalone, avec un accès aux seules métadonnées et trajectoires publiques, les scripts suivants régénèrent les agrégats. Les commandes et sorties des agents ne sont pas publiées dans ces tableaux. Pour les contrôles du CLI, lancer chaque script dans un dossier temporaire vide, avec le code de la version indiquée dans PYTHONPATH, Git, Python et pytest. Ne pas utiliser un dépôt de travail pour le test.

```sh
export PYTHONPATH=bench:bench/campaign
python -B bench/campaign/random20/action_profile.py > profile-check.csv
python -B bench/campaign/random20/verify_grouping.py > groups-check.csv
python -B bench/campaign/random20/turns77.py > turns-check.csv
```

[Le script](turns77.py) vérifie que les 50 cellules Qwen et les empreintes des 50 tableaux de verdicts restent identiques entre v0.1.19 et v0.1.20. Les 165 empreintes des trajectoires communes concordent. Les vérifications de cohérence sont dans [test_sessions76.py](test_sessions76.py).

Pour chaque modification, identifier le code exact et le réglage réellement activé, vérifier le comportement sur les actions publiques, reproduire l’échec sur Bird et conserver des contre-exemples. Sur les vrais essais, garder la version, les tâches, les conditions, l’effort, les tentatives et les incidents. Les [moyennes du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/2058142a15d32288d112851f443a672ad5816bd3/hlb/scoring.py#L767-L799) donnent le même poids aux tâches puis aux deux bancs. Il faut publier séparément réussite, coût, durée, stabilité, taux de livraison et échecs techniques. La promotion d’un candidat exige un gain réel apparié, des vérifications sur les autres parcours et une mesure distincte sur des tâches renouvelées.

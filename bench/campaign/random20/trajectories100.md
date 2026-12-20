# Où Bird perd du temps sur DeepSWE

**Bird 107 réussit [l’export de graphe Go](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dff9) au premier essai.** Le vérificateur indépendant accepte le correctif commité de 32 788 octets. Les 20 nouveaux tests et les 17 tests existants passent. Les versions 100, 105 et 106 restaient à 19/20. Cette tâche de développement a déjà servi à plusieurs itérations. Elle ne permet pas de déduire le score sur de nouvelles tâches.

La 107 a utilisé 271 appels au modèle en 899 secondes hors correcteur, pour 0,107857 USD d’inférence déclarée. Les 25 tentatives publiques réussies du groupe Qwen ont utilisé 51 à 146 appels, médiane 76. Bird dépense ici 3,57 fois cette médiane d’appels. Il y a eu 77 commandes contenant `go test`, dont 71 avec `-run`. Le premier commit est observé à l’appel 262, après un refus de l’outil de commit sur le contenu d’un fichier. Git confirme finalement un répertoire propre.

**Deux évaluations ont divergé.** Le contrôle interne de Bird gardait 39 vérifications ouvertes associées à des versions antérieures des fichiers. Le vérificateur indépendant a validé le correctif final. Les incertitudes du contrôle interne ne doivent ni annuler un résultat officiel du vérificateur ni servir à déclarer la tâche résolue sans test externe. Aucun de ces essais ne constitue un classement officiel.

![Nombre d’appels au modèle, commandes Go et verdict indépendant par harnais](go102.svg)

Pour le contexte, voir le [tirage et les 8 100 verdicts publics](deepswe99.md). Sur 11 tâches DeepSWE sur 108 (10,19 %), Bird 86 obtient 0/11 au premier essai, OpenHands SDK 10/11 et DeepSeek Harness 9/11. L’échantillon ne paraît pas exceptionnellement difficile pour les 25 contrôles. Les essais suivants servent au développement. Ils ne constituent ni un nouveau passage complet ni un classement officiel.

## Livraison et qualité des corrections

Les [reçus des versions 86 et 87](receipts88.json) et les [essais exploratoires](receipts89.json) contiennent **58 essais DeepSWE notés sur 11 tâches** avant la 105. Les variantes et les tentatives se recouvrent. On ne peut pas les additionner pour obtenir le score d’une seule version.

* **40 correctifs vides** représentent 8 013 des 15 481 appels. Dans 21 cas, le répertoire avait encore des changements. Il était propre dans 18 cas. L’information manque pour le dernier. Un fichier local peut être un brouillon ou un fichier de test. Sa présence ne prouve pas qu’une solution existait.
* **18 correctifs non vides** sont parvenus au vérificateur. Sur 16 essais, au moins une nouvelle assertion passe. Sur quatre essais, des tests existants ne passent plus tous. Ces catégories se recoupent. Le total de tâches entièrement réussies reste nul avant la 105.

### Premiers essais de diagnostic

Un seul passage par version et par tâche, avec Qwen4-35B-A3B en effort élevé chez Pearl Research. L’export Go a servi au développement. La tâche Python a permis d’identifier un défaut lié à la branche de départ. Le tirage initial comportait ces tâches. Elles ne suffisent pas à estimer le taux de réussite sur les 108 tâches du banc. Les 25 contrôles du Hub ont le même numéro d’essai, avec une autre infrastructure. Les coûts ci-dessous sont ceux de l’inférence déclarée, hors exécution et vérification. Seuls les verdicts rendus figurent dans ce tableau.

| Tâche | Bird | Appels | Diff en octets | Nouveaux tests | Tests existants | Inférence USD | Verdict | Autres harnais ayant réussi |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| FastAPI · signalement des dépréciations | [107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | 167 | 62791 | 137/137 | 3134/3134 | 0,067180 | Réussi | 17/25 |
| FastAPI · signalement des dépréciations | [108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | 210 | 64443 | 128/137 | 3134/3134 | 0,081357 | Échec | 17/25 |
| Python · portée des données | [105](https://github.com/dubrouarthur/Bird-Harness/tree/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) | 58 | 0 | 0/72 | 1286/1286 | 0,015400 | Échec | 5/25 |
| Python · portée des données | [106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) | 216 | 28428 | 47/72 | 1286/1286 | 0,083855 | Échec | 5/25 |
| Python · portée des données | [107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | 303 | 52395 | 63/72 | 1286/1286 | 0,151086 | Échec | 5/25 |
| Python · portée des données | [108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | 546 | 46483 | 72/72 | 1286/1286 | 0,303949 | Réussi | 5/25 |
| Go · export du graphe | [105](https://github.com/dubrouarthur/Bird-Harness/tree/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) | 299 | 34021 | 19/20 | 17/17 | 0,112487 | Échec | 21/25 |
| Go · export du graphe | [106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) | 199 | 32040 | 19/20 | 17/17 | 0,067766 | Échec | 21/25 |
| Go · export du graphe | [107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | 271 | 32788 | 20/20 | 17/17 | 0,107857 | Réussi | 21/25 |
| Go · export du graphe | [108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | 277 | 32561 | 19/20 | 17/17 | 0,108496 | Échec | 21/25 |
| Go · export du graphe | [109](https://github.com/dubrouarthur/Bird-Harness/tree/1c32aec976f3f18f7216efee6cd9895c2d8d865e) | 117 | 28400 | 18/20 | 17/17 | 0,038243 | Échec | 21/25 |

### Une branche absente désactive deux mécanismes

Sur [python-statemachine](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/python-statemachine-state-data-scoping), la consigne demande de partir de `main`. Dans une nouvelle copie de l’image officielle, `git for-each-ref` donne une seule branche locale, `develop`. Elle pointe sur `8d17ba9f6ba8420cf05fddb94013bc221ed9a222`, la révision complète du manifeste. Le répertoire est propre, sans dépôt distant. Le collecteur compare cette révision à `HEAD`.

La [105](https://github.com/dubrouarthur/Bird-Harness/blob/2d0e917bb76413b5af4e3148a81ab7d17cc9e917/birds/standalone.py#L1919-L1930) conditionne l’outil de commit **et** la conservation du contexte long à la présence de la branche demandée au bon commit. Dans un dépôt synthétique, à fichiers et commit identiques, ajouter la référence manquante rétablit l’outil, et la retirer le désactive. Sur le véritable essai Python, l’outil n’a jamais été proposé. Après trois écritures, treize compressions partielles et 58 appels, l’arrêt pour absence de progrès laisse un fichier non suivi. Il n’y a aucun changement de fichier suivi à la collecte. Les agrégats ne permettent pas d’attribuer l’arrêt lui-même à Git.

La [106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) sépare le suivi des vérifications et du contexte de l’autorisation de commit. Elle reprend l’attestation de la 90, qui ne couvrait que le couple `main` et `master`. Pour une copie isolée sans dépôt distant, l’hôte peut fournir la révision complète du manifeste et la branche par défaut observée avant le premier appel. Bird exige une seule branche, un état propre, la concordance des révisions et une branche de travail distincte. La différence de nom reste signalée. Aucune référence manquante n’est créée. Le modèle ne peut pas activer ce mode par son message. Les sessions ordinaires gardent leurs contrôles.

Les [tests de livraison](https://github.com/dubrouarthur/Bird-Harness/blob/2674608bf2c817c08e30b7239d24f2ddfff3fa8e/tests/test_snapshot_base.py) couvrent notamment une autre branche créée en cours de tâche, une base déplacée, un dépôt distant ajouté et un fichier étranger. Une branche de départ attestée permet la remise d’un travail vérifié par Git. Elle ne démontre ni l’équivalence d’une branche absente ni la justesse du code.

### Quand le travail se transforme en répétition

Sur les [traces publiques](sequence100.csv) de neuf harnais et trois tentatives par tâche, les 25 réussites Go ont une médiane de 76 appels, sept commandes contenant `go test` et zéro contenant `go run` (maximum 14). Les cinq réussites Python ont une médiane de 203 appels. Les deux populations diffèrent des 25 harnais à une tentative du tableau. Une limite universelle d’appels masquerait cette différence.

La 106 invite à traduire les exemples manuels répétés en assertions vérifiables. Elle conserve le conseil de réparation après un test échoué, même si Git demande aussi une intervention. Un filtre de sortie peut masquer le code de retour du test. La présence d’une commande dans une trace ne donne aucun point.

### Vérifier le correcteur indépendamment de Bird

Nous avons isolé le correcteur dans une copie distincte après la collecte, sans lui demander d’évaluer une réponse du modèle. En appliquant la solution de référence dans le dépôt et en la collectant par Git, puis en évaluant aussi un correctif vide, on obtient les résultats suivants.

| Contrôle | Nouveaux tests avec référence | Nouveaux tests sans correctif | Tests existants dans les deux cas |
|---|---:|---:|---:|
| [Python](https://huggingface.co/jobs/adubrou/6b281bc81ba84414f287dec3) | 72/72 | 0/72 | 1 286/1 286 |
| [Go](https://huggingface.co/jobs/adubrou/6b281bc9b24e6835cb5c73fd) | 20/20 | 0/20 | 17/17 |

Le vérificateur distingue les deux cas sur ces deux tâches. Ces quatre contrôles ne valident pas les autres images, la génération ni l’équivalence de notre infrastructure avec celle du Hub. Le [modèle du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/models.json) utilise Qwen4-35B-A3B en FP8 sur SGLang. Nos appels passent par une autre route. Nous n’avons pas établi l’identité des poids servis et de la configuration de décodage. Aucun taux de ce tableau ne constitue un classement officiel.

Sur Python, la 106 a produit un commit à l’appel 199. Le correctif collecté mesure 28 428 octets. Il réussit 47 des 72 tests nouveaux, contre zéro pour la 105. Sur Go, la 106 termine en 199 appels contre 299 mais reste à 19 tests sur 20. Les compteurs ne permettent pas de conclure que le même test manque. Sur les deux tâches, la 106 reste à **0/2**. Avec un seul essai par condition, on ne peut pas attribuer toute la variation à une modification de code.

Sur Go, 74 commandes de la 106 reconnues comme tests contiennent un caractère de tube. Les [autres harnais](go102.csv) utilisent aussi des filtres dans 184 des 199 commandes étudiées. Une chaîne de caractères ne prouve ni le statut du processus de test ni la cause du dernier échec. Il faut relever le statut séparément et revoir les cas que les exemples de l’agent ne couvrent pas.

Sur [Python](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dffd), la 107 atteint 63/72 contre 47/72 pour la 106, avec les 1 286 tests existants réussis dans les deux cas. Elle effectue 303 appels contre 216. La 107 a donc amélioré le nombre de nouveaux tests passés au prix de 87 appels de plus sur cet essai. Les neuf échecs restants empêchent la résolution.

Sur les seules tâches 17 et 19, **la 107 résout 1 tâche sur 2, la 86 et les 105–106 aucune**. DeepSeek Harness, OpenCode et OpenHands SDK obtiennent 2/2. Parmi les 25 harnais publics, 20 partagent le résultat de Bird et deux sont à zéro. Cette comparaison sur des tâches déjà étudiées ne permet pas de départager les ex æquo ni d’inférer un rang sur le banc entier.

Sur [FastAPI](https://huggingface.co/jobs/adubrou/6b281fa6b24e6835cb5c76e0), la 108 obtient **128/137** et conserve **3 134/3 134** tests existants. La 86 ne remettait aucun correctif et la 87 obtenait 122/137. La 108 remet un diff de 64 443 octets en 210 appels contre 555 appels pour la 87. Sur 18 pipelines dont le statut global est mesuré, 11 renvoient un code non nul. Cela ne désigne ni 11 échecs d’assertion distincts ni les neuf tests manquants chez le vérificateur. Les trois versions obtiennent zéro sur cette tâche.

### Ce que les tests internes mesurent

La [106](https://huggingface.co/jobs/adubrou/6b2819681ba84414f287dd4c) a échoué à trois tests internes sur 3 483. La [107](https://huggingface.co/jobs/adubrou/6b281b1c1ba84414f287de53) a réussi les 3 501 tests de sa suite. Les contrôles portent notamment sur la portée du contexte et sur les conseils après une édition refusée. Ces résultats ne remplacent pas le vérificateur DeepSWE.

Le [rejeu de la 107](rpv107.csv) présente 818 paires d’appels au décodeur. Sur 542 paires convertibles concernant le même fichier, 17 passent avec les chemins bruts et 541 quand le processus de travail confirme son répertoire racine. Aucune des 223 paires portant sur deux fichiers distincts ne passe. Le gain de 524 admissions mesure la compatibilité des appels. Ce rejeu n’écrit aucun fichier et n’attribue aucun point à une tâche.

### Vérifier le résultat avant de poursuivre

[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/index.ts#L250-L256) demande de lire le code de sortie de chaque action. [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L305) distingue une action répétée avec le même résultat de plusieurs appels invalides dans une même réponse. Une sortie filtrée qui masque la première erreur peut ainsi perturber à la fois le diagnostic et la détection des répétitions. Ce mécanisme reste une hypothèse sur le parcours Go.

La [108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) exécute une seule fois les commandes de test simples terminées par `tail`. Quand Bash est disponible et que l’environnement le permet, `pipefail` signale un échec même si le filtre réussit. La sortie ne permet jamais de valider la suite entière. Un échec du filtre ne devient pas un échec d’assertion. Les commandes plus complexes et `head`, qui peut fermer le tube avant la fin des tests, conservent leur sémantique habituelle.

Sur les 199 commandes publiques Go, 121 utilisent `tail`. Le [détecteur réel](go108.py) reconnaît 46 commandes sur ces 121. Le décompte est lexical et ne mesure aucune résolution. Les [3 524 tests internes](https://huggingface.co/jobs/adubrou/6b281ea4b24e6835cb5c7609) comprennent 23 cas ciblés. Pour reproduire le décompte, depuis la racine du dépôt, `PYTHONPATH=bench:bench/campaign python -B bench/campaign/random20/go108.py CHEMIN_108` attend une copie Git à la révision `06b8f62f271abfb0f4bdd1934070584ffa0abcea`. Le script lit les traces publiques et contrôle leurs empreintes sans exécuter leurs commandes.

### Du test ciblé au contrôle du module

Nous avons [analysé les enchaînements](cycles109.py) des [297 trajectoires Qwen](cycles109.csv) du panel initial. Les tours comprenant une édition détectée séparent les séquences de tests. Les commandes mixtes de ces tours ne sont pas comptées. Le nombre de commandes est différent du nombre de tests individuels et du nombre de tours. Une absence de `-run` ne prouve pas une couverture complète.

* Dans les 25 trajectoires Go réussies, la plus longue séquence entre deux éditions ou aux extrémités contient trois commandes de test en médiane et sept au maximum. Toutes les 25 comportent une commande Go sans `-run`. Les deux trajectoires échouées en comportent également une. Aucun de ces critères ne suffit à prédire la réussite.
* Sur Python, les cinq trajectoires réussies comprennent 32 commandes de test en médiane et 14 retours du test à l’édition. Les 22 autres comprennent respectivement 20,5 et 8,5. Avec seulement cinq réussites, on ne peut pas attribuer l’écart à une cause unique.
* Sur les onze tâches, 21 des 176 réussites et 14 des 121 échecs comportent une séquence de huit commandes de test ou plus. Un plafond universel de sept serait donc mal justifié.

Le test de reproduction local exécute une assertion Python fausse puis vraie, directement puis avec `2>&1 | tail -1`. À assertion fausse, le processus filtré renvoie 0 en 107 et 1 en 108. Le registre de vérification passe d’inconnu à échec. À assertion vraie, le succès filtré reste inconclusif dans les deux versions. Le test direct renvoie 1 puis 0. Le compteur du test confirme une seule exécution à chaque essai.

Pour recalculer les données, exécuter `PYTHONPATH=bench:bench/campaign python -B bench/campaign/random20/cycles109.py` depuis la racine. Le script contrôle les empreintes des 297 traces et ne publie que des identifiants, mesures agrégées et empreintes.

La [109](https://github.com/dubrouarthur/Bird-Harness/tree/1c32aec976f3f18f7216efee6cd9895c2d8d865e) conserve une fenêtre de huit empreintes par révision et type d’outil de test. L’avis sur un résultat répété nécessite la même commande, le même répertoire et la même sortie sur les mêmes fichiers. Un autre avis propose de vérifier le module quand plusieurs sélections étroites se suivent. Ces avis n’ajoutent aucun appel automatique et ne permettent pas de valider un test. Le mécanisme distingue aussi les échecs de sous-tests Go à durée variable. [3 546 tests internes](https://huggingface.co/jobs/adubrou/6b282149b24e6835cb5c785c) ont réussi. Les répétitions donnent des résultats variables.

### Suivi du panel de la 107

Les premiers essais utilisent le [tirage préexistant](schedule.csv), avec onze tâches DeepSWE. Les journaux d’exécution sont hébergés sur Hugging Face et peuvent demander une connexion. La notation n’utilise que les lignes de verdict terminées. Les tâches en file ou les incidents sans verdict n’entrent pas dans le numérateur ni dans le dénominateur des essais notés.

| Groupe | Emplacements du tirage | Tentative |
|---|---|---:|
| [Go](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dff9) | 19 | 1 |
| [Python](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dffd) | 17 | 1 |
| [A](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac) | 10, 7, 4 | 1 |
| [B](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9) | 15, 12, 14 | 1 |
| [C](https://huggingface.co/jobs/adubrou/6b2821ef1ba84414f287e2c1) | 18, 9, 3 | 1 |
| [Répétition Go](https://huggingface.co/jobs/adubrou/6b2821a91ba84414f287e29c) | 39 | 2 |

Voir [l’audit du réseau et des témoins](audit110.md). La seconde tentative Go de la 107 échoue à 19/20. La 108 passe les 72 tests nouveaux sur Python mais échoue sur Go et FastAPI. Les emplacements 12 et 18 sont exclus pour tous les harnais de la nouvelle comparaison après détection d’un blocage du réseau local. Les mesures historiques restent disponibles pour l’audit.

[Recalcul hors ligne](diagnose106.py) avec `python -B bench/campaign/random20/diagnose106.py`. Les contrôles utilisent les reçus de chaque version et les empreintes des séries de référence. Les variantes expérimentales restent séparées de la production.

## Un même problème, plusieurs trajectoires

Tâche publique `task-task-graph-export`, premier essai de chaque version. Les appels et les octets proviennent des [reçus de vérification](receipts89.json).

| Bird | Appels | Première écriture demandée | Premier test détecté | Commandes avec go test | Diff collecté | Nouveaux tests | Existants | Résolue |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 99 | 214 | 39 | — | 0 | 0 | 0/20 | 17/17 | Non |
| 100 | 201 | 29 | 156 | 13 | 28015 | 19/20 | 17/17 | Non |
| 101 | 39 | 32 | — | 0 | 0 | 0/20 | 17/17 | Non |
| 102 | 108 | 29 | 45 | 28 | 26749 | 17/20 | 17/17 | Non |
| 105 | 299 | 26 | 41 | 76 | 34021 | 19/20 | 17/17 | Non |
| 106 | 199 | 33 | 74 | 74 | 32040 | 19/20 | 17/17 | Non |
| 107 | 271 | 43 | 76 | 77 | 32788 | 20/20 | 17/17 | Oui |
| 108 | 277 | 46 | 68 | 76 | 32561 | 19/20 | 17/17 | Non |
| 109 | 117 | 43 | 88 | 16 | 28400 | 18/20 | 17/17 | Non |

* **99** effectue 17 écritures. On compte 114 commandes contenant au moins un des termes `go build`, `go run`, `go test` ou `go list`. Le détecteur de suite ne repère aucun `go test` littéral. Il y a trois lots mixtes refusés, 16 exécutions refusées et un dépassement de délai. La révision finale n’incorpore pas les deux fichiers non suivis et les trois modifications non indexées. Le vérificateur reçoit zéro octet. Ces données ne permettent pas de mesurer la qualité du travail resté sur disque.
* **100** effectue 15 commandes contenant `go build` et 13 contenant `go test`, dont huit ciblées par `-run`. Le premier test arrive après 77 % des appels. Quatre refus de `project_commit` indiquent un désaccord sur le fichier. Un commit en ligne de commande échoue faute d’identité. Un autre aboutit. Le diff fait 28 015 octets, l’arbre est propre et un nouveau test échoue. La version n’a fusionné aucune paire d’éditions sur cet essai. On ne peut pas attribuer les 19 tests réussis au regroupement.
* **101** s’arrête avec `empty_output` et un fichier non suivi. Les compteurs indiquent cinq rejets liés à la lecture et deux lots mixtes avec une commande. Aucun appel Go détecté. L’incitation à passer des compilations répétées à un test ciblé n’a jamais été déclenchée. L’essai ne dit donc rien sur son efficacité. Les agrégats ne permettent pas de reconstituer le dernier appel invalide.
* **102** produit un commit local vérifié au premier appel à l’outil dédié. Le compteur relève 28 commandes contenant `go test`, dont 24 ciblées. Le premier test arrive à l’appel 45. La 102 consomme 108 appels, 4 616 428 jetons d’entrée cumulés et 0,030258 USD d’inférence déclarée, contre 201 appels, 13 304 965 jetons et 0,067712 USD pour la 100. Soit 46,3 % d’appels et 55,3 % de coût d’inférence en moins sur cet essai. La couverture des nouveaux tests descend toutefois de 19 à 17 sur 20. Le compteur de relance restreinte ne se déclenche pas. Un seul rejet de lecture est observé, sans indice de borne initiale inférieure à 1. La première vérification précède le seuil de trois compilations. Cette comparaison ne permet donc pas d’attribuer l’économie à ces modifications.

**Décision** · Aucune promotion sur ce résultat. Cette comparaison des versions 100 et 102 porte sur un cas connu. La 102 est plus rapide ici (376 s contre 789 s hors vérificateur). La 100 passe davantage de tests indépendants. Les deux obtiennent zéro tâche résolue. Les montants excluent la machine, le vérificateur et les essais interrompus.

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

Les entrées moyennes par appel ont presque quadruplé. À l’appel 680, la 100 atteint 115 438 567 jetons en entrée et 202 187 en sortie, contre 40 040 668 et 196 497 pour le [premier essai réussi de DeepSeek Harness](calls99.csv) en 194 appels. À ce point intermédiaire, Bird n’avait pas encore observé de commit. Les deux rejets de lots mixtes et le rejet de lecture sont tous antérieurs au 100ᵉ appel. Ils n’expliquent pas directement les centaines de tours suivants. Les commandes déjà vues peuvent être des tests légitimement relancés après correction.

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
| Bird 100 | 826 | 27/38 | 172/172 | Échec |

Les nombres de tests par catégorie ne sont pas extraits pour les harnais publics. Les 27 trajectoires publiques contiennent une commande de commit détectable, y compris les onze échecs. Sur le passage de la 100, le premier signal de test intervient à l’appel 41 et la première demande d’écriture à l’appel 42. Le vérificateur a reçu un diff de 70 640 octets. Le premier commit est observé à l’appel 826. Bird passe 27 nouveaux tests contre 31 pour la 96, en ayant utilisé presque deux fois plus d’appels (826 contre 418). Au terme de l’essai, 39 des 41 contrôles suivis se rapportent à des versions précédentes des fichiers. La priorité est de repérer une boucle qui ne produit plus de nouvelle observation, en distinguant les véritables changements de code, les tests dont le périmètre change et les répétitions à résultat identique.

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

Les versions 103 et 104 ont été vérifiées par les tests du logiciel uniquement. Aucune d’elles ne reçoit de rang ni de score DeepSWE à ce stade.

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
for item in 99-f4bca7d539e5dad64399cdb52cad5e0309eeab67 100-dc5f01d93907b690c97b99af37446b1877ea8c12 107-81c4a029d3c9694d92ef9defbf726e01bbb5bcc7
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

# DeepSWE 1.1 · Pourquoi Bird rendait des correctifs vides

Le premier relevé brut, avant contrôle du réseau, portait sur cinq tâches de la 107 (10, 15, 17, 18 et 19). Bird 107 comptait **deux réussites vérifiées** sur cinq contre aucune pour Bird 86. Ce relevé inclut un environnement défectueux. Voir la comparaison corrigée en fin de page. OpenCode et OpenHands SDK réussissent les cinq. À première vue, Bird a généré presque autant de jetons qu’OpenHands (425 772 contre 453 327). La différence est dans la répartition. Bird utilise 1 286 appels contre 527, soit 331 jetons produits par appel contre 860. L’entrée cumulée atteint 105,7 millions contre 46,7 millions. Les sites d’inférence et les mesures de jetons diffèrent. On ne peut attribuer cet écart à une seule cause.

[Analyse des erreurs et des trajectoires, dont les tests de Bird 113](errors113.md)

### Ce que nous avons testé

* Les [58 essais notés avant la 105](trajectories100.md) comprennent 40 diffs vides. Sur ces 40, 28 se terminent par `no_progress`, neuf par `answer` et trois par `empty_output`. Douze des 28 arrêts pour absence de progrès laissaient des changements sur disque. Un arrêt de ce type peut interrompre une boucle réelle ou une tâche qui avançait encore. Les journaux historiques ne permettent pas de reconstituer chaque décision.
* Avec la 107, les cinq premiers essais notés remettent tous un correctif. Sur [Go](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dff9) les 20 tests nouveaux et 17 anciens passent. [La répétition](https://huggingface.co/jobs/adubrou/6b2821a91ba84414f287e29c) tombe à 19/20 nouveaux pour 170 appels. Sur [FastAPI](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9), 137/137 nouveaux et 3 134/3 134 anciens passent en 167 appels. La 108 n’y obtient que 128/137. Sur Go, la 108 passe 19/20 et la 109 passe 18/20. Les marqueurs des deux nouvelles consignes de la 109 n’ont pas été observés dans les requêtes de cet essai. La baisse ne prouve donc pas un effet de ces consignes.
* La 107 échoue sur Python (63/72 tests nouveaux) et SQLite (51/60) malgré la réussite de tous les tests existants. Dans l’ancien environnement non valide sur ofetch, elle ne conserve que 7/13 tests existants et passe 38/47 nouveaux. La livraison Git ne résout pas la couverture fonctionnelle.

Sur [Python](https://huggingface.co/jobs/adubrou/6b281fa61ba84414f287e14b), la 108 produit à son tour une réussite complète avec 72/72 tests nouveaux, 1 286/1 286 anciens, 546 appels, 2 313 secondes et 0,303949 USD d’inférence déclarée. Le contrôle interne gardait 21 vérifications d’anciennes révisions ouvertes. Sur les trois premiers essais communs (15, 17, 19), **la 107 obtient 2/3, la 108 obtient 1/3 et la 86 obtient 0/3**. Choisir la meilleure version par tâche après observation des résultats donnerait artificiellement 3/3.
* Sur [Bandit](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac), le premier essai 107 se termine après 72 appels. Le banc observe cinq écritures, quatre refus de commandes, un arrêt pour inactivité, trois fichiers suivis modifiés et un fichier non suivi. Le vérificateur reçoit zéro octet. Impossible de savoir si les modifications auraient réussi. Les [contrôles publics de référence](public110.csv) portent sur des tentatives indépendantes.

### Koota après le premier commit

Sur [ce premier essai 107](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac), le premier commit est observé à l’appel 302. Une écriture réussit encore à l’appel 548. Bird s’arrête pour absence de progrès après 612 appels. Six fichiers présentent des changements non indexés et un fichier est non suivi. La [collecte officielle](https://github.com/datacurve-ai/deep-swe/blob/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/koota-pair-relation-tracking/task.toml#L31) compare la base à HEAD. Le correctif collecté mesure 28 956 octets. Il réussit les 172 tests existants et aucun des 38 nouveaux. La nature des changements restants et leur effet sur les tests sont inconnus.

Les [mesures publiques](public110.csv) donnent 179 appels et 161 088 jetons générés pour OpenHands SDK et 194 appels et 196 497 jetons pour DeepSeek Harness, tous deux en réussite sur cette tentative. Bird utilise 612 appels pour 168 334 jetons générés. Les compteurs et les hébergeurs diffèrent. Le [contrôle de remise de la 107](https://github.com/dubrouarthur/Bird-Harness/blob/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7/birds/canvas/work.py#L1513-L1554) sait signaler des modifications après un commit mais il est soumis à plusieurs conditions d’arrêt. Les journaux n’identifient pas la condition précise qui a empêché la remise de tous les changements. La correction des refus de syntaxe de la 112 ne prouve aucune amélioration dans ce cas.

### Une même faiblesse Git, deux causes

Pour Python, le dépôt n’avait que `develop` et la demande mentionnait `main`. Pour [eicrud](https://github.com/datacurve-ai/deep-swe/blob/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/eicrud-keyset-pagination-cursor/task.toml), le manifeste donne en plus une révision abrégée, `68dafce`. L’adaptateur de test demandait une chaîne de quarante caractères pour confirmer la révision. La [vérification de l’image](https://huggingface.co/jobs/adubrou/6b2828001ba84414f287e86c) a constaté une unique branche `develop`, aucun dépôt distant et zéro changement. Le commit complet de cette copie et la [révision publiée](https://github.com/eicrud/eicrud/commit/68dafce500a85227b996d8fcab466d7a0c88809e) sont identiques.

Le [premier essai, emplacement 12](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9) n’a pas proposé l’outil de remise. Le contexte commence à perdre des résultats à l’appel 23. Après 238 appels, 48 compressions partielles et deux écritures, la tâche s’arrête sans remise. Le vérificateur sort lui-même avec le code 1. L’incident est conservé séparément, sans note inventée. [La reprise, emplacement 32](https://huggingface.co/jobs/adubrou/6b282833b24e6835cb5c7f2a), utilise le code 107 et [un adaptateur corrigé](pins110.py). La valeur courte seule ne suffit jamais. L’identité de la source, de l’image et du commit complet est exigée, puis Bird vérifie les branches et la copie. Le journal de cette reprise confirme la révision avant le premier appel. Aucun résultat de reprise ne remplace le premier essai.

### Un faux négatif vérifié sur la solution de référence

Les 113 manifestes de la [révision du dépôt DeepSWE](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks) précisent `no-network` pour l’agent et le vérificateur, dont les onze tâches tirées. Le Hub retient 108 tâches pour le classement. L’hôte accède au modèle sur Hugging Face et prépare les dépendances nécessaires. Les espaces de travail qui exécutent le code restent isolés d’Internet. Le [diagnostic TCP](https://huggingface.co/jobs/adubrou/6b2828efb24e6835cb5c7fce) a montré que `network="none"` interdisait aussi les connexions locales en Python, avec nc et avec Node. Les trois contrôles passent quand seule l’adresse `127.0.0.1` est autorisée. [La politique du banc](net110.py) applique ce réglage aux deux espaces séparés.

| Tâche et politique | Correctif | Tests nouveaux | Tests existants | Verdict |
|---|---|---:|---:|---|
| [ofetch, connexions bloquées](https://huggingface.co/jobs/adubrou/6b28294a1ba84414f287e995) | Vide | 0/47 | 8/13 | 0 |
| ofetch, connexions bloquées | Référence | 47/47 | 8/13 | **0 injustifié** |
| [ofetch, échanges locaux](https://huggingface.co/jobs/adubrou/6b28294ab24e6835cb5c803d) | Vide | 0/47 | 13/13 | 0 |
| ofetch, échanges locaux | Même référence | 47/47 | 13/13 | **1** |
| [eicrud, connexions bloquées](https://huggingface.co/jobs/adubrou/6b28285a1ba84414f287e898) | Vide | — | — | Vérificateur interrompu |
| [eicrud, échanges locaux](https://huggingface.co/jobs/adubrou/6b28294b1ba84414f287e997) | Vide | 0/14 | 168/168 | 0 |
| eicrud, échanges locaux | Référence | 14/14 | 168/168 | **1** |

Sur ofetch, les deux vérifications ont traité le même correctif de référence de 21 330 octets. Sur eicrud, le vérificateur attendait MongoDB pendant 90 secondes. Le [second contrôle à vide](https://huggingface.co/jobs/adubrou/6b2829131ba84414f287e961) donne également 0/14 et 168/168. La campagne sépare les relances avec échanges locaux sur [ofetch, essai 38](https://huggingface.co/jobs/adubrou/6b28297f1ba84414f287e9c2) et [eicrud, essai 52](https://huggingface.co/jobs/adubrou/6b282a79b24e6835cb5c80f3) de l’essai 32 où seule la révision Git avait été corrigée. Un contrôle positif ne donne aucun point à Bird. Sur [Boa](https://huggingface.co/jobs/adubrou/6b282ae01ba84414f287eab2), le premier lancement ayant échoué avant l’inférence à la lecture d’un verrou de compilation Rust, la reprise exclut uniquement le cache incrémental après avoir contrôlé qu’aucun fichier suivi ne s’y trouve.

Pour rejouer les témoins, utiliser [calibrate111.py](calibrate111.py) avec Python 3.12, Git, `huggingface_hub==2.8.0`, `httpx` et un jeton HF d’exécution dans l’environnement de l’hôte. La commande `python calibrate111.py --slot 18 --run` crée trois espaces CPU facturés sans requête au modèle. Choisir le numéro de tâche du tableau ci-dessous. Les deux tâches Go et la préparation de Rust utilisent une machine supplémentaire pour les dépendances. Avec `--reproduce-blocked`, un échec du contrôle est attendu. L’évaluation de la solution de référence se fait dans des espaces distincts des essais de Bird.

### Calibration sur le tirage

**11/11 tâches du tirage** avec deux témoins conformes sous la politique locale. Chaque ligne exige un échec du correctif vide, une réussite de la référence et tous les tests existants réussis dans les deux cas. Ces contrôles portent sur le vérificateur et son environnement. Ils ne mesurent pas la capacité du modèle à résoudre la tâche.

| Tâche et journal | Vide · nouveaux | Référence · nouveaux | Existants dans les deux cas |
|---|---:|---:|---:|
| [3 · boa](https://huggingface.co/jobs/adubrou/6b282cfcb24e6835cb5c8326) | 0/17 | 17/17 | 7/7 |
| [4 · koota](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2c) | 0/38 | 38/38 | 172/172 |
| [7 · bandit](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2a) | 0/69 | 69/69 | 282/282 |
| [9 · clack](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2c) | 0/82 | 82/82 | 643/643 |
| [10 · sqlite](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2a) | 0/60 | 60/60 | 1038/1038 |
| [12 · eicrud](https://huggingface.co/jobs/adubrou/6b28294b1ba84414f287e997) | 0/14 | 14/14 | 168/168 |
| [14 · kgateway](https://huggingface.co/jobs/adubrou/6b282c27b24e6835cb5c8224) | 0/2 | 2/2 | 214/214 |
| [15 · fastapi](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2a) | 0/137 | 137/137 | 3134/3134 |
| [17 · python](https://huggingface.co/jobs/adubrou/6b282bda1ba84414f287eb2c) | 0/72 | 72/72 | 1286/1286 |
| [18 · ofetch](https://huggingface.co/jobs/adubrou/6b28294ab24e6835cb5c803d) | 0/47 | 47/47 | 13/13 |
| [19 · task](https://huggingface.co/jobs/adubrou/6b282c27b24e6835cb5c8224) | 0/20 | 20/20 | 17/17 |

### Réseau du banc et historique

Le [protocole du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard) conserve Internet depuis le shell pour Terminal-Bench 2.1. Sur DeepSWE 1.1 les nouveaux essais sont hors Internet depuis le 23 octobre 2026. Certaines références plus anciennes conservent leurs essais en ligne, les essais avec recherche de la solution ayant été rejoués. Les lignes publiques ne permettent pas d’établir une parité réseau essai par essai.

* [Terminal-Bench 2.1](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks) indique `allow_internet = true` dans les 89 manifestes du dépôt, dont les neuf tâches tirées. Le Hub utilise 87 tâches. Les 12 lanceurs historiques inspectés (86, 87, 89 et 94) utilisent des Jobs HF pour Terminal-Bench sans désactiver Internet. L’option `none` du même fichier concerne la fonction DeepSWE. Les commandes archivées ne permettent pas d’affirmer que chaque destination répondait à l’époque. Un [contrôle HTTPS indépendant](https://huggingface.co/jobs/adubrou/6b282de41ba84414f287ec9f) dans l’image du créneau 1 a obtenu HTTP 200 depuis le shell sur cinq domaines publics et sur une adresse locale, sans fournir de jeton au conteneur. Aucun point ne provient de ce contrôle.
* Les paramètres archivés de [Bird 86 sur ofetch](https://huggingface.co/jobs/adubrou/6b27eabe1ba84414f287af0a) et [eicrud](https://huggingface.co/jobs/adubrou/6b27eb561ba84414f287afc5), comme ceux de [Bird 87](https://huggingface.co/jobs/adubrou/6b27eabf1ba84414f287af0c) sur [ces deux cas](https://huggingface.co/jobs/adubrou/6b27eb561ba84414f287afc9), autorisaient déjà `127.0.0.1`. Le premier lot 107 avait perdu cette exception. Les incidents de ce lot n’expliquent donc pas les zéros de la 86. Sur Boa, le [lanceur 86](https://huggingface.co/jobs/adubrou/6b27fca6b24e6835cb5c53a2) préparait Rust 1.91.1, contre 1.92.0 dans l’image de référence.
* Le [contrôle des manifestes](net110.py) refuse les suites inconnues, les autorisations contradictoires et les tâches absentes du tirage. Exécuter `python net110.py CHEMIN_DEEPSWE CHEMIN_TERMINAL_BENCH` sur les deux révisions indiquées. Le contrôle vérifie les déclarations, sans exécuter de tâche. La calibration et le diagnostic Git utilisent cette même sélection de politique. Le réseau des VM clients et la production AskBird restent inchangés.

### Quand l’image contient Rust mais que la sandbox n’y a pas accès

Le [premier étalonnage Boa](https://huggingface.co/jobs/adubrou/6b282c27b24e6835cb5c8222) s’est arrêté avant de noter le travail, avec le code 127. [Dans l’image officielle](https://huggingface.co/jobs/adubrou/6b282cb31ba84414f287ebe2), Cargo et rustc 1.92.0 sont disponibles pour l’utilisateur par défaut. [Dans la copie isolée](https://huggingface.co/jobs/adubrou/6b282c7c1ba84414f287eba1), l’utilisateur non privilégié ne trouvait ni Cargo ni rustc. La première tentative sur cette copie a été arrêtée sans note. Le [nouveau contrôle](https://huggingface.co/jobs/adubrou/6b282cfcb24e6835cb5c8326) prépare les outils depuis les distributions publiques et les dépendances du manifeste verrouillé, puis vérifie la version exacte du compilateur et la disponibilité des paquets hors ligne. Cette étape utilise une machine séparée sans correctif du modèle. L’agent et le vérificateur n’ont pas besoin d’une ouverture générale du Web. La disponibilité du compilateur ne suffit pas à valider le correcteur. Seuls les contrôles aboutis figurent dans le tableau. La référence passe les 17 nouveaux tests et les 7 anciens, le correctif vide en passe 0 et 7. [Reprise de Bird](https://huggingface.co/jobs/adubrou/6b282e8d1ba84414f287ed0d) après ces deux contrôles.

Les [mesures](controls112.json) sont contrôlées par [controls112.py](controls112.py). Les deux vérifications sur ofetch et eicrud ont précédé l’élargissement du script aux autres tâches. Les images, tests, versions de dépôts et seuils de réussite restent ceux du tirage.

### Résultats de reprise

* Sur [ofetch](https://huggingface.co/jobs/adubrou/6b28297f1ba84414f287e9c2), Bird 107 remet 41 521 octets en 109 appels. Les 13 tests existants passent, ainsi que 46 tests nouveaux sur 47. Le verdict reste 0. Le diff est différent du premier, donc l’écart de 38 à 46 n’est pas une estimation causale.
* Sur eicrud, la tentative 32 (révision Git confirmée, TCP toujours bloqué) enregistre 16 écritures, trois propositions de commit rejetées au décodage et zéro octet collecté. La vérification s’interrompt avec le code 1. Le motif détaillé des rejets n’était pas enregistré. Aucun score n’est imputé.
* [Bird 107](https://huggingface.co/jobs/adubrou/6b282a79b24e6835cb5c80f3) sur eicrud, avec la révision confirmée et le réseau local. 0/14 nouveaux tests, 168/168 anciens, 275 appels, 0 octets collectés. Verdict 0. À l’arrêt, le traceur comptait 34 écritures réussies et deux tentatives de commit mal formées. Le refus du dernier lot interrompt la tâche. Le correcteur a reçu un diff vide malgré le rétablissement des communications locales.
* [Bird 112](https://huggingface.co/jobs/adubrou/6b282cd3b24e6835cb5c8304) sur eicrud, avec la révision confirmée et le réseau local. 0/14 nouveaux tests, 168/168 anciens, 469 appels, 0 octets collectés. Verdict 0.

[Bird 112](https://github.com/dubrouarthur/Bird-Harness/tree/8f62021846584238496f84fe01b374a7e4b21ca4) part de la 107. Le décodeur distingue les champs incorrects, le nombre de fichiers, les doublons, les chemins et le titre sans recopier de valeur rejetée. Pour un unique appel natif de commit sur une branche locale autorisée, la boucle peut demander une correction supplémentaire sous les garde-fous existants. Un lot refusé ne produit aucun effet. Le modèle doit proposer lui-même un appel valide. Un test local rejoue dans Git un titre invalide puis une liste en double. La 107 s’arrête avant la troisième proposition. La 112 crée un unique commit si la dernière proposition est valide et préserve le travail sans ajout à l’index si elle est invalide. Les [3 518 tests](https://huggingface.co/jobs/adubrou/6b282bc7b24e6835cb5c81d5) passent. [Essai Qwen sur eicrud](https://huggingface.co/jobs/adubrou/6b282cd3b24e6835cb5c8304). Cette reproduction synthétique ne permet pas de déduire les arguments des anciens appels.

### Adapter les mécanismes publics

[OpenCode 2.2.6](https://github.com/anomalyco/opencode/blob/dc2ffcf8bf26f9e669b6aa22b95f50e12be15e06/packages/core/src/tool/plugin/edit.ts#L193-L242) compare la ligne source et sa position dans le bloc demandé pour proposer une zone à relire. Bird 107 classait d’abord les fenêtres par mots communs. Un chevauchement pouvait éliminer le bon emplacement avant la comparaison finale. [Bird 110](https://github.com/dubrouarthur/Bird-Harness/tree/4466201d22aae1258ff1328bf21f3e05118c1023) adapte le vote sur les décalages et ignore les lignes répétées, les lignes trop fréquentes et les vainqueurs ex æquo. L’ancien calcul reste disponible si le signal est ambigu. Aucun indice n’autorise une écriture. La [notice MIT](https://github.com/dubrouarthur/Bird-Harness/blob/4466201d22aae1258ff1328bf21f3e05118c1023/THIRD_PARTY_NOTICES.md) est incluse.

[Le test de localisation](anchor110.py) prend 200 blocs uniques de sept lignes par projet, hors fichiers de test et dépendances vendues, dans trois révisions initiales du banc. On modifie artificiellement la quatrième ligne sans changer la longueur du bloc. Le succès exige le bon début de bloc en première position. [Résultats](anchor110.csv) pour Go Task 121→200, python-statemachine 129→200, FastAPI 140→200. Total 390→600 sur 600. Ces cas ont six lignes intactes, un contexte très favorable au vote. Le protocole ne mesure ni les insertions ni les éditions réellement choisies par le modèle. La [suite 110](https://huggingface.co/jobs/adubrou/6b282619b24e6835cb5c7dc4) passe 3 516 tests.

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/message.py#L329-L339) conditionne le retour du contexte du modèle à une capacité du fournisseur. [Sa liste](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/utils/model_features.py#L349-L360) ne mentionne pas Qwen. La [fiche Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/7e689cc8aa1658cac9c3186dacd502852f312385/README.md#L123) décrit cependant ce fonctionnement. Sur [un essai synthétique](https://huggingface.co/jobs/adubrou/6b2826c4b24e6835cb5c7e2e), le fournisseur accepte les deux formats testés. À observation égale, le tour suivant mesure 275 jetons en entrée et 188 en sortie sans continuité, contre 707 et 5 avec continuité. La réponse finale est correcte dans les trois appels. Cette opération ajoute du contexte et ne garantit aucune économie. Un [premier essai](https://huggingface.co/jobs/adubrou/6b2826aeb24e6835cb5c7e28) n’avait renvoyé aucun état au premier tour et aucune des trois réponses finales ne correspondait exactement à la réponse attendue. Il ne valide pas la continuité.

[Bird 111](https://github.com/dubrouarthur/Bird-Harness/tree/dfc4e673af6b2fa6427795b2d4f55891f87a3bfc) est une seconde branche issue directement de la 107. Dans l’évaluation isolée, cette expérience explicite ne rattache l’état qu’à une séquence identique, aux appels d’outils correspondants et au même modèle. La mémoire est bornée, locale au transport et effacée à la fin de la session. Le contenu n’entre ni dans les outils ni dans la trajectoire publiée. [3 526 tests logiciels](https://huggingface.co/jobs/adubrou/6b2827861ba84414f287e82d) ont réussi. L’option est désactivée par défaut.

Le premier banc comptait les jetons côté hôte mais ne transmettait pas les totaux à Bird. Cela privait le contrôleur du calcul de densité réelle et de la détection du cache. [Le nouveau transport](wire111.py) limite les champs de mesure aux nombres attendus. Les deux bras emploient ce transport et la même échéance monotone. Le traitement ne change que l’option de continuité. Les essais [témoin](https://huggingface.co/jobs/adubrou/6b282897b24e6835cb5c7f5a) et [avec continuité](https://huggingface.co/jobs/adubrou/6b2828971ba84414f287e8c5) sont exploratoires. Un seul couple sur un cas connu ne permet pas de choisir une version de production.

| Continuité Qwen · Go | Nouveaux | Existants | Appels | Requêtes avec état | Durée (s) | Inférence (USD) |
|---|---:|---:|---:|---:|---:|---:|
| [Désactivée](https://huggingface.co/jobs/adubrou/6b282897b24e6835cb5c7f5a) | 20/20 | 17/17 | 127 | 0 | 526,73 | 0,037450 |
| [Activée](https://huggingface.co/jobs/adubrou/6b2828971ba84414f287e8c5) | 19/20 | 17/17 | 130 | 50 | 658,93 | 0,043283 |

Le bras témoin a réussi en 127 appels. Le bras avec continuité échoue à un test près et consomme davantage sur cet essai. Les deux correctifs diffèrent, avec 30 974 et 28 331 octets. L’option reste désactivée. Les deux lignes sont isolées du classement et ne remplacent aucun premier essai.

### Comparaison sur les premiers essais 107 déjà notés

Les essais ofetch et eicrud sont exclus pour toutes les versions et références. Seules les autres tâches avec un verdict pour la 107 entrent ici, selon le [tirage fixé](schedule.csv). Les durées varient, donc le sous-ensemble peut favoriser les tâches courtes. L’échantillon local utilise Pearl Research et les mesures publiques portent sur le modèle FP8 servi par SGLang. Il ne s’agit pas du classement officiel. La [comparaison](compare110.py) utilise 275 lignes du Hub dont les verdicts sont vérifiés sur les onze tâches, une par harnais et par tâche. Les répétitions ne modifient pas ce tableau.

| Harnais | Tâches résolues | Appels | Jetons en entrée | Jetons générés | Jetons générés par appel |
|---|---:|---:|---:|---:|---:|
| openhands-sdk | 8/9 | 1159 | 113266219 | 976361 | 842 |
| deepseek-harness | 7/9 | 1254 | 221649420 | 1444613 | 1152 |
| grok-build | 6/9 | 1477 | 206265440 | 1027030 | 695 |
| bionic | 5/9 | 1021 | 121708054 | 793470 | 777 |
| codex | 5/9 | 1001 | 93885562 | 652421 | 652 |
| crush | 5/9 | 875 | 103598310 | 696571 | 796 |
| fx | 5/9 | 1110 | 155869171 | 854382 | 770 |
| goose | 5/9 | 942 | 86417822 | 734467 | 780 |
| opencode | 5/9 | 1161 | 182466409 | 1095200 | 943 |
| reasonix | 5/9 | 1116 | 148819129 | 1034146 | 927 |
| antigravity | 4/9 | 1107 | 141804508 | 713633 | 645 |
| claude-code | 4/9 | 1017 | 180377230 | 1407014 | 1383 |
| copilot-cli | 4/9 | 855 | 95944320 | 692618 | 810 |
| hermes | 4/9 | 867 | 154540916 | 1210080 | 1396 |
| kimi-code | 4/9 | 1025 | 130437115 | 813594 | 794 |
| mini-swe-agent | 4/9 | 849 | 66146574 | 491463 | 579 |
| mistral-vibe | 4/9 | 1272 | 133638997 | 2042373 | 1606 |
| oh-my-pi | 4/9 | 1214 | 193666288 | 1264013 | 1041 |
| openclaw | 4/9 | 846 | 97106832 | 838552 | 991 |
| qwen-code | 4/9 | 948 | 143395120 | 1193483 | 1259 |
| oppi | 3/9 | 1028 | 108759510 | 591134 | 575 |
| pi | 3/9 | 878 | 72840526 | 553806 | 631 |
| zcode | 3/9 | 1366 | 209353007 | 1351047 | 989 |
| Bird 107 | 2/9 | 2758 | 234999965 | 964294 | 350 |
| cline | 2/9 | 925 | 94484607 | 634240 | 686 |
| minimax-code | 1/9 | 498 | 86694715 | 929868 | 1867 |
| Bird 86 | 0/9 | 2194 | 121963706 | 462869 | 211 |

Pour reproduire la comparaison, exécuter `python compare110.py` dans ce répertoire. L’option `--refresh` lit les tables publiques du Hub et vérifie leur empreinte. Pour reproduire la localisation, exécuter `python anchor110.py CHEMIN_107 CHEMIN_110 DOSSIER_DES_DEPOTS` avec les révisions Git indiquées dans le script. Les programmes du corpus ne sont pas exécutés.

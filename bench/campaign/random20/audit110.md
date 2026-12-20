# DeepSWE 1.1 · Pourquoi Bird rendait des correctifs vides

Le premier relevé brut, avant contrôle du réseau, portait sur cinq tâches de la 107 (10, 15, 17, 18 et 19). Bird 107 comptait **deux réussites vérifiées** sur cinq contre aucune pour Bird 86. Ce relevé inclut un environnement défectueux. Voir la comparaison corrigée en fin de page. OpenCode et OpenHands SDK réussissent les cinq. À première vue, Bird a généré presque autant de jetons qu’OpenHands (425 772 contre 453 327). La différence est dans la répartition. Bird utilise 1 286 appels contre 527, soit 331 jetons produits par appel contre 860. L’entrée cumulée atteint 105,7 millions contre 46,7 millions. Les sites d’inférence et les mesures de jetons diffèrent. On ne peut attribuer cet écart à une seule cause.

### Ce que nous avons testé

* Les [58 essais notés avant la 105](trajectories100.md) comprennent 40 diffs vides. Sur ces 40, 28 se terminent par `no_progress`, neuf par `answer` et trois par `empty_output`. Douze des 28 arrêts pour absence de progrès laissaient des changements sur disque. Un arrêt de ce type peut interrompre une boucle réelle ou une tâche qui avançait encore. Les journaux historiques ne permettent pas de reconstituer chaque décision.
* Avec la 107, les cinq premiers essais notés remettent tous un correctif. Sur [Go](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dff9) les 20 tests nouveaux et 17 anciens passent. [La répétition](https://huggingface.co/jobs/adubrou/6b2821a91ba84414f287e29c) tombe à 19/20 nouveaux pour 170 appels. Sur [FastAPI](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9), 137/137 nouveaux et 3 134/3 134 anciens passent en 167 appels. La 108 n’y obtient que 128/137. Sur Go, la 108 passe 19/20 et la 109 passe 18/20. Les marqueurs des deux nouvelles consignes de la 109 n’ont pas été observés dans les requêtes de cet essai. La baisse ne prouve donc pas un effet de ces consignes.
* La 107 échoue sur Python (63/72 tests nouveaux) et SQLite (51/60) malgré la réussite de tous les tests existants. Dans l’ancien environnement non valide sur ofetch, elle ne conserve que 7/13 tests existants et passe 38/47 nouveaux. La livraison Git ne résout pas la couverture fonctionnelle.

Sur [Python](https://huggingface.co/jobs/adubrou/6b281fa61ba84414f287e14b), la 108 produit à son tour une réussite complète avec 72/72 tests nouveaux, 1 286/1 286 anciens, 546 appels, 2 313 secondes et 0,303949 USD d’inférence déclarée. Le contrôle interne gardait 21 vérifications d’anciennes révisions ouvertes. Sur les trois premiers essais communs (15, 17, 19), **la 107 obtient 2/3, la 108 obtient 1/3 et la 86 obtient 0/3**. Choisir la meilleure version par tâche après observation des résultats donnerait artificiellement 3/3.
* Sur [Bandit](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac), le premier essai 107 se termine après 72 appels. Le banc observe cinq écritures, quatre refus de commandes, un arrêt pour inactivité, trois fichiers suivis modifiés et un fichier non suivi. Le vérificateur reçoit zéro octet. Impossible de savoir si les modifications auraient réussi. Les [contrôles publics de référence](public110.csv) portent sur des tentatives indépendantes.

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

Sur ofetch, les deux vérifications ont traité le même correctif de référence de 21 330 octets. Sur eicrud, le vérificateur attendait MongoDB pendant 90 secondes. Le [second contrôle à vide](https://huggingface.co/jobs/adubrou/6b2829131ba84414f287e961) donne également 0/14 et 168/168. La campagne sépare les relances avec échanges locaux sur [ofetch, essai 38](https://huggingface.co/jobs/adubrou/6b28297f1ba84414f287e9c2) et [eicrud, essai 52](https://huggingface.co/jobs/adubrou/6b282a79b24e6835cb5c80f3) de l’essai 32 où seule la révision Git avait été corrigée. Un contrôle positif ne donne aucun point à Bird. Même sur les autres tâches, l’absence d’erreur du banc reste à vérifier individuellement. Sur [Boa](https://huggingface.co/jobs/adubrou/6b282ae01ba84414f287eab2), le premier lancement ayant échoué avant l’inférence à la lecture d’un verrou de compilation Rust, la reprise exclut uniquement le cache incrémental après avoir contrôlé qu’aucun fichier suivi ne s’y trouve.

Pour rejouer les témoins, utiliser [calibrate111.py](calibrate111.py) avec Python 3.12, Git, `huggingface_hub==2.8.0`, `httpx` et un jeton HF d’exécution dans l’environnement de l’hôte. La commande `python calibrate111.py --slot 18 --run` crée trois espaces CPU facturés sans requête au modèle. Utiliser `--slot 12` pour eicrud. Avec `--reproduce-blocked`, un échec du contrôle est attendu. L’évaluation de la solution de référence se fait dans des espaces distincts des essais de Bird.

### Adapter les mécanismes publics

[OpenCode 2.2.6](https://github.com/anomalyco/opencode/blob/dc2ffcf8bf26f9e669b6aa22b95f50e12be15e06/packages/core/src/tool/plugin/edit.ts#L193-L242) compare la ligne source et sa position dans le bloc demandé pour proposer une zone à relire. Bird 107 classait d’abord les fenêtres par mots communs. Un chevauchement pouvait éliminer le bon emplacement avant la comparaison finale. [Bird 110](https://github.com/dubrouarthur/Bird-Harness/tree/4466201d22aae1258ff1328bf21f3e05118c1023) adapte le vote sur les décalages et ignore les lignes répétées, les lignes trop fréquentes et les vainqueurs ex æquo. L’ancien calcul reste disponible si le signal est ambigu. Aucun indice n’autorise une écriture. La [notice MIT](https://github.com/dubrouarthur/Bird-Harness/blob/4466201d22aae1258ff1328bf21f3e05118c1023/THIRD_PARTY_NOTICES.md) est incluse.

[Le test de localisation](anchor110.py) prend 200 blocs uniques de sept lignes par projet, hors fichiers de test et dépendances vendues, dans trois révisions initiales du banc. On modifie artificiellement la quatrième ligne sans changer la longueur du bloc. Le succès exige le bon début de bloc en première position. [Résultats](anchor110.csv) pour Go Task 121→200, python-statemachine 129→200, FastAPI 140→200. Total 390→600 sur 600. Ces cas ont six lignes intactes, un contexte très favorable au vote. Le protocole ne mesure ni les insertions ni les éditions réellement choisies par le modèle. La [suite 110](https://huggingface.co/jobs/adubrou/6b282619b24e6835cb5c7dc4) passe 3 516 tests.

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/message.py#L329-L339) conditionne le retour du contexte du modèle à une capacité du fournisseur. [Sa liste](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/utils/model_features.py#L349-L360) ne mentionne pas Qwen. La [fiche Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/7e689cc8aa1658cac9c3186dacd502852f312385/README.md#L123) décrit cependant ce fonctionnement. Sur [un essai synthétique](https://huggingface.co/jobs/adubrou/6b2826c4b24e6835cb5c7e2e), le fournisseur accepte les deux formats testés. À observation égale, le tour suivant mesure 275 jetons en entrée et 188 en sortie sans continuité, contre 707 et 5 avec continuité. La réponse finale est correcte dans les trois appels. Cette opération ajoute du contexte et ne garantit aucune économie. Un [premier essai](https://huggingface.co/jobs/adubrou/6b2826aeb24e6835cb5c7e28) n’avait renvoyé aucun état au premier tour et aucune des trois réponses finales ne correspondait exactement à la réponse attendue. Il ne valide pas la continuité.

[Bird 111](https://github.com/dubrouarthur/Bird-Harness/tree/dfc4e673af6b2fa6427795b2d4f55891f87a3bfc) est une seconde branche issue directement de la 107. Dans l’évaluation isolée, cette expérience explicite ne rattache l’état qu’à une séquence identique, aux appels d’outils correspondants et au même modèle. La mémoire est bornée, locale au transport et effacée à la fin de la session. Le contenu n’entre ni dans les outils ni dans la trajectoire publiée. [3 526 tests logiciels](https://huggingface.co/jobs/adubrou/6b2827861ba84414f287e82d) ont réussi. L’option est désactivée par défaut.

Le premier banc comptait les jetons côté hôte mais ne transmettait pas les totaux à Bird. Cela privait le contrôleur du calcul de densité réelle et de la détection du cache. [Le nouveau transport](wire111.py) limite les champs de mesure aux nombres attendus. Les deux bras emploient ce transport et la même échéance monotone. Le traitement ne change que l’option de continuité. Les essais [témoin](https://huggingface.co/jobs/adubrou/6b282897b24e6835cb5c7f5a) et [avec continuité](https://huggingface.co/jobs/adubrou/6b2828971ba84414f287e8c5) sont exploratoires. Un seul couple sur un cas connu ne permet pas de choisir une version de production.

### Comparaison sur les premiers essais 107 déjà notés

Les essais ofetch et eicrud sont exclus pour toutes les versions et références. Seules les autres tâches avec un verdict pour la 107 entrent ici, selon le [tirage fixé](schedule.csv). Les durées varient, donc le sous-ensemble peut favoriser les tâches courtes. L’échantillon local utilise Pearl Research et les mesures publiques portent sur le modèle FP8 servi par SGLang. Il ne s’agit pas du classement officiel. La [comparaison](compare110.py) utilise 275 lignes du Hub dont les verdicts sont vérifiés sur les onze tâches, une par harnais et par tâche. Les répétitions ne modifient pas ce tableau.

| Harnais | Tâches résolues | Appels | Jetons en entrée | Jetons générés | Jetons générés par appel |
|---|---:|---:|---:|---:|---:|
| openhands-sdk | 5/6 | 619 | 53869856 | 506465 | 818 |
| deepseek-harness | 4/6 | 732 | 124687856 | 959745 | 1311 |
| mini-swe-agent | 4/6 | 511 | 37249852 | 291519 | 570 |
| opencode | 4/6 | 572 | 79680986 | 674072 | 1178 |
| antigravity | 3/6 | 527 | 50150591 | 381980 | 725 |
| bionic | 3/6 | 561 | 54539485 | 423445 | 755 |
| claude-code | 3/6 | 544 | 87704211 | 888724 | 1634 |
| codex | 3/6 | 683 | 59216437 | 349034 | 511 |
| crush | 3/6 | 413 | 42479149 | 384531 | 931 |
| fx | 3/6 | 662 | 84775538 | 531580 | 803 |
| goose | 3/6 | 494 | 36233539 | 413404 | 837 |
| grok-build | 3/6 | 924 | 129285897 | 679308 | 735 |
| openclaw | 3/6 | 518 | 51877935 | 479515 | 926 |
| reasonix | 3/6 | 613 | 71345429 | 627615 | 1024 |
| Bird 107 | 2/6 | 1349 | 102476089 | 564747 | 419 |
| cline | 2/6 | 487 | 40838265 | 383278 | 787 |
| copilot-cli | 2/6 | 462 | 52426792 | 440757 | 954 |
| hermes | 2/6 | 499 | 80463742 | 750164 | 1503 |
| kimi-code | 2/6 | 568 | 70873980 | 459273 | 809 |
| mistral-vibe | 2/6 | 720 | 74019958 | 732542 | 1017 |
| oh-my-pi | 2/6 | 676 | 92791895 | 758398 | 1122 |
| oppi | 2/6 | 526 | 37890187 | 329938 | 627 |
| pi | 2/6 | 481 | 32697426 | 316403 | 658 |
| qwen-code | 2/6 | 539 | 72161262 | 693420 | 1286 |
| zcode | 2/6 | 930 | 141401243 | 947983 | 1019 |
| minimax-code | 1/6 | 269 | 47351709 | 585842 | 2178 |
| Bird 86 | 0/6 | 1585 | 109377695 | 325286 | 205 |

Pour reproduire la comparaison, exécuter `python compare110.py` dans ce répertoire. L’option `--refresh` lit les tables publiques du Hub et vérifie leur empreinte. Pour reproduire la localisation, exécuter `python anchor110.py CHEMIN_107 CHEMIN_110 DOSSIER_DES_DEPOTS` avec les révisions Git indiquées dans le script. Les programmes du corpus ne sont pas exécutés.

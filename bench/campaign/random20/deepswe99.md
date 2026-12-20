# DeepSWE 1.1 · Pourquoi Bird ne marque pas de points

**Bird 86 obtient 0/11 au premier essai.** Sur les mêmes onze tâches, OpenHands SDK obtient 10/11 et DeepSeek Harness 9/11. Bird est 26ᵉ sur 26 dans cette comparaison locale. Le classement du Hub porte sur une population et un protocole différents. Cette étude ne donne aucun rang officiel.

![Appels de Bird, état à la collecte et réussites des harnais publics](delivery99.svg)

## Le tirage n’explique pas l’écart

Le [tirage fixé à l’avance](draw.py) représente 11/108 tâches DeepSWE (10,19 %). Le premier passage de Bird sur ces tâches représente 11/324 tentatives (3,40 %). Le [registre public](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json) contient 25 harnais pour Qwen4-35B-A3B-FP8 en effort élevé.

| Population | Premier essai des 25 harnais | Trois essais des 25 harnais |
|---|---:|---:|
| Onze tâches du tirage | 140/275 · 50,91 % | 437/825 · 52,97 % |
| Ensemble des 108 tâches | 1 365/2 700 · 50,56 % | 4 211/8 100 · 51,99 % |

Sur [les 108 tâches](difficulty99.csv), seule `termenv-preserve-ansi-resets` obtient zéro succès en 75 essais. Elle est absente du tirage. Cela ne démontre pas qu’elle soit impossible. La plus difficile de nos onze pour ces harnais est Bandit (12/75). Sur task-graph-export, ils atteignent 62/75.

En gardant les 75 verdicts de chaque tâche ensemble, les quantiles 2,5 % et 97,5 % de la somme des réussites sur **tous les sous-ensembles de onze tâches** sont 302 et 553 sur 825. Notre valeur de 437 est proche du centre. Le [calcul exact](audit99.py) compte les combinaisons par programmation dynamique, sans tirer de nouveaux exercices en fonction des résultats. Cette fourchette décrit la difficulté des tirages pour les contrôles. Elle ne mesure pas l’incertitude du score de Bird. Les essais répétés comptent séparément, sans retenir seulement le meilleur.

## Trois mécanismes d’échec

Les [reçus des essais](receipts88.json) permettent d’attribuer les 2 976 appels de Bird 86 sur ces onze cas. Un appel correspond à une requête de modèle comptabilisée. Une requête peut contenir plusieurs actions.

| État final | Tâches | Appels | Conséquence |
|---|---:|---:|---|
| Diff vide, répertoire propre | 5 | 1 324 | Aucune modification récupérable à la fin. Les cinq arrêts signalent une absence de progrès. |
| Diff vide, répertoire modifié | 4 | 738 | Des fichiers restent dans le répertoire. Les compteurs historiques ne distinguent pas code utile et fichiers générés. |
| Correctif collecté | 2 | 914 | sqlite-utils réussit 53/60 nouveaux tests et 1 038/1 038 existants. Eicrud atteint 10/14 et 164/168. |
| **Total** | **11** | **2 976** | **0 résolution complète** |

Au total, 2 062 appels sur 2 976 (69,3 %) ont abouti à un diff vide. Cela ne signifie pas que 69,3 % des appels étaient inutiles. Sept des onze arrêts indiquent une absence de progrès. Une relance automatique de la seule collecte ne peut pas retrouver un travail absent du répertoire.

Sur **task-graph-export**, Bird 86 termine après 958 appels, dont 924 commandes, sans diff ni modification restante. Les cinq harnais de notre [analyse d’actions](action-profile.csv) réussissent leur premier essai en 66 à 101 appels, avec une première édition détectée entre les tours 19 et 36. Les compteurs d’actions reposent sur des motifs, ils ne prouvent pas la qualité de chaque action. Dans les 96 trajectoires réussies sur les 165 observées, la médiane de la première édition est le tour 25. Ce constat ne justifie pas un arrêt au 25ᵉ tour.

## Ce que collecte le vérificateur

Les 108 configurations retenues de [DeepSWE](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea) demandent une différence Git binaire du commit de base jusqu’à `HEAD`. [Harbor](https://github.com/harbor-framework/harbor/blob/v0.24.0/src/harbor/trial/single_step.py#L37-L105) sépare l’activité de l’agent et la collecte. Une tâche dispose de 10 800 secondes pour l’agent, 300 pour la collecte et 1 800 pour le vérificateur. Le vérificateur s’exécute dans un autre environnement. Le correctif collecté reste la seule entrée évaluée.

Nous avons reproduit la collecte à l’aide d’un fichier témoin dans des instances éphémères, sans modèle. Les [mesures](probes99.json) et le [programme de reproduction](probe99.py) sont séparés des scores.

| Vérification | Mesure |
|---|---:|
| Dans l’image, identité non privilégiée, écriture sur `.git` impossible et `git rev-parse HEAD` en échec | 11/11 |
| Copie inscriptible avec la racine attendue, état initial propre et commit de départ contrôlé | 11/11 |
| Diff vide avant puis après `git add` | 11/11 |
| Après commit du témoin, correctif présent et empreinte identique à celle du diff après retrait des espaces de bord | 11/11 |
| Branche locale `main` absente au commit de départ | 3/11 |
| Identité Git persistante complète dans la copie | 0/11 |

La sonde utilise une identité éphémère pour ce seul commit et n’écrit sur aucun dépôt distant. La copie exclut des caches de construction inaccessibles sur Boa et FastAPI. Cette sonde de collecte ne prépare pas les chaînes de compilation. L’absence de Cargo dans la sonde brute ne dit rien du lanceur Rust qui prépare l’outil avant l’évaluation. Eicrud, FastAPI et python-statemachine n’exposent pas `main` à la révision attendue. Cela peut désactiver la livraison assistée qui exige une branche vérifiée. Eicrud a tout de même reçu un diff en version 86.

### Un piège lié aux chemins Python

L’agent travaille dans `/tmp/app` alors que certaines installations désignent encore `/app`. La sonde repère l’origine du module avec `find_spec`, sans lancer les tests de notation. Elle désactive les extensions de pytest et les fichiers de configuration du projet pour isoler l’effet du lancement. Un nouvel essai séparé sur FastAPI a reproduit la mesure.

| Projet | Script imbriqué | pytest direct | python3 -m pytest depuis la copie |
|---|---|---|---|
| FastAPI | Original | Original | Copie |
| python-statemachine | Original | Original | Copie |
| sqlite-utils | Introuvable | Introuvable | Copie |
| Bandit | Original | Exécutable absent | Non mesuré |

Les quatre scripts imbriqués trouvent la copie lorsque ses répertoires sont placés en tête de `PYTHONPATH`. Les deux modules Go désignent la copie. Un lien symbolique d’Eicrud désigne encore l’image. **Ces résultats identifient un risque pour les contrôles de l’agent.** Ils ne démontrent ni que les anciens essais ont invoqué ces commandes, ni que le vérificateur a mal noté les correctifs. Les [contrôles de référence](competitors88.md) sont indépendants. Une nouvelle série doit journaliser l’origine des modules et comparer séparément toute modification du lanceur.

## Pourquoi multiplier les actions ne suffit pas

Premiers essais sur Koota, Clack et sqlite-utils. Les [comptages publics et locaux](calls99.csv) ne permettent pas d’assimiler les prix ni les serveurs. Le nombre de jetons de sortie par appel est calculé par division des totaux. Il comprend toute la sortie mesurée par le fournisseur.

| Harnais | Tâches résolues | Appels | Jetons de sortie | Sortie par appel |
|---|---:|---:|---:|---:|
| OpenHands SDK | 3/3 | 389 | 331 142 | 851 |
| DeepSeek Harness | 2/3 | 411 | 511 451 | 1 244 |
| mini-swe-agent | 2/3 | 272 | 180 508 | 664 |
| Claude Code | 1/3 | 306 | 507 049 | 1 657 |
| Bird 96 | 0/3 | 1 084 | 344 660 | 318 |
| Bird 97 | 0/3 | 1 123 | 277 583 | 247 |

Bird 96 génère même un peu plus de jetons de sortie qu’OpenHands, répartis sur 2,79 fois plus d’appels. Sur sqlite-utils, la première demande d’écriture de Bird est passée de l’appel 128 à l’appel 21 entre les versions 96 et 97, avec une baisse de 50 à 24 nouveaux tests réussis sur 60. Une demande d’écriture ne mesure pas exactement la première édition observée dans une trajectoire publique.

| Mesure sur les trois mêmes tâches | Bird 96 | Bird 97 |
|---|---:|---:|
| Diffs non vides | 3/3 | 3/3 |
| Nouveaux tests réussis, à titre diagnostique | 162/180 | 95/180 |
| Tests existants réussis | 1 853/1 853 | 1 827/1 853 |
| Tâches complètement résolues | 0/3 | 0/3 |

La 97 a cassé 26 tests existants sur Clack. Koota a un diff et un répertoire encore modifié. Les résultats par tâche sont dans le [tableau des essais](paired88.md). Ces trois tâches ont servi au développement. Les résultats par assertion ne donnent aucun point supplémentaire au classement.

### Distinguer le harnais du fournisseur

Le [Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/models.json#L2211-L2306) utilise une révision FP8 servie par SGLang. Le contrôleur local demande `Qwen/Qwen4-35B-A3B:pearl-research` avec `reasoning_effort=high`. Le nom du modèle renvoyé est contrôlé à chaque appel. La version exacte des poids et la conservation du contexte à travers les appels ne sont pas attestées.

Une [sonde distincte](route99.py) a envoyé trois petits calculs synthétiques deux fois chacun, en alternant l’ordre des niveaux d’effort. Le [fournisseur a compté](route99.json) 9 225 jetons de raisonnement sur six réponses en mode élevé contre 3 752 en mode faible. Les six paires sont trop peu nombreuses pour en tirer une conclusion de qualité. Le champ `correct` impose une chaîne exactement égale à l’entier attendu, même une réponse correctement formulée en texte libre peut être refusée. Aucune sortie du modèle n’est conservée dans ces mesures. Aucun point DeepSWE ne vient de cette sonde.

Le contrôle supplémentaire exécuté avec mini-swe-agent 2.4.6 sur Koota utilise le même fournisseur que Bird, le même environnement de travail et un adaptateur local. À 16 h 43 UTC le 20 décembre 2026, son compteur avait atteint 940 appels sans verdict. Sa [première tentative publique](controls79.csv) compte 122 appels et échoue. Cette observation provisoire ne mesure ni un taux de réussite ni un effet causal du fournisseur. Elle invite à tester le transport, le modèle et la présentation des outils en plus du cœur de Bird.

Deux différences du contrôleur local méritent un essai séparé. Il conserve les compteurs d’utilisation hors de l’agent et ne lui transmet pas les mesures de jetons nécessaires à l’estimation de la taille des messages. Le délai de 10 800 secondes est appliqué par le lanceur, sans transmission de l’échéance à [l’horloge de livraison](https://github.com/dubrouarthur/Bird-Harness/blob/f4bca7d539e5dad64399cdb52cad5e0309eeab67/birds/canvas/work_evidence.py#L1147-L1187). Cela désactive les rappels tardifs. Sur les trois essais complets de la 97, la durée maximale a été inférieure à 1 515 secondes. Ces rappels ne pouvaient pas encore s’activer. Pour la suite, conserver un bras inchangé et activer séparément la transmission de chaque mesure.

## Correction soumise à l’essai

La [99 expérimentale](https://github.com/dubrouarthur/Bird-Harness/tree/f4bca7d539e5dad64399cdb52cad5e0309eeab67) détecte un cas précis. Si la tâche demandait un commit sur une nouvelle branche et que des changements restent hors du commit déjà observé, Bird peut demander une unique revue finale dans les limites existantes. Cette revue ne prépare et ne valide aucun fichier automatiquement. Les contrôles d’identité, de périmètre, d’annulation et d’historique restent actifs. L’outil de commit assisté reste limité à la révision initiale. La modification ne traite pas à elle seule les cinq répertoires propres sans diff.

Les [15 scénarios Git](https://github.com/dubrouarthur/Bird-Harness/blob/f4bca7d539e5dad64399cdb52cad5e0309eeab67/tests/test_late_changes99.py) et la suite logicielle complète de 3 253 tests ont réussi. L’essai réel sur Koota relève séparément les écritures, les commandes de test détectées, les observations Git et les fichiers encore modifiés. Seul un verdict final est ajouté aux tableaux. Aucune promotion de l’agent sur la base de cette étude.

## Reproduire les chiffres

Depuis le dossier de cette note, exécuter `python -B audit99.py` pour contrôler les données locales. L’option `--refresh` recalcule les 8 100 verdicts publics à partir des 25 fichiers dont les empreintes sont vérifiées. `python -B calls99.py --refresh` réémet les 18 lignes du tableau des appels. `python -B graph99.py` reconstruit le graphique. Ces opérations n’utilisent aucune inférence.

Les deux opérations suivantes engagent des frais sur le compte Hugging Face configuré. `python -B probe99.py --run --slot 15` crée deux instances CPU pour FastAPI. Sans sélection, les onze cas sont rejoués. `python -B route99.py --run` envoie douze requêtes synthétiques. Aucun des deux programmes ne publie de résultats.

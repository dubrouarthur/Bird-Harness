# H124 · Distinguer une suite verte d’un comportement vérifié

[Mesures à jour](../../../README.md#each-candidate-vs-stable-h117) · [Code de H124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) · [Étude des 720 trajectoires](study121.md) · [Données par tentative](receipts89.json)

**Une commande qui passe peut avoir testé le mauvais paquet, ou testé un cas qui passait déjà avant le correctif.** Nous avons reproduit les deux phénomènes indépendamment. H124 est un candidat. H117 reste la version stable. Le [classement publié](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json) ne contient aucune entrée Bird.

## Ce qui change l’interprétation du comparatif

Sur les 396 trajectoires DeepSWE de 12 harnais, on forme des paires de tentatives réussies et ratées de la même tâche et du même harnais. On donne le même poids à chaque groupe ayant les deux verdicts. L’indicateur est un marqueur d’assertion au début des écritures. Il ne prouve ni l’exécution ni la pertinence d’un test.

| Critère d’inclusion | Groupes | Marqueur chez les réussites | Chez les échecs | Écart en donnant le même poids à chaque tâche |
|---|---:|---:|---:|---:|
| Tous les groupes comparables | 82 | 17,07 % | 9,76 % | +6,32 points |
| Harnais avec au moins une édition de fichier de test repérable | 70 | 10,71 % | 8,57 % | +0,90 point |
| Chemin de test édité repérable pour les deux tentatives | 65 | 9,23 % | 9,23 % | −0,98 point |

Les conventions d’outils font varier la détection. Aucun chemin d’édition de test n’est reconnu chez Codex et mini-swe-agent dans ce tirage, alors que des marqueurs textuels sont présents. Ce filtre modifie aussi la population comparée. Il ne démontre pas qu’un test précoce est inutile. À nombre d’appels comparable (rapport ≤ 1,25), 58 groupes donnent 10,22 actions de suite dans les réussites et 10,20 dans les échecs. La fréquence seule discrimine mal les issues.

Exemple sur Bandit, OpenHands SDK, premiers essais 1 et 2. Le premier, 81 appels, lance la première suite repérée au tour 12 avant l’édition au tour 16. Il échoue. Le deuxième, 80 appels, lance la première au tour 33 après l’édition au tour 20. Il réussit. Les deux montrent une récupération sur une même sélection, un résultat positif final détecté, une revue et une demande de commit. Les données décrivent des actions observables. Elles ne permettent pas d’attribuer l’écart à une cause unique.

## Deux défauts et une occasion manquée

### Portée Go

Le modèle et les métadonnées Git étaient simulés, le processus et Go 1.26.12 étaient réels. Un paquet passait, le second échouait. D’autres cas utilisaient un module imbriqué, une seconde suite demandée ou une sélection implicite via les réglages Go.

| Version | Sélection exacte acceptée | Demandes incomplètes acceptées à tort |
|---|---:|---:|
| H122 | 0/1 | 0/11 |
| H123 | 1/1 | 8/11 |
| H124 | 1/1 | 0/11 |

Les essais ont guidé le correctif. Cette matrice de régression ne donne pas une fréquence d’erreur en production. H124 vérifie la fin de la sélection demandée et s’abstient lorsque la portée est ambiguë. La présence d’un fichier de configuration utilisateur Go, même inoffensif, peut empêcher la confirmation supplémentaire. Son contenu reste privé. [Sélections](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/tests/test_go_scope124.py) et [configuration](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/tests/test_go_config124.py).

### Contrôles filtrés et livraison

Sur eicrud, H120 a produit 191 commandes classées comme tests contenant le caractère barre verticale. Le contrôleur a gardé 125 contrôles ouverts dont 105 périmés et s’est arrêté sans correctif livré. La dernière écriture confirmée a eu lieu à l’appel 320 sur 361. Ces compteurs ne désignent pas 191 tests distincts. Le nouveau mécanisme de [revue](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/birds/canvas/work_evidence.py) ne conclut rien à partir d’une sortie filtrée. Quatre contrôles distincts et non conclusifs du même exécuteur sur une révision peuvent déclencher une interrogation Git, une seule fois. Si Git confirme des modifications en attente, Bird demande de relire le diff et de vérifier la sélection pertinente directement. Aucune commande automatique et aucun droit de livraison supplémentaire.

### Une suite plus grande peut rater le même défaut

Sur une fonction synthétique qui doit accepter les valeurs à partir de dix, trois variantes passent de quatre à cinq tests verts. Une ajoute un test redondant sans corriger le seuil. Une corrige le seuil. La troisième accepte aussi neuf. Seule la deuxième passe les deux contrôles indépendants sur dix et neuf. H124 invite à examiner le cas qui doit changer et le voisin qui doit rester stable. Le rappel ne certifie aucune solution. [Tests du contrôleur](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/tests/test_test_progress124.py).

## Les boucles en terminal

Sur un script de 64 alternances entre une lecture substantielle inédite et une commande distincte, H120 et H123 présentent 56 refus en terminal et aucun en mode Git suivi. Les réponses et le transport sont simulés. Le compteur d’inactivité générale peut repartir après une lecture tandis que le compteur de commandes reste bloqué. Cette expérience explique comment les refus peuvent s’accumuler. Elle ne reconstitue pas la trajectoire complète du modèle.

H124 [indexe les lectures effacées](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/tests/test_terminal_index124.py) et [annonce la suspension](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/tests/test_terminal_notice124.py) sans modifier les permissions. Sur un autre script de 36 lectures, le client programmé pour suivre le rappel réalise les mêmes 46 actions en 48 requêtes contre 52. S’il ignore le rappel, les refus demeurent. Le gain sous modèle reste à mesurer.

## Protocole et incidents

Tirage préexistant de 11 tâches DeepSWE 1.1 sur 108 et 9 tâches Terminal-Bench 2.1 sur 87. Qwen4-35B-A3B en effort élevé chez Pearl Research. L’identité avec les poids FP8 du Hub n’est pas attestée. Les prix de l’inférence excluent les locations de machines. Le dépôt affiche les rangs locaux sur les premiers essais ayant obtenu un verdict. Les égalités locales sont arithmétiques. Le Hub utilise trois tentatives et des groupes statistiques.

Trois versions font l’objet d’un diagnostic spécifique sur kgateway, choisi après avoir vu les premiers verdicts. H119 a réussi en 120 appels avec 2/2 nouveaux tests et 214/214 existants. H117 et H120 ont obtenu 0/2 et 214/214. Les tentatives 2 et 3 sont publiées séparément dès notation. Ce cas sélectionné après coup ne mesure pas une progression générale.

Les erreurs de transport 503 et les interruptions du worker sans verdict restent hors des scores. Sur FastAPI, la préparation a échoué avant l’inférence avec une erreur de propriété Git dans le dépôt source. La copie inclut aussi un répertoire de construction local à exclure. Le chemin de préparation qui avait fonctionné pour H117 est repris, avec contrôle d’absence de fichiers suivis dans ce répertoire, du commit de base et de la propreté du dépôt. DeepSWE reste hors ligne avec boucle locale dans les environnements de l’agent et du vérificateur. Terminal-Bench est connecté. Les jobs de remplacement concernent exclusivement des tentatives sans note. Une note de zéro n’est jamais remplacée.

Les cinq lots H124 sont [DeepSWE A](https://huggingface.co/jobs/adubrou/6b286403b24e6835cb5caeeb), [B](https://huggingface.co/jobs/adubrou/6b286404b24e6835cb5caeed), [C](https://huggingface.co/jobs/adubrou/6b2864051ba84414f288119b), [Terminal A](https://huggingface.co/jobs/adubrou/6b2864061ba84414f288119f) et [B](https://huggingface.co/jobs/adubrou/6b286407b24e6835cb5caeef). La lecture des journaux peut exiger une connexion. Les mesures retenues figurent dans les reçus du dépôt.

```sh
export PYTHONPATH=bench:bench/campaign
python -B -m random20.analysis124
python -B -m unittest random20.test_analysis124 random20.test_chart119
python -B bench/campaign/release_check.py
```

## Deux lanceurs, deux verdicts de fin de tâche

La [recette communautaire](../../community/README.md) exécute la CLI dans l’environnement fourni par le superviseur. Le banc interne fournit en plus un préfixe de lancement du processus. Dans [H124](https://github.com/dubrouarthur/Bird-Harness/blob/e44525e166771130e62de7dfcccda4d399b77aaf/birds/standalone.py#L2262-L2278), ce préfixe conditionne des fonctions de suivi du dépôt et de vérification Go.

Sur un dépôt jetable avec un module Go, un modèle simulé, Git et Go réels, la CLI isolée et le lanceur réalisent le commit demandé via le terminal. Les deux arbres finissent propres. La CLI renvoie pourtant 1, faute de confirmation des tests. Le lanceur confirme la même commande et renvoie 0. L’écart survit quand on délaisse l’outil de commit dédié au profit du terminal dans les deux cas. Il faut donc vérifier la route de publication elle-même. La note DeepSWE dépend de son vérificateur indépendant. Un code de sortie différent de Bird ne démontre ni une perte de points ni un gain sur ce banc.

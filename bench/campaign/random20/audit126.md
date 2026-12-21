# Pourquoi une tâche échoue alors que la dernière commande passe

[Résultats à jour](../../../README.md#each-candidate-vs-stable-h117) · [Données de Bird](receipts89.json) · [396 profils publics](verification125.csv) · [H126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) · [H125](https://github.com/dubrouarthur/Bird-Harness/tree/acae4562740dd873c5495d3b3fd5b6361baf70d3)

**Premier constat.** Deux causes demandent des corrections différentes. Sur FastAPI, H124 s’arrête avant toute écriture. Sur Clack, la version livre un commit propre et conserve tous les tests existants mais manque neuf nouvelles assertions. La reprise de la conversation peut aider dans le premier cas. Il faut des tests du comportement dans le second.

## Quatre essais H124, trois mécanismes

Comparaison exploratoire des quatre premiers verdicts DeepSWE 1.1 reçus pour H124, face au premier essai H117 sur ces tâches. Les colonnes de tests indiquent le nombre de nouveaux contrôles réussis, puis le nombre d’anciens contrôles préservés. Seule une solution complète donne un point. Échantillon défini par ordre de réception, sans inférence sur le reste du tirage.

| Tâche | H117 | H124 | Diagnostic H124 |
|---|---|---|---|
| FastAPI | 137/137 · 3 134/3 134 | 0/137 · 3 134/3 134 | Cinq appels, deux actions Git, deux groupes invalides et une erreur de schéma. Aucun octet de correctif. |
| Bandit | 66/69 · 281/282 | 63/69 · 282/282 | Six assertions manquent. Aucune commande refusée. |
| Clack | 38/82 · 643/643 | 73/82 · 643/643 | Gain de 35 assertions. Neuf échecs suffisent à laisser la tâche à zéro. |
| kgateway | 0/2 · 214/214 | 0/2 · 214/214 | Les deux nouveaux contrôles échouent. Les essais suivants de H117 et H119 inversent leur ordre initial. |

Le [suivi des répétitions](paired88.md) sépare les essais suivants de kgateway. Le critère de sélection de cette tâche était son premier succès H119, déjà connu. Les répétitions ne peuvent ni remplacer la première note, ni augmenter le nombre de tâches couvertes.

## Une livraison perdue après 744 appels

Sur Boa, le premier essai H120 effectue 744 appels. Le premier rappel de livraison apparaît au tour 256. La dernière écriture réussie est observée au tour 698. Le collecteur trouve six fichiers modifiés hors index et un fichier non suivi. Le correctif collecté est vide. Le vérificateur conserve 7/7 tests existants mais ne valide aucun des 17 nouveaux tests. Rien ne permet d’affirmer que le travail non livré aurait résolu la tâche.

Sur les 36 essais publics Boa, 19 réussissent en une médiane de 157 appels et un maximum de 216. Dix-huit des 19 ont une action de commit détectable. Ce marqueur ne prouve pas qu’un commit existe. [La boucle de Bird](https://github.com/dubrouarthur/Bird-Harness/blob/65e760b2d16ba9690f69ea2176034367af066861/birds/canvas/work.py#L1610-L1658) consomme son rappel de fin une fois, même si plusieurs écritures le rendent obsolète. [Le compteur d’inactivité](https://github.com/dubrouarthur/Bird-Harness/blob/65e760b2d16ba9690f69ea2176034367af066861/birds/canvas/work.py#L4489-L4500) peut en revanche repartir après une édition. C’est une piste à isoler sans jamais mettre des fichiers dans l’index ni créer un commit à la place du modèle.

## Onze correctifs reçus, quatre tâches résolues

H119 a maintenant un premier verdict sur les 11 tâches DeepSWE 1.1 du tirage. Les 11 correctifs sont non vides et une commande de test est reconnue après la dernière sauvegarde sur chacun des 11 essais. Les sept échecs manquent tous des exigences nouvelles. Quatre échouent aussi sur des tests qui passaient avant modification. **Récupérer les livraisons vides ne changerait aucun de ces sept résultats.**

| Harnais sur ce tirage | Premier essai | Appels du premier essai, cumul sur 11 tâches | Ensemble des trois essais |
|---|---:|---:|---:|
| OpenHands SDK | 10/11 | 1 336 | 23/33 |
| DeepSeek Harness | 9/11 | 1 412 | 24/33 |
| Claude Code | 5/11 | 1 223 | 18/33 |
| Bird H119 | 4/11 | 3 288 | Incomplet |

Bird H119 se place **23ᵉ sur 26** sur ces onze premiers essais face aux 25 témoins du tirage. Il s’agit d’un classement local de résolution sur 10,2 % des tâches DeepSWE. Les 12 harnais de l’étude par actions sont un sous-ensemble des 25 témoins. Le changement de tête entre les deux colonnes de scores illustre pourquoi un premier essai reste insuffisant. Les appels Bird sont ceux du lanceur interne. Le Hub utilise son propre proxy de mesure.

| Échecs H119 | Nouveaux contrôles manquants | Anciens contrôles perdus |
|---|---:|---:|
| Koota | 14 | 0 |
| Bandit | 5 | 5 |
| Clack | 36 | 26 |
| eicrud | 4 | 4 |
| FastAPI | 10 | 0 |
| python-statemachine | 15 | 0 |
| ofetch | 5 | 1 |

### ofetch et les limites du nombre de tests

Sur ofetch, les neuf tentatives publiques des trois témoins du tableau réussissent. Leur médiane est de 59 appels. L’analyse repère entre 8 et 16 actions de test sur chaque trajectoire et au moins une avant la première édition identifiable. Sur l’ensemble des 33 essais par témoin, cette chronologie apparaît 12 fois chez OpenHands, 18 chez DeepSeek et 15 chez Claude Code. Bird H119 présente un marqueur de test avant sa première demande d’écriture sur 1/11 tâches. Les deux détecteurs diffèrent et ne capturent pas toutes les écritures depuis un shell.

| Bird sur ofetch | Appels | Commandes ressemblant à des tests | Nouveaux | Anciens | Octets du correctif |
|---|---:|---:|---:|---:|---:|
| H117 | 158 | 22 | 47/47 | 13/13 | 37 247 |
| H118 | 223 | 48 | 47/47 | 13/13 | 30 613 |
| H119 | 393 | 104 | 42/47 | 12/13 | 41 490 |
| H120 | 287 | 37 | 43/47 | 13/13 | 32 863 |
| H124 | 424 | 149 | 0/47 | 13/13 | 0 |

H120 et H124 montrent déjà une commande de test avant écriture sur ofetch. H117 et H118 réussissent sans ce marqueur. L’ordre ne suffit donc pas à expliquer les écarts. H124 finit sur inactivité avec deux fichiers modifiés et deux non suivis, sans premier rappel de livraison enregistré. H127 n’aurait aucun rappel à renouveler sur cette trace. Les compteurs actuels ne permettent pas d’identifier la condition exacte qui a bloqué la première revue. Le prochain contrôle doit identifier cette condition et distinguer un test qui reproduit la demande d’un test voisin qui protège l’existant.

## H127 · Une revue liée au contenu

Sur Boa, H119 a livré 37 178 octets au terme de 709 appels. Les 17 nouveaux tests et les 7 anciens réussissent. H117 sur Koota présente en revanche le même signal que H120 sur Boa. Après un premier rappel au tour 363, une sauvegarde au tour 488 et 567 appels, le correctif est vide. Ces deux cas motivent une expérience. Les traces ne disent pas si une seconde revue aurait suffi.

[OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/agent.py#L398-L414) peut réexaminer une fin annoncée. Son [critique optionnel](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/critic_mixin.py#L92-L128) vérifie le plafond et le besoin de reprendre avant d’incrémenter le compteur. Rien n’atteste son activation dans le banc du Hub. [DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/agent-loop/src/agent.ts#L394-L400) revérifie l’annulation et les éléments en attente après la notification d’arrêt. Ces deux mécanismes ont inspiré une décision de fin fondée sur l’état courant.

[Bird H127](https://github.com/dubrouarthur/Bird-Harness/blob/8eb8490130894fa6340cdb6d0dc59bb2ce545075/birds/canvas/work.py#L1610-L1665) peut renouveler une seule fois un rappel devenu obsolète, dans le budget de fin existant. Il faut une sauvegarde native confirmée depuis la première revue, un changement de contenu connu ou une création attestée et un contrôle Git récent sur la branche attendue. Le rappel ne lance aucune commande. Le modèle garde la décision de vérifier puis de soumettre les fichiers explicitement autorisés. Aucune mise en production.

Dans les [16 cas de test](https://github.com/dubrouarthur/Bird-Harness/blob/8eb8490130894fa6340cdb6d0dc59bb2ce545075/tests/test_delivery_refresh127.py), Git et les fichiers sont réels. Le modèle est programmé. Deux parcours, réponse normale et arrêt pour inactivité, passent de zéro à deux livraisons sur deux quand le modèle suit le rappel. S’il l’ignore, Bird ne crée aucun commit. Une première version du correctif confondait renouvellement de l’inode et modification du contenu. Réécriture identique, restauration des octets précédents et ajout sans empreinte finale ne consomment plus le rappel. Suite complète H127, 3 658 réussites et 4 tests ignorés. Aucun score de modèle n’est attribué à H127.

### Quand la commande réussit mais change les fichiers

Un test qui écrit un rapport dans le dépôt peut déclarer un succès sur les données qu’il a lues. Il n’a pas pour autant testé la révision obtenue à sa sortie. Dans [H127](https://github.com/dubrouarthur/Bird-Harness/blob/8eb8490130894fa6340cdb6d0dc59bb2ce545075/birds/canvas/work.py#L4296-L4310), au dernier créneau du terminal, un test encore valable peut préserver un créneau pour examiner la livraison. Le créneau reste consommé si le test a changé les fichiers. Le [contrôle de fin](https://github.com/dubrouarthur/Bird-Harness/blob/8eb8490130894fa6340cdb6d0dc59bb2ce545075/birds/canvas/work.py#L1616-L1635) peut alors refuser toute revue avant de consulter Git.

Reproduction avec le contrôleur réel, Git et unittest. Le modèle programmé change de branche, édite le fichier, lance des commandes courtes puis la même commande de test. Il répète ensuite une lecture courte sans apporter d’information nouvelle, jusqu’à une revue ou à l’arrêt. Le rang de la commande est compté depuis la sauvegarde. Le nombre d’appels inclut toute la session.

| Rang du test | Écriture d’un rapport | Test valable sur la révision finale | Revue après inactivité | Appels H127 et H128 |
|---:|---|---|---|---:|
| 7 | Non | Oui | Oui | 20 |
| 7 | Oui | Non | Oui | 20 |
| 8 | Non | Oui | Oui | 21 |
| 8 | Oui | Non | Non | 20 |

[H128](https://github.com/dubrouarthur/Bird-Harness/tree/c7f89f20a2c8bb03ada3585f6772604029e9995c) avertit le modèle à la première observation admissible d’un test réussi qui change la révision, avant les lectures répétitives. Le message indique de distinguer les fichiers générés du correctif utile. La décision finale reste identique si le modèle ignore cet avis. Le signal est vérifié dans la requête reçue par le modèle. Aucune commande, autorisation Git ou réexécution n’est ajoutée. Les traces de banc peuvent désormais indiquer le premier motif de refus au moment d’un arrêt pour inactivité, sans enregistrer le contenu de l’outil. Le motif du quatrième cas est `idle_review_shell`. Deux contre-exemples donnent les motifs distincts `idle_review_budget` et `idle_review_git`. Le septième contrôle supprime le conseil quand il n’est pas autorisé.

Ce mécanisme peut produire le symptôme d’ofetch. Il reste impossible d’attribuer l’échec passé à ce mécanisme sans le compteur qui manquait. [Tests H128](https://github.com/dubrouarthur/Bird-Harness/blob/c7f89f20a2c8bb03ada3585f6772604029e9995c/tests/test_delivery_refresh127.py). Suite complète H128, 3 665 réussites et quatre tests ignorés. Version expérimentale sans score Qwen.

### Faut-il imposer un test avant la première écriture ?

Une édition est repérable dans 391 des 396 trajectoires DeepSWE étudiées. Pour chaque couple tâche et harnais avec des tentatives réussies et ratées, on compare les marqueurs d’action dans les deux groupes. Les moyennes par couple donnent le même poids à chaque couple. La dernière colonne donne d’abord le même poids aux harnais au sein d’une tâche, puis le même poids à chaque tâche.

| Marqueur | Couples | Parmi les réussites | Parmi les échecs | Écart pondéré par tâche |
|---|---:|---:|---:|---:|
| Commande avant la première édition | 80 | 33,1 % | 28,1 % | +1,5 point |
| Même comparaison, appels dans un rapport de 1 à 1,25 | 58 | 34,5 % | 29,3 % | +3,6 points |
| Commande après la dernière édition | 80 | 84,4 % | 76,9 % | +8,0 points |
| Même comparaison, appels dans un rapport de 1 à 1,25 | 58 | 88,8 % | 82,8 % | +6,7 points |

Une commande détectée ne prouve ni le comportement testé ni la validité du résultat. Un arrêt précoce peut empêcher le dernier contrôle. Ces associations ne justifient pas de forcer une exécution à chaque début de session. Le prochain essai doit séparer la reproduction du défaut, le contrôle d’un comportement voisin et la remise du correctif. Les deux versions devront utiliser le même modèle et les mêmes tâches.

## Comment les autres traitent le terminal

- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/terminal/terminal_session.py#L289-L327) dissocie le code de sortie de l’affichage du terminal. Son [détecteur de répétitions](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L157-L190) compare les actions **et** les observations sur une série. Cette règle nous a conduits à tester les fausses détections d’inactivité de Bird.
- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/index.ts#L155-L172) sépare dans son résultat canonique le répertoire, le code de sortie, le signal, le délai, les flux et leurs indicateurs de troncature. [Pi](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/coding-agent/src/core/tools/output-accumulator.ts#L57-L117) garde les octets reçus et peut les reporter dans un fichier. Ces sorties décrivent ce qui est arrivé au terminal. Un filtre appliqué dans la commande elle-même peut déjà avoir écarté le diagnostic.
- [Bird](https://github.com/dubrouarthur/Bird-Harness/blob/acae4562740dd873c5495d3b3fd5b6361baf70d3/birds/standalone.py#L215-L257) active pipefail pour certains tests affichés avec tail. [La preuve du test](https://github.com/dubrouarthur/Bird-Harness/blob/acae4562740dd873c5495d3b3fd5b6361baf70d3/birds/canvas/work_evidence.py#L810-L881) exige davantage. Une commande filtrée terminée avec succès peut donc laisser une vérification ouverte. On conserve cette distinction.

### Les modèles filtrent leurs tests chez presque tous les témoins

Relecture des 396 essais publics Qwen4-35B-A3B en effort élevé, 12 harnais × 11 tâches × 3 tentatives du même [tirage](schedule.csv). Les 396 empreintes correspondent au jeu de données [déjà contrôlé](events121.csv). Seuls des indicateurs d’actions sont conservés. Aucune commande, sortie brute, pensée, solution ou donnée privée ne figure dans les mesures publiées.

Après la dernière édition repérable, 265 essais présentent au moins une commande où le détecteur reconnaît une seule sélection de tests. Parmi eux, 250 comportent un filtre détecté, par exemple tail ou grep. Les filtres apparaissent dans 26/26 des essais retenus pour OpenHands, 26/27 pour DeepSeek Harness, 26/27 pour Claude Code et 12/21 pour Codex.

| Population | Résolutions | Lecture |
|---|---:|---|
| Tous les essais publics de cette étude | 213/396 | Uniquement les 11 tâches retenues |
| Au moins une commande repérable après la dernière édition | 149/265 | Les modifications réalisées depuis un script peuvent échapper au détecteur |
| Avec filtre détecté | 140/250 | Un seul filtre suffit pour entrer dans cette ligne |
| Avec signe positif dans une sortie filtrée | 94/168 | 74 échecs malgré ce signe |
| Même critère sur Bandit | 4/15 | Le marqueur positif ne permet pas de confirmer le respect des exigences |

Le script classe uniquement des formes syntaxiques. Le détecteur direct est strict et ne trouve que cinq essais avec une forme simple directe. Les changements de répertoire, commandes composées et gestionnaires de paquets peuvent masquer une exécution directe. Aucun rapport de causalité ne peut s’en déduire. En donnant le même poids aux 53 groupes harnais–tâche comportant un succès et un échec avec une commande détectée, la fréquence des filtres est de **96,23 % dans chaque bras**. Leur seule présence ne permet donc pas de départager réussite et échec. La [première étude](pairs121.md) utilise un autre filtre d’inclusion, qui écarte les essais avec un autre signal d’échec après la dernière édition.

### Les réserves de Bird et la note du vérificateur

Les quatre premiers essais DeepSWE réussis de H117 sur les dix notés à la date de cette étude avaient encore une réserve interne. Le [lanceur communautaire](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/harbor_ext/agents.py#L2531-L2544) tente de récupérer les traces même après une erreur. Harbor 0.24.0 intercepte NonZeroAgentExitCodeError au cours de l’essai simple et poursuit la vérification. Nous avons exécuté la [règle du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/scoring.py#L303-L351) avec cette exception et quatre entrées synthétiques. Après huit appels, les récompenses 1, 0 et absente donnent respectivement pass, fail et fail. Sans appel, l’exception donne infra. D’autres critères, dont les erreurs fournisseur ou une interruption de la sandbox, ont priorité. Effacer un avertissement de Bird ne répare pas une tâche.

## H125 et H126 en laboratoire

Le modèle était simulé. Ces essais ne sont pas inclus dans les classements. Les modifications restent sur des branches expérimentales.

| Essai | Départ | Candidat | Garde conservée |
|---|---|---|---|
| [CLI sous supervision](https://github.com/dubrouarthur/Bird-Harness/blob/acae4562740dd873c5495d3b3fd5b6361baf70d3/tests/test_metered_cli125.py), vrai dépôt et vrai Go | H124 refuse un test réussi, 7 requêtes | H125 confirme le test et le commit en 5 requêtes | La bibliothèque appelée avec une liste de préfixes vide ne reçoit aucun droit supplémentaire. Aucune identité Git héritée n’est transmise. |
| [Lectures alternées](https://github.com/dubrouarthur/Bird-Harness/blob/acae4562740dd873c5495d3b3fd5b6361baf70d3/tests/test_terminal_read_pairs125.py), 12 vrais fichiers et wc | 8 commandes admises sur 12 | 12/12, 25 requêtes dans les deux bras | Copies, plages qui se chevauchent et séries séparées gardent la même limite. Aucune commande rejetée n’est rejouée. |
| [Lien vers un répertoire](https://github.com/dubrouarthur/Bird-Harness/blob/acae4562740dd873c5495d3b3fd5b6361baf70d3/tests/test_directory_link_revision.py) modifié pendant le test | Le résultat vert reste valable à tort | La révision change et la relance explicite du test échoue | Le calcul ne suit pas le lien pour lire les fichiers externes. |
| [Reprise initiale](https://github.com/dubrouarthur/Bird-Harness/blob/65e760b2d16ba9690f69ea2176034367af066861/tests/test_mixed_start126.py), 30 ordres de réponses | 15 arrêts avant réponse avec la reprise désactivée | 5 arrêts, 10 reprises et 15 réponses inchangées | Le tour supplémentaire n’admet qu’une nouvelle lecture avec un chemin. |
| Même dispositif sur Git et unittest réels | 0/4 livraisons | 4/4 livraisons | Aucun appel refusé n’est exécuté et la branche de départ reste intacte. |

Pour la dernière ligne on retient les quatre séquences du scénario synthétique compatibles avec les compteurs FastAPI, dont deux opérations Git admises et trois rejets en cinq réponses. L’ordre réel et les arguments d’origine n’ont pas été enregistrés. Le modèle programmé sait réaliser la correction s’il peut reprendre. Les scénarios sont construits pour exercer la reprise, ils ne prédisent donc pas sa fréquence de réussite avec Qwen. Le scénario réel demeure noté zéro pour H124. H126 conserve des compteurs de catégories fermées pour les dix premières réponses DeepSWE afin de lever cette ambiguïté à l’avenir. Une catégorie admise à la validation de forme ne prouve pas l’exécution de l’outil.

Suites locales sur les instantanés publiés, H125 avec 3 589 réussites et H126 avec 3 642 réussites, 4 tests ignorés sur chaque version. Les tests de la CLI et du lanceur sont distincts. Les deux contrats conservent leurs propres mécanismes d’attestation. En particulier, la CLI ne fabrique pas une branche de départ absente. La [recette installable](../../community/README.md) reste celle de la version stable H117.

## Interruption du fournisseur

Le 21 décembre 2026 à 00 h 06 UTC, les huit lots encore en cours ont été retrouvés annulés. Le fournisseur d’inférence et le service de création de sandboxes ont renvoyé HTTP 402. Le compte rendu des Jobs ne précise pas la cause de chaque annulation. Aucun verdict n’est reconstitué à partir d’un arrêt, d’une réponse du modèle ou d’un correctif isolé. Le coût affiché pour les essais notés exclut les essais interrompus.

| Version | Premier essai avec verdict sur le tirage prévu | Positions manquantes dans [le tirage](schedule.csv) |
|---|---:|---|
| H117 | 19/20 | 3 |
| H118, DeepSWE uniquement | 10/11 | 4 |
| H119, DeepSWE uniquement | 11/11 | Aucune |
| H120 | 20/20 | Aucune |
| H124 | 14/20 | 3, 4, 10, 11, 16, 17 |
| H126 | 2/20 | Toutes sauf 2 et 13 |

Les seuls verdicts H126 sont deux succès Terminal-Bench, adaptive-rejection-sampler et code-from-image. H117 résout une des deux tâches. Le rapport H126 indique 117 appels au total, 77 de moins que H117 sur ces deux tâches. Le rang ex æquo sur deux exercices ne donne aucune place sur les 195 du Hub. Aucun verdict DeepSWE pour H126. Le suivi conserve ces tentatives dans leur ordre d’origine pour éviter de remplacer un échec par un meilleur résultat ultérieur.

## Contrôle en inférence

Sur la première tâche Terminal-Bench notée pour H126, code-from-image, les deux tests du vérificateur ont réussi en 14 appels. H117 avait réussi 1/2 en 143 appels et H124 0/2 en 124 appels. La trace H126 n’enregistre aucune lecture via project_read, aucun compteur terminal_read_pairs, aucune erreur de lot et aucune reprise initiale. **Cette réussite ne permet pas d’attribuer un gain aux deux mécanismes testés.** Un autre tirage du modèle peut produire un autre résultat.

[H124](audit124.md) et H126 partagent le même tirage préexistant, la même route Qwen/Qwen4-35B-A3B chez Pearl Research en effort élevé, la même fenêtre déclarée et les mêmes vérificateurs par tâche. Les poids FP8 du serveur du Hub ne sont pas attestés sur cette route. Le banc interne utilise le lanceur externe et non la commande CLI. Les gains propres à la CLI ne peuvent donc pas expliquer une variation du banc interne. Le contrôle utilise 11/108 tâches DeepSWE 1.1 avec réseau limité à la boucle locale et 9/87 tâches Terminal-Bench 2.1 avec accès Internet. Les lots H126 sont [DeepSWE A](https://huggingface.co/jobs/adubrou/6b2869d3b24e6835cb5cb33d), [DeepSWE B](https://huggingface.co/jobs/adubrou/6b2869d4b24e6835cb5cb33f) et [Terminal-Bench](https://huggingface.co/jobs/adubrou/6b2869d5b24e6835cb5cb343). L’accès aux journaux peut exiger une connexion. Le tableau principal reprend uniquement les notes reçues. Le prix d’inférence ne comprend pas l’hébergement.

Le même tirage a servi au diagnostic puis à l’amélioration. Il faut confirmer tout gain sur un autre tirage défini avant exécution. Le classement du Hub utilise les 195 tâches et trois essais par tâche. Aucun rang officiel n’est attribué à Bird ici.

### Reproduire les mesures publiques

Depuis la racine de la branche principale, les quatre premières commandes Python sont hors ligne. La dernière recharge les trajectoires publiques et vérifie leur empreinte.

```sh
export PYTHONPATH=bench:bench/campaign
python -B -m random20.timing128
python -B -m random20.delivery127
python -B -m random20.analysis125
python -B -m unittest random20.test_timing128 random20.test_delivery127 random20.test_verification125 random20.test_chart119
python -B -m random20.verification125 | diff -u bench/campaign/random20/verification125.csv -
```

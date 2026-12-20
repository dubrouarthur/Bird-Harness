# DeepSWE 1.1 · pourquoi un correctif peut disparaître

[Résultats du tirage de 20 tâches](scores.md) · [Contrôles de livraison](git-delivery.csv) · [Essais supplémentaires](pilots.csv)

Le vérificateur compare le commit initial au dernier commit. Un fichier modifié uniquement dans le répertoire de travail ne lui parvient pas. Une différence Git vide peut aussi signifier que le modèle n’a jamais produit le changement demandé.

## Le test indépendant de Git

Le 19 décembre 2026, sur les onze images de dépôts du tirage, Bird a essayé de remettre le même petit fichier synthétique dans un répertoire initialement propre. Chaque essai utilise une machine neuve. Ces contrôles ne résolvent aucune tâche et n’utilisent aucun modèle.

| Contrôle | Résultat |
|---|---:|
| Identité Git utilisable au démarrage | 0/11 |
| Fichier ajouté à l’index | 11/11 |
| Commit ordinaire sans identité | 0/11 |
| Commit avec une identité limitée à la commande Git, changement retrouvé | 11/11 |
| Série 49, commande ordinaire passée par la boucle avec un modèle simulé, changement retrouvé | 11/11 |
| Configuration de départ conservée après la série 49 | 11/11 |

La série 49 testait une identité temporaire dans les sous-processus du projet. Elle a été écartée. Un contrôle supplémentaire avec deux dépôts a montré qu’elle pouvait masquer une identité propre à un sous-répertoire. Sur Eicrud, l’agent a détecté 16 révisions mais a laissé les fichiers modifiés sans commit. Un fichier modifié ne constitue pas un correctif livré.

La série 50 limite cette identité à une commande simple de commit demandée dans un environnement isolé, dans le dépôt initial et sans identité existante. Ni les tests, ni les commandes composées, ni les sous-dépôts n’en bénéficient. Le harnais ne choisit aucun fichier et ne lance aucun commit de lui-même. [Les onze nouvelles vérifications](git-isolated50.csv) confirment la remise du fichier synthétique et la conservation de la configuration.

## Où les tentatives se sont arrêtées

Le premier pointage sur 30 essais DeepSWE notés de la série 35 donne 25 différences Git vides et 5 correctifs appliqués. Aucun des cinq ne passe tous les nouveaux contrôles. Aucun ne conserve tous les anciens. Les résultats complets par essai figurent dans [le tableau de vérification](scores.md).

Les [compteurs de la boucle](delivery35.csv) sont disponibles sur 18 des 30 premiers verdicts. Les cases vides indiquent une donnée absente. La collecte a commencé en cours de campagne.

| Observation sur ces 18 essais | Nombre |
|---|---:|
| Commandes exécutées | 1 172 |
| Commandes refusées par le contrôleur | 591 |
| Arrêts pour stagnation | 13 |
| Arrêts après deux réponses successives au mauvais format | 5 |
| Correctifs vides malgré au moins une opération d’écriture comptabilisée | 13 sur 14 vides |

Parmi les quatre correctifs non vides dont on connaît ces compteurs, 240 commandes sur 647 ont été refusées. Ces quatre essais se terminent tous pour stagnation, sans revue finale déclenchée par le harnais. Les compteurs seuls ne disent ni combien de refus étaient nécessaires ni combien de tâches auraient été résolues en les levant. Une opération d’écriture comptabilisée peut aussi avoir échoué.

## Comparaisons avec Qwen4‑35B‑A3B

Les pilotes sont des diagnostics ciblés. Ils n’ajoutent aucun point au tirage, y compris lorsqu’un dépôt est commun. Le [CSV](pilots.csv) réunit les tentatives terminées, y compris les incidents. Les cellules vides désignent une mesure indisponible. Les frais des créneaux interrompus restent comptés. Les temps sont en secondes et les montants d’inférence en dollars américains. Les variantes utilisent l’effort élevé, Pearl Research et les vérificateurs de la série 35. Les essais des séries 46, 47 et 49 comparent Koota (relations), Bandit (directives en Python) et Eicrud (pagination). Les trois tâches font partie de DeepSWE.

| Série | Changement évalué | Limite observée ou question à vérifier |
|---|---|---|
| 40 | Demande de reprise après deux lots invalides | Trois correctifs vides sur Koota. |
| 41 | Reconnaissance de variantes non ambiguës du format des éditions | Le correctif de 184 octets sur Task n’a satisfait aucun des vingt nouveaux contrôles. |
| 42 | Rappels en cas de répétitions | Tests simulés uniquement. |
| 43 | Possibilité de terminer un commit explicitement demandé après examen du diff | Neuf simulations de remise réussies, deux échecs sur Koota. |
| 44 et 45 | Lecture par plage de lignes et reconnaissance des extraits de code nouveaux | Les trois essais Koota de la série 45 échouent. |
| 46 | Nouvelle demande ciblée après deux lots rejetés sans exécution | Sur Koota, 106 appels, modifications non enregistrées et correctif vide. |
| 47 | Un outil de commande, échéance externe et contrôle des répétitions, sans couper les commandes après huit lectures | Sur Koota, 263 appels et correctif vide. Le changement de protocole et celui du compteur sont évalués ensemble. |
| 48 | Alerte de régression si un même test passait avant modification | Vingt exécutions locales réelles avec Node et pytest. Aucun point de classement. |
| 49 | Identité Git temporaire | Abandonnée après un contrôle à deux dépôts. |
| 50 | Identité limitée au commit, appels séquentiels, suivi des nouvelles lectures et des régressions | Pilote séparé sur les trois mêmes tâches. Une alerte de régression reste prioritaire après un commit. |

Sur le créneau 50 de SQLite, la version évaluée en série 35 conserve 375 des 1 038 tests existants et échoue aux 60 nouvelles exigences. Sur une machine neuve sans correction, le même vérificateur conserve les 1 038 tests et échoue aux 60 nouvelles exigences. Réussir un commit ne garantit donc pas la qualité du travail.

## Références de conception

- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/models/utils/actions_toolcall.py#L11-L76) expose un outil de commande. Son [contrôleur](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L96-L116) détecte les erreurs de format successives.
- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/utils.py#L125-L234) normalise des valeurs selon le type attendu. Bird rejette les lots dont une opération reste ambiguë.
- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/2f97f60455605e915b8176d9170cae337bfedcc6/packages/guard/repeat-tool-reminder/src/index.ts#L36-L53) introduit des avertissements pour les appels répétés. Une lecture nouvelle ne se traite pas comme un nouvel essai du même appel.

La prochaine comparaison sur d’autres modèles attend une version stable et une première place démontrée sur un critère comparable de Qwen. L’ordre prévu commence par DeepSeek‑V4.1‑Flash en effort élevé, puis faible, puis GLM‑5.3‑Flash. Les niveaux d’effort sont des configurations distinctes du même modèle.

## Vérification de la version 0.1.6 avec Qwen

Les [neuf essais de livraison](git-release.csv) utilisent trois petits projets Python synthétiques dans des sandboxes distinctes, avec Qwen4‑35B‑A3B en effort élevé chez Pearl Research. Ils portent sur les bornes d’un entier, la déduplication ordonnée et les arrondis monétaires. Le contrôle final exige la branche demandée, une branche principale inchangée, un diff limité au fichier demandé et des vérifications supplémentaires sur une copie du fichier commité. Ces projets ne font pas partie de DeepSWE.

| Version | Projets réussis | Contrôle Git du harnais activé | Appels | Inférence USD |
|---|---:|---:|---:|---:|
| 0.1.5 | 3/3 | 0/3 | 39 | 0,004046 |
| 0.1.6 intermédiaire | 3/3 | 0/3 | 34 | 0,003568 |
| 0.1.6 | 3/3 | 3/3 | 38 | 0,003796 |

Le modèle réussissait ces trois petits projets même sans le contrôle du harnais. La formulation « commit your changes locally » empêchait ce contrôle de s’activer. La correction distingue la demande de commit local d’une interdiction de publier. Les neuf essais ne permettent pas de conclure à un gain général de coût ou de résolution. Une suite qui passait avant une modification et échoue ensuite déclenche aussi une alerte de régression. Le test d’alerte utilise vingt exécutions locales de Node et pytest, distinctes des essais du modèle.

## Nouvelle vérification de la remise Git

Sur 33 verdicts de la série 35, un seul essai a passé le vérificateur de dépôts. Parmi les 26 correctifs vides, certains essais ont pourtant enregistré des opérations d’écriture. Le correcteur compare les commits. Le volume de travail dans une copie locale ne permet donc pas de déduire le score.

Dans la version 0.1.6, le compteur de commandes sans édition pouvait atteindre huit après des inspections distinctes. La revue, la mise à l’index et le commit se disputaient alors les dernières commandes disponibles. Un second défaut arrêtait certaines trajectoires après deux lectures dont le format était refusé.

Nous avons isolé le premier défaut sur des dépôts temporaires avec Git et pytest réels, les actions du modèle étant simulées. Après une édition et six à dix inspections, le scénario demande un test, une revue de l’état et du diff, une mise à l’index puis un commit local du fichier modifié. La 0.1.6 transmet le changement dans **0 cas sur 5**. Les prototypes 51 et 53 le transmettent dans **5 cas sur 5** chacun. Dans les trois versions, le cas témoin avec échec du test ne produit aucun commit. Ces contrôles ne donnent aucun point sur DeepSWE.

La série 53 teste la combinaison de la revue Git, de la reconnaissance des nouvelles observations et d’une reprise limitée à la lecture quand deux appels de lecture sont ambigus. Le modèle doit toujours demander les actions. Une réponse ambiguë ne peut déclencher ni écriture ni commande. Le contrôleur respecte aussi la réduction de la taille de réponse demandée par le harnais lors d’un compactage. Le transport vérifie les doublons et les justificatifs de facturation.

Les six créneaux de diagnostic sont les numéros 3, 4, 7, 10, 12 et 18 du [calendrier](schedule.csv). Le choix inclut les trois tâches des dernières comparaisons, des erreurs de format et la tâche déjà réussie une fois. Ce choix ciblé ne permet aucune extrapolation. Chaque créneau utilise une nouvelle sandbox, le même modèle, le même effort, la même route et les vérificateurs de la série 52. Ni remplacement de résultat noté ni changement du classement. Empreinte SHA-256 des modules testés `46ba76cf67008bd3b758d9e8ee1908a08bf76c88f6f2b978e0dcd310ee3358ef`.

### Incident du 20 décembre et protocole de reprise

Le 19ᵉ reçu du créneau 32 de la série 52 a échoué au contrôle comptable. Le motif exact de cette divergence n’a pas été conservé. La réserve complète de 0,17 USD reste déduite du budget. Le compteur a aussi bloqué les nouvelles requêtes des essais voisins, y compris les six diagnostics de la série 53. Leur [première exécution](pilots.csv) reste visible et hors score. Le motif interne `budget` signale donc ici une interruption préventive. Le compte n’avait pas épuisé ses crédits de campagne.

Après vérification de l’exposition maximale au tarif du fournisseur, le nouveau processus exige que les deux réserves historiques subsistent intégralement. Il vérifie l’empreinte du registre et s’arrête à toute nouvelle dépense inconnue. Les tâches restantes de la série 52 conservent leurs paramètres et les créneaux sans verdict peuvent être remplacés une seule fois, comme prévu. Les six diagnostics de la série 53 sont également repris une seule fois, dans de nouvelles machines. Leur seconde exécution est enregistrée séparément. Aucun résultat de ces diagnostics ne compte pour le classement.

## Où se perd la livraison du code

Pour la série 52, nous avons figé un diagnostic sur les 16 premiers verdicts DeepSWE disponibles. Les créneaux concernés sont 3, 4, 7, 9, 10, 12, 14, 15, 17, 18, 19, 23, 24, 27, 29 et 35. Les essais les plus courts sont surreprésentés dans cet instantané. Le [journal de livraison](delivery52.csv) inclut aussi les verdicts postérieurs.

| Constat | Nombre |
|---|---:|
| Diff entre les deux commits vide | 14/16 |
| Au moins une édition acceptée parmi les diffs vides | 13/14 |
| Dernier état Git encore modifié parmi les diffs vides | 12/14 |
| Arrêt pour absence de progrès parmi les diffs vides | 12/14 |
| Commandes refusées par le compteur d’inactivité dans ces 14 essais | 231/664 |

Un refus ne prouve pas qu’une commande aurait produit un meilleur résultat. Les deux diffs transmis mesurent 7 139 et 37 363 octets. Pour chacun, le dernier état Git était encore modifié. Une commande composée contenant un commit peut échouer après avoir produit ce commit. Seule la comparaison des arbres transmis permet de constater la livraison. Le [vérificateur](checks52.csv) trouve 0/69 nouveaux tests réussis sur Bandit et 73/137 sur FastAPI, avec respectivement 282/282 et 3 133/3 134 tests préservés. Sur la variante 47 à outil unique, Bandit atteignait 68/69 et 281/282. Ces trois verdicts sont des échecs.

Pendant les diagnostics de la série 50, deux fichiers Python partagés sur disque ont été changés puis restaurés après import par les processus. Aucun rechargement n’a été observé. Ces essais restent exploratoires et sont exclus du classement. La série 52 utilise une copie gelée du tag, vérifiée à chaque lancement.

## Candidate 54 · essais de développement distincts du classement

Une correction effectuée par une commande shell pouvait prendre la dernière place disponible et priver le modèle du test demandé ensuite. Dans un dépôt isolé initialement propre, après demande explicite de livraison Git, le contrôleur vérifie une fois en lecture seule si une première modification existe réellement. Aucun commit ni test n’est lancé automatiquement par ce mécanisme.

Sur 13 scénarios Git locaux à actions simulées, les deux tests bloqués après une modification se lancent désormais. L’un réussit et l’autre détecte une régression. Un changement de date ou une réécriture à l’identique ne débloque rien. Les six sorties réelles de Jest et Vitest couvrent succès, échec et tests ignorés. Les nouveaux cas Go et Cargo reposent sur des sorties simulées.

Les [trois petits dépôts de contrôle](git-qa54.csv) ont aussi été testés sur des machines neuves avec Qwen4‑35B‑A3B en effort élevé, même route et même contrôle que pour la 0.1.6. Résultat inchangé de 3/3, avec 37 appels et 0,004750396 USD contre 38 appels et 0,003795620 USD. Aucun gain de résolution démontré. Empreinte SHA-256 des modules de la candidate `049be2ffe0a64d2fe33b0e2e3f3810fe3a0a1b900d417297603d97e8f1a9c0e1`.

## Audit des historiques et de la remise après réparation

La [mesure des arguments manquants](history52.csv) isole les champs obligatoires absents des propositions du modèle quand le diagnostic est disponible. La colonne des compactages compte les réductions légères du contexte. Une même réponse peut présenter plusieurs défauts, le compteur ne décrit que le premier détecté. La présence d’un compactage et d’une erreur dans un essai ne démontre aucun lien causal.

La candidate 55 corrige deux interruptions reproduites sur le chemin du commit. Après une édition exacte et un nouveau test concluant, une deuxième revue du changement peut avoir lieu. Elle ne donne aucun droit de commit supplémentaire. Une première demande de test littérale dans un dépôt isolé peut également atteindre le moteur après les inspections, sans nouveau droit de rejeu. Sur cinq dépôts temporaires avec Git et unittest réels et des actions simulées, la version 54 refuse les deux tests ciblés. La 55 exécute les deux, détecte l’erreur injectée et livre uniquement le cas valide. Les trois contrôles de portée conservent leur résultat.

### Reproduction sans modèle

Depuis le dépôt installé, lancer `python3 -B bench/campaign/random20/schema_probe.py`. Le script compare 36 appels synthétiques initialement valides avec les appels restant visibles après réduction de l’historique. Une paire comprend un appel et son résultat. La version publiée conserve 23 exemples auxquels il manque un argument obligatoire. La candidate résume ces 23 paires complètes dans la vue du modèle. Elle conserve le registre original et n’exécute rien. Les 13 appels restants sont valides. Une paire incomplète ou ambiguë garde le traitement précédent. Le résumé ne certifie jamais qu’un fichier est correct.

| Construction | Exemples invalides après réduction | Reprise sur contexte court | Décision |
|---|---:|---|---|
| 0.1.6 | 23/36 | Référence | Publiée |
| 56 | 0/13 | 3 échecs sur les 3 contrôles de reprise ciblés | Écartée |
| 57 | 0/13 | 3/3 réussis, avec les mêmes tests | Évaluation |

La 56 réduisait le texte transmis au point de retarder la restauration des derniers fichiers et du plan. Elle avait pourtant réussi les [trois petits dépôts avec Qwen](git-qa56.csv), en 43 appels pour 0,006430116 USD. La 57 tient compte de l’historique précédent pour le seuil de reprise tout en gardant la vue réduite pour l’inférence. Un autre correctif consomme chaque identifiant de résultat explicite une seule fois dans les lots mixtes. Les trois ordres de réponses reproduits échouaient auparavant. Sur la 57, 1 527 contrôles du standalone et 2 172 contrôles côté application réussissent. Respectivement 3 et 27 contrôles sont ignorés. Les suites se recouvrent. Aucun de ces compteurs n’entre dans les scores.

### Protocole de diagnostic 57

Même calendrier ciblé que la 53, créneaux 3, 4, 7, 10, 12 et 18. Une tentative neuve par créneau, effort élevé, même fournisseur et mêmes vérificateurs, indépendamment du résultat précédent. Les essais de diagnostic restent en dehors des 60 essais du panel. Le contrôleur vérifie aussi l’empreinte du diff dans la machine source avant comparaison avec les octets reçus. Il ne modifie ni la commande de collecte ni le correcteur. Il relève le nombre de requêtes montrant un argument de modification manquant dans l’historique sans stocker cet historique. Empreinte SHA-256 des modules `f8a4a040b6326ce0b142d9a593ffdab03fa0398327561b34c2527df8e3e38e68`.

[Suivi des six demandes](pilot-comparison.md) · [Contrôles Git avec Qwen sur les trois petits dépôts](git-qa57.csv)

La 57 obtient aussi 3/3 sur les petits dépôts en 43 appels pour 0,005051448 USD. La 0.1.6 avait réussi les trois cas en 38 appels. Ce diagnostic ne démontre aucun avantage sur la version publiée.

### Ce que montrent les interruptions du 20 décembre

Le retour HTTP 429 sur la série 52 a suspendu les appels de plusieurs tâches en parallèle. Le mot `budget` désigne ici la suspension du registre partagé. Les [six reprises 53](retest53.csv) et les trois premiers essais 57 n’ont reçu **aucun verdict**. Les [compteurs d’activité](interrupted.csv) couvrent uniquement ce qui s’est passé avant l’incident.

| Diagnostic interrompu | Appels au modèle | Inférence confirmée en USD | Commandes proposées | Dont répétitions exactes | Exécutions de sed, grep ou cat avec sortie 0 | Lectures natives proposées |
|---|---:|---:|---:|---:|---:|---:|
| 53 · six essais | 3 739 | 1,282246460 | 3 834 | 197 | 2 832 | 171 |
| 57 · trois essais | 290 | 0,087806944 | 295 | 16 | 253 | 2 |

La répétition exacte compare la commande et le répertoire depuis la dernière proposition d’édition native. Un même appel peut proposer plusieurs actions. Une lecture avec code de sortie zéro peut être utile ou redondante. Sur le créneau 4 du pilote 57, on observe 142 sorties de ce type, 155 commandes proposées et aucune édition native acceptée. Il faut tester si des commandes différentes qui affichent les mêmes lignes donnent à tort un signal de progrès. Les durées d’observation diffèrent et ces neuf essais ne permettent pas de comparer les deux versions.

### Diagnostic 58 · comment distinguer une nouvelle lecture d’une répétition

Bird 57 pouvait interpréter deux commandes différentes comme deux avancées alors qu’elles affichaient les mêmes lignes. La 58 compare les lignes effectivement reçues par le lecteur de fichiers et le terminal. Elle conserve temporairement des empreintes bornées par fichier, ligne et contenu. Une modification ou une ligne supplémentaire reste visible. Une lecture autorisée s’exécute avant le contrôle. Le harnais garde la sortie et peut rappeler l’action qui reste à vérifier. Il ne valide aucune tâche et ne lance aucun commit de lui-même.

Dans la vue envoyée au modèle, les séries de lectures anciennes dont les résultats ont déjà été effacés deviennent une courte mention. Les erreurs et les résultats récents restent visibles. Le journal de travail ne change pas.

**Contrôle local avec fournisseur simulé**. Chaque scénario propose 96 lectures indépendamment des réponses du harnais. Le modèle simulé ignore les avertissements. Les octets comptent toutes les requêtes JSON, y compris l’historique répété. Ils ne mesurent ni les jetons facturés ni le temps de calcul. [Neuf comparaisons détaillées](read-probe58.csv).

| Scénario | Appels 57 → 58 | Lectures 57 → 58 | Variation du volume transmis |
|---|---:|---:|---:|
| Lecteur · même appel | 10 → 10 | 7 → 7 | +0,12 % |
| Lecteur · intervalles réduits | 98 → 10 | 96 → 9 | -93,55 % |
| Lecteur · sous-plages connues | 98 → 10 | 96 → 9 | -96,12 % |
| Lecteur · alias du chemin | 98 → 10 | 96 → 9 | -97,29 % |
| Lecteur · nouvelles lignes | 98 → 98 | 96 → 96 | 0 % |
| Terminal · intervalles réduits | 98 → 10 | 96 → 9 | -93,09 % |
| Terminal · une ligne nouvelle à chaque pas | 98 → 98 | 96 → 96 | -24,72 % |
| Terminal · nouvelles lignes | 98 → 98 | 96 → 96 | -24,39 % |
| Terminal · extraits sed et recherches grep recouvrants | 98 → 10 | 96 → 9 | -96,33 % |

Sur cinq scénarios sans ligne nouvelle après la première lecture, le contrôleur signale une stagnation après dix appels. L’arrêt économise des appels mais ne résout aucune tâche de programmation. Sur les trois scénarios qui continuent d’apporter de l’information, les 96 lectures vont au bout. Un appel déjà répété à l’identique avant la modification coûte 130 octets supplémentaires sur l’ensemble du scénario.

**Vérification de l’intégration**. 1 623 tests du standalone réussissent et 3 sont ignorés. Côté application, 2 268 réussissent et 27 sont ignorés. Les suites se recouvrent. Les 34 modules communs ont été régénérés sans divergence. Sept parcours supplémentaires utilisent des dépôts Git temporaires et des actions prédéfinies. Deux livrent le changement attendu, deux détectent le défaut sans commit, les trois témoins conservent les restrictions d’origine. La nouvelle politique de lecture est expérimentale et reste limitée au mode supervisé avec dépôt initialement propre et demande explicite de commit. Elle n’est pas activée sur AskBird.

**Protocole avant essais Qwen**. Vérifier d’abord les trois petits dépôts de contrôle. En cas de réussite, utiliser les six mêmes créneaux 3, 4, 7, 10, 12 et 18 que pour la 57, une fois chacun, route et effort identiques. La vérification du transfert précède la notation. Publier les résultats et incidents séparément du tirage principal. Un gain sur les volumes simulés n’autorise aucune promotion. Empreinte SHA-256 des modules `4353c8d4d3beb99b4a8f0f13909a69b44d7c3f5a43900f9c31429db008324a88`.

## Contrôles Qwen de la série 58

Même route Pearl Research, effort élevé, un passage par petit dépôt Git. Le contrôle demande une livraison sur la branche attendue puis vérifie le code séparément. Les sommes ci-dessous couvrent l’inférence uniquement.

| Version | Dépôts réussis | Appels | Temps cumulé des essais | Coût en USD |
|---|---:|---:|---:|---:|
| [57](git-qa57.csv) | 3/3 | 43 | 102,482 s | 0,005051448 |
| [58](attempts58.csv) | 3/3 | 52 | 114,157 s | 0,006688376 |

Sur ces contrôles, la version 58 coûte 32,4 % de plus à réussite égale. Trois tâches simples ne suffisent pas à mesurer un gain sur DeepSWE. [Résultats des essais sur dépôts réels](pilot-comparison.md).

Un contrôle distinct a reproduit un refus de livraison en fin de parcours. Une modification effectuée par le terminal pouvait être testée avec succès sans entrer dans la liste des fichiers touchés par l’outil d’édition. Dans un prototype hors ligne, le dépôt initialement propre fournit une preuve du fichier suivi modifié. Le modèle doit toujours proposer la commande correspondant à la demande de l’utilisateur. Le test reproduit le refus avant correction. Après correction, 289 tests passent, dont onze nouveaux. Ce prototype utilise des actions simulées. Il ne modifie ni les essais 58 enregistrés ni le service en ligne.

## Série 59 · livrer le changement réellement testé

Les onze dépôts tirés demandent une nouvelle branche et un commit. Les onze commandes de collecte des fiches officielles comparent le commit initial à HEAD. La collecte ne retient donc pas une modification seulement enregistrée dans un fichier ou dans l’index.

### Reproduction à actions identiques

Le [script de contrôle](git_stress.py) remplace uniquement les réponses du modèle par une séquence fixe. Il initialise de vrais dépôts temporaires, lance unittest et mesure le diff Git. Les [28 lignes de résultat](git-stress.csv) couvrent sept cas sur quatre versions. Les commandes d’inspection sont simulées par sept sorties de terminal courtes et distinctes. Le nombre d’octets sert à constater la présence de la même modification, sans noter la qualité d’un programme.

| Version | Branche créée, contrôle immédiat | Branche créée, puis 7 inspections avant contrôle | Test en échec |
|---|---:|---:|---:|
| 0.1.6 · série 52 | 135 octets | 9/13 commandes, 0 octet | aucun commit |
| dev57 | 135 octets | 13/13 commandes, 135 octets | aucun commit |
| dev58 | 135 octets | 13/13 commandes, 135 octets | aucun commit |
| dev59 | 135 octets | 13/13 commandes, 135 octets | aucun commit |

Le cas à sept inspections est résolu depuis la 57. Les quatre versions conservent un avertissement si HEAD reste détachée. Les cas ne demandant aucune branche servent uniquement de témoins. Pour rejouer les sept contrôles d’une version disponible localement, depuis la racine de sa copie de confiance, avec Python 3.12, Git et les dépendances du projet installées, lancer `python -B bench/campaign/random20/git_stress.py`. Les versions expérimentales restent en évaluation.

### Changements propres à la 59

- Après une édition par le terminal, le harnais vérifie les empreintes du contenu et de l’ensemble exact des fichiers suivis. Il recontrôle l’index et la branche avant les étapes exceptionnelles de livraison. Le modèle doit demander chaque commande. Aucun commit automatique. Les vérifications et l’action restent séparées, donc une modification concurrente au dernier instant reste possible.
- Quand un test ciblé vient de réussir mais qu’une suite validée au départ est devenue obsolète, le contrôleur peut accepter la demande explicite de relancer cette suite dans le créneau existant. Sur la 58, il pouvait refuser ce contrôle puis le lancer après avoir déjà refusé la livraison. Les scénarios de réussite et de régression reproduisent ce décalage sur la 58. La 59 traite les deux dans l’ordre et garde le changement hors commit si le contrôle échoue.
- Ce comportement vise les sessions supervisées, sur dépôt propre, avec demande explicite de commit. Les droits et les délais restent inchangés.

Les contrôles du standalone donnent 1 661 réussites et 3 tests ignorés. La suite d’intégration donne 2 306 réussites, 27 tests ignorés et 2 avertissements. Ces suites se recouvrent. Les 34 modules communs régénérés sont identiques. Trois contrôles supplémentaires avec une nouvelle branche, une branche préexistante ou l’absence de branche réussissent. Ces résultats utilisent des propositions simulées.

**Plan avant appels réels**. Empreinte SHA-256 des modules de la candidate `c0a43d4d8a19023c7cde26929a9c421ae2e3550c0a835d9c43bf8e4083187999`. Reprendre les trois dépôts synthétiques puis, si tous passent et que le transfert reste vérifiable, les créneaux de diagnostic 3, 4, 7, 10, 12 et 18, une fois sur la même route Qwen à effort élevé. Mesurer séparément les diffs non vides, les tests nouveaux et existants, les échecs d’application, les verdicts, appels, durées et coûts. Les diagnostics restent exclus du classement. Une livraison supplémentaire ne suffit pas à justifier une mise en production.

### Écarts de protocole connus

Le [barème public](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L325) distingue l’expiration du temps agent et une panne du fournisseur. Après expiration, la récompense décide même si le premier appel n’a pas produit de reçu. Hors exceptions d’infrastructure reconnues, une récompense absente compte comme une défaite. Le contrôleur local de la 52 peut exclure une expiration sans premier reçu ou un vérificateur sans récompense. Aucun de ces cas n’explique les 28 premiers échecs DeepSWE notés de la 52, tous accompagnés d’une récompense nulle. Le refus HTTP 429 et la perte du contrôleur sont suivis séparément. Les comparaisons restent indépendantes du classement officiel.

## Série 52 · bilan des 31 essais de dépôt notés

[Les contrôles](checks52.csv) se joignent aux [compteurs de livraison](delivery52.csv) par le numéro de créneau. Ici, un essai compte pour une réussite s’il satisfait toutes les nouvelles exigences et préserve tous les contrôles existants. Certains tests sont plus nombreux que d’autres. Les additionner pour fabriquer un score de résolution donnerait trop de poids aux grosses suites.

| Étape observée | Nombre | Interprétation |
|---|---:|---|
| Diff vide | 28/31 | Aucun changement de contenu entre le début et HEAD |
| Édition acceptée parmi les diffs vides | 25/28 | Au moins une opération d’édition a été acceptée avant la fin |
| Dernier état Git non propre parmi les diffs vides | 22/28 | Des changements restaient hors du commit lors du contrôle, leur pertinence est inconnue |
| Arrêt pour stagnation | 25/31 | La boucle s’est interrompue avant d’utiliser tout le temps disponible |
| Sortie inexploitable | 6/31 | La boucle n’a pas obtenu de réponse utilisable |
| Livraison non vide | 3/31 | Les trois correctifs ont pu être appliqués, aucun n’a réussi tous les tests |

Sur les trois correctifs reçus, le créneau 7 conserve 282/282 tests mais n’en passe aucun des 69 nouveaux. Le créneau 15 en passe 73/137 et casse 1 test sur 3 134. Le créneau 58 en passe 0/47 et casse 6 tests sur 13. Les 28 différences vides ne fournissent aucune preuve sur la qualité des changements locaux absents. La priorité est donc double. Bird doit livrer le changement testé et vérifier le comportement sur une version finale cohérente.

Dans le code public de DeepSeek Harness, le [compactage des sorties](https://github.com/deepseek-ai/deepseek-harness/blob/2f97f60455605e915b8176d9170cae337bfedcc6/packages/compaction/compaction-tool-result-pruner/src/index.ts#L77-L159) préserve l’ordre des blocs et remplace la partie centrale des longues sorties. Le [contrôle des délais](https://github.com/deepseek-ai/deepseek-harness/blob/2f97f60455605e915b8176d9170cae337bfedcc6/packages/guard/timeout-policy/src/index.ts#L21-L64) distingue l’expiration locale de l’annulation par l’appelant. Ces mécanismes sont vérifiables dans les sources. Leur effet propre sur le rang du harnais reste inconnu.

## Livraison et régression · essais hors ligne 59 à 61

Les propositions d’outils sont simulées. Les commandes Git, les tests Python et la réapplication des changements s’exécutent réellement. Ces variantes portent sur **une même règle de livraison**. Elles ne mesurent ni Qwen ni un taux de réussite DeepSWE.

### Une livraison peut casser une fonction existante

Dans un dépôt synthétique, les frais de port standard doivent passer à zéro dès 5 000 centimes. Le tarif express doit rester à 1 200 centimes. Deux changements proposés passent le test du seuil, mais un seul conserve le tarif express. On réapplique le diff de la branche sur une copie propre, on compare les arbres Git puis on teste séparément les deux tarifs à 6 750 centimes.

| Version | Diff livré après huit inspections proposées | Deux exigences satisfaites | Témoin sans inspection, livré puis accepté |
|---|---:|---:|---:|
| 52 | 0/6 | 0/6 | 2/2 puis 1/2 |
| 58 | 2/6 | 1/6 | 2/2 puis 1/2 |
| 59 | 6/6 | 3/6 | 2/2 puis 1/2 |

Les [24 exécutions](delivery-probe59.csv) couvrent une édition dans le terminal, une édition native, une modification de deux fichiers et le témoin. Elles produisent quatre diffs distincts. Les 14 diffs livrés donnent le même arbre après réapplication. Sept passent le test ciblé et laissent une régression sans alerte.

### Laisser le modèle proposer un test plus large

En version 60, après la réussite d’un test ciblé, le harnais peut accepter une vérification explicite du même module à la limite des inspections. Il maintient les autorisations, le temps disponible et les quotas. Dans la [comparaison avec la 59](module-probe60.csv), le module entier s’exécute deux fois sur deux contre zéro sur deux après huit inspections. Le changement complet passe et le défaut du changement partiel est détecté. Les deux versions livrent une solution valide sur deux. Les quatre propositions sans rapport restent bloquées à cette limite. Quand le modèle omet le test élargi, la régression reste possible.

Sur [neuf parcours de lecture](read-probe60.csv), une modification séparée regroupe les anciennes lectures dont le contenu a déjà été retiré du contexte. Pour 96 lectures natives successives d’un même fichier, le volume cumulé des requêtes passe de 3 267 976 à 2 363 713 octets, soit −27,7 % pour les mêmes 98 appels. Les huit autres parcours sont inchangés. Le volume en octets ne permet pas de déduire le coût en jetons.

### Après l’échec du module

Dans la [comparaison 60 et 61](repair-probe61.csv), le modèle simulé propose les mêmes commandes avec ou sans huit inspections. La 61 suspend les commandes Git simples d’ajout et de commit après l’échec du module tant que les deux tests ne sont pas confirmés sur la nouvelle révision. Ce mécanisme concerne les dépôts supervisés. Il ne couvre pas toutes les syntaxes Git.

| Observation sur 12 séquences par version | 60 | 61 |
|---|---:|---:|
| Commits erronés bloqués | 2/4 | 4/4 |
| Changements corrects, vérifiés et livrés | 4/4 | 4/4 |
| Réparations correctes livrées sans revalidation complète | 4/4 | 0/4 |
| **Livraisons satisfaisant les deux exigences externes** | **8/12** | **4/12** |

La 61 évite deux commits fautifs, mais laisse quatre réparations valides dans le dossier de travail. Les résultats montrent une régression de livraison. La candidate reste écartée. L’étape à vérifier est une reprise de la validation après réparation, avec preuve du résultat avant la livraison.

Les suites du standalone donnent 1 710 tests réussis et 3 ignorés pour la 60, puis 1 737 réussis et 3 ignorés pour la 61. Le nombre de tests varie avec les nouveaux contrôles. Sur la copie de travail AskBird, 2 382 tests réussissent, 27 sont ignorés et deux avertissements subsistent. La régénération retrouve les 34 modules comparés à l’identique. Aucune de ces versions n’est déployée.

| Prototype | SHA-256 des modules |
|---|---|
| 60 | `6514ddb602661ce7d4cc4299ed15bea9e6105382e415cc21d07378d3d92ab7b5` |
| 61 | `a807fae456f421f4b2bdc6d46739ff02ac2a2f0cfffaeb0eca1f6e3eba77cc0a` |

## Branche de départ et attestation de livraison · 62 à 65

**Pourquoi vérifier l’origine de la branche ?** Les onze demandes de dépôt du tirage précisent une nouvelle branche et un commit. Bird reconnaissait les deux consignes dans les onze cas. En revanche, le harnais pouvait valider un changement issu d’une branche différente de celle demandée. Rien ne permet d’attribuer à ce défaut les échecs observés sur le tirage.

Sur la série 52, on mesure un autre problème à plus grande échelle. D’après la [ventilation de l’inférence](scores.md), les 28 diffs vides représentent 3 605 des 4 268 appels DeepSWE notés, soit 1,061503 des 1,220816 USD d’inférence. Ce sont 87,0 % des dépenses d’inférence sur ces essais. Certains changements ont pu rester dans la copie de travail. Ce montant ne mesure pas le coût évitable.

La [matrice de livraison](base-probe65.csv) compare des propositions identiques dans de vrais dépôts jetables. Le modèle est simulé. On vérifie hors du harnais le point de départ, les branches préservées, le diff attendu, le contenu et la propreté de la copie de travail. Le point n’est accordé que si le plan, le résultat Git et le verdict de Bird concordent. Un plan invalide correctement signalé vaut une décision correcte. Il ne s’agit donc pas d’un nombre de tâches résolues.

| Prototype | Identité Git locale | Aucune identité configurée | Décision |
|---|---:|---:|---|
| 60 | 3/13 | 3/13 | Témoin. Sept livraisons non conformes sont attestées à tort dans la première colonne. |
| 62 | 13/13 | 10/13 | Vérifie la référence demandée. Quatre tests de compatibilité échouent. |
| 63 | 13/13 | — | Vérifie la base avant les commandes Git simples du dépôt supervisé. Les quatre échecs de compatibilité subsistent. |
| 64 | 13/13 | 13/13 | Corrige la compatibilité et la vérification de l’identité temporaire après un changement de branche prouvé. |
| 65 | 13/13 | 13/13 | Exige une observation du point de départ exact, même quand le dépôt s’ouvre déjà sur la bonne branche. |

Sans identité configurée, on neutralise la configuration système et on vérifie son absence avant l’essai. Une première passe où l’identité système restait disponible est exclue. La 65 repart de la 60, sans la restriction qui réduisait les livraisons dans la 61.

**Trois contrôles supplémentaires.** Une branche issue d’un descendant non demandé satisfaisait à tort le contrôle d’ascendance. La 64 reconnaît deux cas sur trois sans identité. La 65 reconnaît les trois, avec et sans identité. Les deux autres cas sont une branche divergente et un déplacement de la base après ajout à l’index. Un déplacement après le commit est signalé sans réécriture de l’historique. Les contrôles avant ajout ou commit portent sur les commandes simples à la racine du dépôt supervisé. Ils ne couvrent pas toutes les formulations ni toutes les commandes composées.

Sur les 32 cas de la 65, 12 livraisons sont conformes, 18 commits sont suspendus avant exécution et deux changements externes postérieurs au commit sont signalés. Le [contrôle indépendant à deux commits](two-commits65.csv) réussit ses huit parcours, quatre avec identité configurée et quatre sans identité. Il vérifie la filiation, les deux étapes de test, les identités attendues et la préservation des références.

Les prototypes 64 et 65 passent chacun 1 734 tests du standalone et 2 379 tests sur la copie AskBird. Trois et vingt-sept tests sont respectivement ignorés. Deux avertissements subsistent dans la suite AskBird. Les 34 modules comparés correspondent après régénération. Ces preuves permettent de préparer une évaluation réelle. Aucun de ces prototypes n’a de score de classement.

Empreinte SHA-256 des modules de la 65 dans cette expérience hors ligne · `0c5086aa59e7700c8f462da5100f3f11b2c513e6c48fdc3df9af565e8138ceca`.

## De l’inspection à la livraison · 66 et 67

[Pourquoi les correctifs n’arrivent pas au vérificateur](delivery-comparison.md) · [Lectures](windows67.csv) · [Réactions aux tests](transitions67.csv) · [Réparations](repair67.csv)

Le premier pilote 57 terminé sur un dépôt illustre le problème. Sur Eicrud, la 52 obtient 0/14 nouveaux contrôles en 61 appels et 0,011101452 USD d’inférence. La 57 obtient 0/14 en 717 appels et 0,267460816 USD. Les deux préservent 168/168 contrôles existants. Les refus liés au compteur d’inactivité passent de 15 à zéro, les opérations de réduction du contexte de 3 à 590. Trois modifications natives sont acceptées sur la 57. La copie de travail est modifiée au dernier relevé et le diff entre commits est vide. Ce résultat ne suffit pas à attribuer l’échec à la réduction du contexte ou aux lectures. [Mesures des pilotes](pilot-comparison.md).

### Lectures redondantes

Sur 500 propositions de lecture de sous-plages, les versions 66 et 67 reconnaissent les lignes déjà affichées par deux formes de commande courantes, y compris après numérotation. Les résultats restent visibles. Seule l’estimation des informations nouvelles change. Une commande dont la sortie est ambiguë ne reçoit aucun traitement spécial.

| Cas simulé | 65 | 66 | 67 |
|---|---:|---:|---:|
| Lectures exécutées, lignes numérotées | 499 | 9 | 9 |
| Lectures exécutées, sortie de cat filtrée | 499 | 9 | 9 |
| Générations dans chaque boucle | 502 | 10 | 10 |
| Lectures disjointes, avant puis après une édition | 30/30, 30/30 | 30/30, 30/30 | 30/30, 30/30 |

Chaque boucle répétitive reste inachevée. La réduction des appels simulés ne donne ni victoire, ni estimation de coût réel. Le témoin préserve les 90 lignes utiles dans les deux cas. Deux exercices complémentaires mêlant six inspections, une édition, un test réel puis la livraison Git vérifient que l’agent peut encore changer d’approche.

### Le bon signal au bon moment

Dans les dépôts supervisés où l’utilisateur demande un commit, le modèle reçoit une indication lors d’un changement d’état vérifié. Elle distingue le test en échec, le retest d’une autre révision, la revue et la préparation de la livraison. Le harnais ne crée pas de commit automatiquement.

Sur huit suites d’actions identiques avec Git et unittest, la 66 ne signalait l’échec qu’après la commande suivante, prenait une erreur masquée pour un ajout réussi et répétait deux fois le rappel après un commit. La 67 signale l’échec dès le tour suivant, retire le faux signal d’ajout et ne montre qu’un rappel. Cette précision a un coût. Sur les huit suites, les contrôles de dépôt en lecture seule passent de 46 en 65 à 60 en 66 puis 56 en 67.

### Après un échec et une réparation

On rejoue les mêmes 12 séquences que dans la comparaison 60 et 61. Le contrôleur réapplique chaque diff sur une copie saine et teste le nouveau comportement et l’ancien à une autre valeur. Les propositions du modèle sont simulées. La 67 suspend les commandes simples d’ajout et de commit si un échec de test explicite est confirmé sur les fichiers courants. Une modification ultérieure rend le résultat antérieur obsolète. Un contrôle incomplet reste à signaler.

| Observation | 60 | 61 | 67 |
|---|---:|---:|---:|
| Commits incorrects empêchés | 2/4 | 4/4 | 4/4 |
| Livraisons fonctionnelles après réapplication | 8/12 | 4/12 | 8/12 |
| Parmi elles, contrôles du harnais encore incomplets | 4 | 0 | 4 |

Cette règle couvre des résumés d’échec précis de unittest et pytest, sur des commandes simples à la racine. Elle ne garantit pas le traitement de tous les formats et commandes composées. Aucun droit supplémentaire, aucun test implicite et aucune autorisation de publication à distance. Les 32 contrôles de branche et les huit scénarios à deux commits restent satisfaits pour les deux prototypes.

| Prototype | Tests standalone | Tests sur copie AskBird | Empreinte SHA-256 du paquet Python |
|---|---:|---:|---|
| 66 | 1 810 | 2 455 | `306338cf7c2a653664bb0a2ad7d18be4b5fc996e3f457fe08aa828ab87257b64` |
| 67 | 1 825 | 2 470 | `bf061f591e6548220ef772c43160bf8de6a21dfa72ccd71c854f78f558bee3a1` |

À chaque passage, trois tests sont ignorés côté standalone et 27 côté AskBird, avec deux avertissements côté AskBird. Les 34 modules communs contrôlés après régénération sont identiques. Ces prototypes restent expérimentaux. Les chiffres de cette section ne donnent aucun score Qwen à la 66 ou la 67.

### Extension du tirage

Le [calendrier de 40 tâches](../random40/) préserve les 60 premiers créneaux. Parmi les 20 tâches supplémentaires, 17 sont admissibles, soit 51 créneaux. Le contrôle privé des empreintes porte sur 122 fichiers issus de 111 objets Git distincts. Trois tâches exclues n’ont pas été remplacées. Le total potentiel de 37/195 tâches ne compte pas dans la couverture mesurée.

Le deuxième résultat clos de la 57 concerne sqlite-utils. Le diff transmis, 51 697 octets, passe 0/60 contrôles nouveaux et 1 038/1 038 contrôles existants. La 52 avait transmis un diff vide sur cette tentative. Les 693 appels de la 57 contre 32 en 52 n’ont pas amélioré le verdict. Il faut donc aussi contrôler le comportement du correctif après sa livraison.

La 67 doit commencer par les trois mêmes dépôts synthétiques que la 58, dans l’ordre range, order et money, avec la même route Qwen et les mêmes vérificateurs. Toute évaluation ciblée ultérieure sur les six dépôts garde les créneaux 3, 4, 7, 10, 12 et 18 du calendrier initial. Les essais de mise au point restent hors tirage et ne servent jamais à remplir les verdicts manquants.

## Vérification des comportements et attribution des résumés

[Mesures et limites des prototypes 68 et 69](verification.md). Sur les 18 mêmes scénarios, 8 corrections partielles sont encore livrées. La version 69 retire deux affirmations erronées de réussite quand les tests demandés n’ont pas été lancés. Les 221 occurrences du résumé généré passent du rôle utilisateur au rôle assistant. Cette mesure hors ligne ne modifie aucun verdict du tirage.

## Série 72 · protocole fixé avant inférence

Empreinte du code Python autonome `61eecea3b4f7038897dc2cc623137608327a35a25c9524a040f1932f9a19ccd0`. La [revue du code des autres harnais et les mesures de contrôle](method72.md) précisent les hypothèses, les coûts en contexte et les limites.

1. Refaire en premier les trois contrôles de livraison sur dépôts synthétiques de la série 67. Ils évaluent le circuit de livraison. Chaque contrôle doit réussir avant le pilote.
2. Sur les créneaux 10, 12 et 18 du [calendrier](schedule.csv), rejouer une fois SQLite, Eicrud et ofetch. Cette sélection correspond aux trois verdicts disponibles sur les mêmes dépôts dans les séries 52 et 57. Il s’agit d’un diagnostic sur cas connus. Ne remplacer aucun essai en cas d’incident.
3. Garder la route Pearl Research, Qwen4‑35B‑A3B annoncé FP8, effort élevé, réseau coupé, durée des fiches officielles et vérification indépendante du diff entre la base et HEAD. Consigner budget, erreurs techniques, commandes proposées et retournées, révisions et tests. Ne transmettre au vérificateur ni l’index ni les modifications non commitées.
4. Distinguer les réussites intégrales, les nouvelles exigences satisfaites et les anciens tests préservés. Un correctif qui échoue à un seul contrôle obligatoire compte comme un échec. Suivre aussi les appels, le temps et la dépense. Un incident reste hors score et sa dépense reste visible.
5. Garder les pilotes hors du classement. Aucune promotion automatique. Une comparaison plus large exige le même tirage et trois verdicts par tâche, avec un lot distinct pour confirmer les choix.

## Bird 79 · protocole enregistré avant exécution

Le 20 décembre 2026, arrêt volontaire du pilote 72 au premier ticket sqlite-utils après 1 741 appels sans verdict. Les deux autres tickets prévus du pilote n’ont pas démarré. Les trois contrôles Git synthétiques restent séparés du classement.

**Candidat expérimental** [0.1.7.dev79](https://github.com/dubrouarthur/Bird-Harness/tree/fa3a400a324286d59678741eac8d86bc4fe69eb2) · [Contrôles préalables](sessions79.md) · [Ordre des tentatives](schedule.csv).

- Empreinte du code évalué `c4c324cf32e5721da1adf6955807e6889fe9b19013fdcf228f5e2f7372b80b4d`
- Empreinte du paquet `f4e1978287fc7d8f166436a3a748ab29c092d093ed2f1f39a6295fb5f5282b36`
- Qwen4‑35B‑A3B FP8, effort élevé, Pearl Research. Exécution indépendante. Le Hub utilise une autre infrastructure. Les coûts d’inférence facturés ne sont pas directement comparables aux prix normalisés du Hub.
- Tirage conservé pour mesurer les changements sur les mêmes tâches, déjà utilisées en développement. 9/87 Terminal‑Bench 2.1 et 11/108 DeepSWE 1.1, soit 20/195 (10,26 %). Trois tentatives par tâche. Les 60 cases restent attribuées à l’avance.
- Trois files indépendantes, une exécution active par file. Ordre des cases pour le premier passage `1 2 5 6 8 11 13 16 20`, `3 4 7 9 14 15`, `10 18 12 17 19`. Ajouter 20 puis 40 aux numéros pour les passages suivants. Aucun changement de candidat entre les cases. Un incident suspend la file concernée. L’absence de budget vérifié ou de garantie de fermeture suspend les travaux concernés.
- Les vérificateurs de chaque tâche décident du résultat. DeepSWE reçoit la différence entre commits, vérifiée par empreinte et évaluée dans une machine distincte. Un incident technique reste sans note. Pour chaque tâche complète, moyenne des trois verdicts. Puis moyenne des tâches de chaque banc, enfin moyenne des deux bancs à poids égaux. Résultat final uniquement sur 60 verdicts. Les comparaisons partielles indiquent le dénominateur commun et ne donnent aucun rang officiel.

Le suivi distingue les tâches terminées, les tentatives notées et les dépenses. Les observations intermédiaires ne déterminent pas le choix des tâches suivantes.

# Bird face aux meilleurs harnais Qwen

[720 trajectoires et intervalles](pairs121.md) · [Résultats de Bird](paired88.md) · [Contrôles publics](controls79.csv) · [Reçus d’exécution](receipts89.json)

**Sur dix tâches DeepSWE communes, Bird H117 résout quatre tâches en 2 689 appels. OpenHands SDK en résout neuf en 1 154 appels.** L’écart justifie de mieux choisir ce que Bird vérifie avant de modifier le dépôt. La quantité de tests lancés explique mal à elle seule les écarts de réussite.

## Où se situe Bird

Classement consulté le 20 décembre 2026 à 22 h 38 UTC. Le [Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard) utilise Qwen4-35B-A3B-FP8, effort élevé. Sur 195 tâches et 585 essais notés par harnais, Claude Code a la plus haute moyenne des deux bancs (61,86 %), DeepSeek Harness a le meilleur score DeepSWE (197/324), Codex le meilleur Terminal-Bench (180/261). Pour l’indice 70 % résolution et 30 % coût, mini-swe-agent, goose et Pi sont dans le premier groupe statistique. Les différences numériques au sein d’un groupe ne départagent pas ses membres.

La comparaison locale ci-dessous fige les premiers essais de H117 disponibles au moment de l’étude. Les colonnes de Bird couvrent 10/108 tâches DeepSWE et 8/87 Terminal-Bench. Premier essai des mêmes tâches pour chaque témoin. Les colonnes du Hub portent sur son panel complet. L’inférence de Bird utilise Pearl Research et Qwen4-35B-A3B avec effort élevé. L’identité des poids avec le FP8 du Hub n’est pas établie. La mesure des appels, le matériel et le tarif diffèrent. **Bird n’a aucun rang officiel**. Le [suivi par version](paired88.md) évolue avec les nouveaux verdicts.

| Harnais | DeepSWE local · résolues | Appels | Terminal local · résolues | Appels | Macro Hub | Indice Hub 70/30 |
|---|---:|---:|---:|---:|---:|---:|
| **Bird H117** | **4/10** | **2 689** | **3/8** | **603** | — | — |
| OpenHands SDK | 9/10 | 1 154 | 4/8 | 227 | 61,54 % | 86,32 |
| DeepSeek Harness | 8/10 | 1 249 | 3/8 | 256 | 60,09 % | 79,53 |
| Claude Code | 5/10 | 1 076 | 3/8 | 194 | 61,86 % | 81,07 |
| Codex | 5/10 | 1 067 | 6/8 | 323 | 56,70 % | 76,70 |
| Qwen Code | 6/10 | 970 | 6/8 | 214 | 59,62 % | 81,15 |
| mini-swe-agent | 5/10 | 893 | 4/8 | 301 | 58,30 % | 93,08 |
| goose | 6/10 | 907 | 6/8 | 268 | 58,54 % | 91,37 |
| Pi | 4/10 | 822 | 4/8 | 233 | 53,60 % | 90,66 |

Identifiants dans le [tirage fixé avant ces versions](schedule.csv) — DeepSWE 4, 7, 9, 10, 12, 14, 15, 17, 18, 19 et Terminal 1, 2, 5, 6, 8, 13, 16, 20. Sur ces dix essais DeepSWE, H117 se place au rang local partagé 17/26 face aux 25 témoins. Le coût de 1,4673 USD pour H117 couvre uniquement l’inférence de ces dix essais. Le classement du Hub mesure les coûts via son propre proxy. DeepSWE s’exécute hors ligne chez Bird et Terminal avec réseau. Les anciennes références publiques peuvent inclure des essais en ligne.

## Ce qui différencie les trajectoires

Nous avons examiné les actions de 12 harnais sur les trois tentatives de chacune des 20 tâches. Sur DeepSWE, 82 des 132 couples harnais–tâche ont des résultats différents entre tentatives. Chaque couple a un poids égal. Les chiffres suivants sont des fréquences ou moyennes pondérées par couple.

| Indicateur DeepSWE | Réussite | Échec | Lecture |
|---|---:|---:|---|
| Appels du modèle | 110,7 | 111,9 | Les gagnants en font davantage dans 41 groupes, moins dans 41. |
| Tours avec plusieurs outils | 12,5 % | 12,5 % | Le regroupement seul ne sépare pas les deux résultats. |
| Suite après la dernière écriture détectée | 84,4 % | 76,9 % | Sur les 80 groupes exploitables, une partie de cet écart peut refléter une fin prématurée. |
| Demande de commit après écriture | 90,0 % | 76,9 % | C’est une action observée. Le dépôt final peut quand même être vide. |
| Marqueur de test dans les deux premiers tours d’écriture | 17,07 % | 9,76 % | 16 groupes en faveur des réussites, 7 en sens inverse, 59 égalités. |

**Contrôle de sensibilité.** Si l’on exige à la fois un diff ou un état Git et une tentative de commit après la dernière écriture, il reste 323 essais et 66 groupes mixtes. L’écart sur la suite finale tombe de 7,5 à 1,5 point. L’écart sur le premier marqueur de test passe de 7,32 à 8,33 points. Dans les 82 groupes initiaux, retirer successivement chacun des harnais laisse un écart de +4,6 à +9,7 points. Cela reste une hypothèse exploratoire. La sélection sur les actions finales peut introduire son propre biais. Le marqueur peut aussi correspondre à un exemple recopié ou à une assertion du code applicatif.

**Le témoin le plus utile est le verdict indépendant.** Sur 165 essais de ces 12 harnais où une sortie de test semble positive sans échec détecté après la dernière écriture, le vérificateur de DeepSWE en refuse 73. Cette population est différente des 165 traces étudiées précédemment sur cinq harnais. Les deux ensembles sont identifiables par leurs empreintes. Sur Terminal-Bench, les outils de test classiques sont rares dans ce tirage. Une consigne universelle de relance de suite serait mal ciblée.

## Quatre dossiers à examiner séparément

| Tâche | DeepSeek Harness · trois essais | OpenHands SDK | Bird · vérificateur indépendant | Décision |
|---|---|---|---|---|
| Koota | 3/3, 194, 216 et 172 appels | 2/3 | H117, 567 appels, aucun diff livré. H119, 344 appels, 24/38 nouveaux contrôles, 172/172 existants. | Distinguer une perte de livraison d’une implémentation partielle. Vérifier la révision effectivement remise. |
| Bandit | 1/3 | 1/3 | H117, 66/69 nouveaux et 281/282 existants. H120, 67/69 et 282/282. | Seuls 4 des 16 essais publics à signe local positif final passent. Vérifier aussi un cas voisin dont le comportement doit rester inchangé. |
| Clack | 2/3 | 2/3 | H117, 38/82 nouveaux. H118, 78/82. H119, 46/82 et 26 régressions. H120, 79/82 et 643/643 existants. | Conserver le progrès sur la couverture sans compter une tâche incomplète comme résolue. |
| kgateway | 3/3 | 2/3 | H117 et H118, 0/2 nouveaux et 214/214 existants. | Un dépôt sans régression peut encore manquer la demande. Les 5 témoins qui présentent un marqueur de test précoce échouent ici. |

Le diagnostic exploite uniquement les comptes et les classes d’erreur après notation. Aucun correctif de référence, test caché ou extrait de solution ne sert de consigne au modèle. Une amélioration sur une tâche déjà étudiée devra être validée sur de nouvelles tâches.

## Ce que le code et les essais isolés confirment

Les sources visent les versions exécutées par le Hub. Le [lanceur](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/harbor_ext/agents.py) et les [réglages](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/harness_settings.json) permettent d’écarter des fonctionnalités optionnelles. Pour Claude Code et Grok Build, l’étude se limite aux actions visibles et au lancement. Les tests de contrôleurs ci-dessous ont des réponses de modèle prédéfinies.

### OpenHands SDK 1.62.0 · L’unité de comptage des erreurs

Le [lanceur](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/openhands_run.py#L64-L94) ne configure aucun hook de vérification finale. Les [réglages du SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/settings/model.py#L1603-L1610) et [l’exécuteur](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/parallel_executor.py#L98-L108) prévoient une exécution séquentielle dans ce profil, même si plusieurs outils sont proposés à la fois. Le [détecteur](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L305) relie résultats et appels et regroupe certaines erreurs par réponse. Un test en échec fournit une observation exploitable.

Chez Bird, deux lots de trois lectures dont cinq fichiers absents pouvaient atteindre le seuil d’arrêt juste avant le fichier valide. En déplaçant ce fichier d’une place, le résultat devenait visible. [H121](https://github.com/dubrouarthur/Bird-Harness/blob/39e56baf1facf00ed24cc1bc8dd6c7908198ad65/tests/test_read_batch_stop.py) termine un groupe déjà accepté de lectures indépendantes dans les limites restantes. Les six variantes d’ordre et de mode Git passent, contre quatre avant. Le rejet intégral des lots invalides est conservé.

### DeepSeek Harness 0.2.2-rc.1 · Une écriture interrompue a plusieurs issues

L’[assembleur](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/llm/llm/src/assembler.ts#L135-L149) écarte les appels d’un message coupé. Le [journal de session](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/session/session-checkpoint-policy/src/index.ts#L63-L82) et la [réparation](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/session/src/repair.ts#L105-L196) distinguent un appel proposé, un appel lancé et un résultat confirmé. Sur les fonctions TypeScript isolées avec imports d’identité simulés, une interruption avec un appel terminé, un lancé et un proposé produit deux clôtures, résultat inconnu et appel non démarré. Une seconde réparation n’en produit aucune.

Nous avons provoqué la perte du reçu d’un ajout dans un fichier réel dans un répertoire temporaire, avant ou après écriture, avec ou sans sortie vide intermédiaire, avec ou sans ligne identique préexistante. Une deuxième demande d’ajout était scriptée. H121 donne quatre effets uniques, deux doublons et deux omissions. La [variante expérimentale séparée](https://github.com/dubrouarthur/Bird-Harness/blob/2c537298f5cfa656e16d6aa0f1a20929bb5f412c/tests/test_append_receipt.py) donne huit effets uniques, dont quatre signalés à vérifier. Elle ajoute une interrogation locale par ajout. La mémoire est limitée au tour et à 16 cibles en attente. Les redémarrages et les effets arbitraires du terminal restent hors périmètre.

### Qwen Code 0.25.2 · Vérifier le profil réellement activé

Le [profil du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/harbor_ext/agents.py#L2282-L2307) fixe le plafond de sortie. Cela [désactive une voie de prolongation](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/core/llm-chat.ts#L4834-L4841). Le [planificateur](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/cli/src/nonInteractiveCli.ts#L2073-L2091) regroupe les lectures compatibles. Le [nettoyage des résultats anciens](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/microcompaction/microcompact.ts#L636-L720) protège notamment les erreurs et les appels en attente.

Sonde sur le binaire npm avec transport simulé et réseau bloqué. Une lecture valide, une sans chemin et une valide donnent deux lectures et un diagnostic dans l’ordre. Une écriture coupée est rejetée. Sur une demande explicite de pytest et une affirmation de réussite sans appel, la CLI rend l’affirmation. Le [contrôle de Bird](https://github.com/dubrouarthur/Bird-Harness/blob/0d9c53b8ca40648e802adb2fe405e78b411ef922/birds/standalone.py#L2254-L2266) redemande une fois puis signale l’absence de preuve. Nous conservons ce contrôle. [H121](https://github.com/dubrouarthur/Bird-Harness/blob/39e56baf1facf00ed24cc1bc8dd6c7908198ad65/tests/test_checkpoint121.py) permet, dans un cas restreint hors livraison Git, de récupérer l’état enregistré par une seule lecture après deux propositions refusées. Une réponse toujours coupée après deux prolongations reste accessible et [entraîne un statut incomplet](https://github.com/dubrouarthur/Bird-Harness/blob/39e56baf1facf00ed24cc1bc8dd6c7908198ad65/tests/test_final_text121.py).

### Les trois premiers pour l’indice coût et résolution

| Harnais | Mécanisme vérifié dans le code | Conséquence pour Bird |
|---|---|---|
| mini-swe-agent 2.4.6 | [Sortie abrégée en tête et en fin](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L101-L149) et [erreurs de format consécutives](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L96-L123). | Mesurer le coût d’un diagnostic et distinguer un refus de format d’un véritable échec d’exécution. |
| goose 1.63.0 | [Sortie terminal bornée et fichier complet consultable](https://github.com/aaif-goose/goose/blob/b36eb94b2627949b741a07834646bb6b41717061/crates/goose/src/agents/platform_extensions/developer/shell.rs#L444-L482). La [reprise après sortie vide](https://github.com/aaif-goose/goose/blob/b36eb94b2627949b741a07834646bb6b41717061/crates/oi-kit-agent/src/empty_response.rs#L37-L102) dépend des outils déjà exécutés. | Revenir au diagnostic existant plutôt que réexécuter la commande. |
| Pi 1.2.0 | [Accumulation de la sortie](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/coding-agent/src/core/tools/output-accumulator.ts#L57-L117) et [lecture paginée](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/coding-agent/src/core/tools/read.ts#L168-L198). Le [verrou du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/locks/pi/package-lock.json#L410-L462) associe au CLI un [moteur 1.5.0](https://github.com/earendil-works/pi/blob/f9a26365568127461c47a07a37dcb42c140a3ac5/packages/agent/src/agent-loop.ts#L481-L513) qui neutralise les lots coupés. | Contrôler aussi les dépendances résolues dans l’évaluation. |

Sur 24 journaux synthétiques de 3 000 lignes produits par des sous-processus réels, Bird retrouve les huit diagnostics du début et les huit de fin. Au milieu, trois sur huit apparaissent dans l’aperçu. La [première page proposée par H121](https://github.com/dubrouarthur/Bird-Harness/blob/39e56baf1facf00ed24cc1bc8dd6c7908198ad65/tests/test_diagnostic121.py) en retrouve huit contre quatre auparavant, sans réexécution. Les quatre formats supplémentaires ont été choisis à partir de ces exemples. Ce test contrôle la correction locale.

## Ce qui peut effectivement faire perdre une tâche à Bird

### Plus de contrôles réussis, moins de tâches complètes

Au pointage du 20 décembre à 23 h 10 UTC, sur les **quatre mêmes tâches DeepSWE**, H120 satisfait 189 des 200 nouveaux contrôles, H117 en satisfait 151. H120 récupère aussi un contrôle existant. Pourtant H120 ne résout aucune tâche contre une pour H117 et consomme 231 appels de plus. Clack apporte à lui seul 41 des 38 gains nets. Ce total surpondère les suites longues. Il mesure une progression partielle, sans droit à un point au classement.

Sur [ofetch](https://huggingface.co/jobs/adubrou/6b285716b24e6835cb5ca516), H117 passe 47/47 et H120 43/47, avec 13/13 contrôles existants dans les deux cas. H120 fait 287 appels contre 158. Son dernier marqueur de commande de test simple avec code de sortie zéro survient à l’appel 258, puis une écriture est acceptée à l’appel 276. Il y a encore une commande de test à l’appel 285. Il serait faux d’en déduire qu’il ne teste plus. Chez H117, les marqueurs d’écriture et de succès se suivent dans l’ordre inverse, à 133 puis 135. Ces indicateurs décrivent ce que le collecteur reconnaît. Ils ne donnent ni l’étendue du test ni la cause des quatre échecs. La prochaine mesure doit rattacher chaque contrôle à la version et au comportement effectivement vérifiés.

Sur les sept tâches Terminal-Bench communes au pointage de 23 h 13 UTC, H120 et H117 résolvent les trois mêmes tâches. H120 consomme 800 appels contre 500. Sur les deux échecs partagés fix-ocaml-gc et gcode-to-text, H120 dépense à lui seul 333 appels de plus que H117. Les cinq autres tâches économisent 33 appels au total. [Le tableau actualisé](paired88.md) recalcule chaque intersection. Les comparaisons entre colonnes de tailles différentes ne suffisent pas à recommander une mise en production.

### kgateway est résoluble et les filtres ne suffisent pas à expliquer les échecs

Le [contrôle indépendant](controls112.json) avec le [même vérificateur](https://huggingface.co/jobs/adubrou/6b282c27b24e6835cb5c8224) obtient 0/2 nouveaux et 214/214 existants sans modification, puis 2/2 et 214/214 avec la référence. Cela vérifie le fonctionnement de ce cas. Sur [H120](https://huggingface.co/jobs/adubrou/6b2856ce1ba84414f28808d8), les 235 appels aboutissent à un correctif de 47 309 octets sur huit fichiers et 0/2, 214/214, comme H117 et H118. La dernière écriture acceptée est observée à l’appel 203, le premier commit à 223 et un marqueur de commande simple de test avec sortie zéro à 234. Le dépôt remis est propre. Malgré cette séquence, une assertion a échoué, l’autre échec reste non classé. Rien n’indique ici une panne générale du vérificateur.

H120 demande 43 commandes mentionnant `go test`, dont 34 contenant `|` et 33 ciblées. Sur 28 contrôles suivis, 24 restent ouverts, dont 17 périmés. Une seule commande identique est observée à nouveau après changement de révision. Le compteur des commandes refusées reste nul, comme celui des compactages. Quatre appels d’édition renvoient toutefois une erreur. Un contrôle périmé n’est pas un échec du programme. Sur l’autre tâche Go, H117 réussit les 20 nouveaux contrôles et les 17 existants avec 32 commandes sur 32 contenant `|` et 24 contrôles périmés.

| Tâche Go · 12 harnais × 3 essais | Essais réussis | Propositions mentionnant `go test` | Avec `\|` | Avec `cd` | Forme simple reconnue par le détecteur d’affichage |
|---|---:|---:|---:|---:|---:|
| kgateway | 20/36 | 582 | 543 | 491 | 7 |
| Tâche 19 | 28/36 | 298 | 259 | 242 | 2 |

Sur kgateway, DeepSeek Harness, Claude Code et goose réussissent chacun trois essais sur trois, avec respectivement 64/64, 57/57 et 49/49 propositions contenant `|`. OpenHands en réussit deux avec 58/58. Il s’agit d’un caractère littéral, parfois dans une expression régulière ou un script. Ces comptes incluent les commandes composées. Sur 880 propositions, seules neuf correspondent exactement à la syntaxe simple d’affichage de Bird et aucune aux deux syntaxes directes strictes ciblée et verbeuse. Les [compteurs](go123.csv) sont joints par empreinte à [la table des essais](events121.csv) avec [ces règles](go123.py). Ce rapprochement mesure la portée de trois détecteurs appliqués aux textes bruts des concurrents. Il ne mesure pas toutes les voies de reconnaissance après normalisation dans Bird.

Nous avons reproduit la forme de [lancement Bash de DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/bash-local/src/index.ts#L131-L188) et vérifié la [présentation du résultat](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/render.ts#L52-L65). Sur un test volontairement cassé, `go test -count=1 -v ./... | tail -n 1` affiche FAIL, mais Bash sans `pipefail` renvoie zéro. Le processus de Bird H122 et H123 renvoie 1. Cette reproduction du shell ne préjuge pas de la décision de l’agent complet. Bird doit conserver ce contrôle.

### Un faux négatif reproductible dans Bird

Le masquage de données sensibles retirait une partie de `--- PASS: TestFixture` avant l’analyse du résultat. Sur un module Go local avec de vrais processus, des réponses modèle prédéfinies et des métadonnées Git simulées, H122 garde un contrôle ouvert après un affichage filtré puis une exécution directe de la même suite. H123 le clôt et le nom reste masqué. Avec 34 longueurs de `tail` différentes sur la **même sélection**, puis une exécution directe, les 35 codes de sortie sont nuls dans les deux versions. Le nombre de contrôles en attente passe de 34 à zéro. Ce test de charge est artificiel. Les 34 propositions de kgateway n’ont pas nécessairement la même sélection.

[H123](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/docs/experiment-123.md) lie une [observation à usage unique](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/birds/standalone.py#L956-L992) à l’exécution réelle et au résultat masqué. Seule une suite directe réussie, de portée confirmée et à révision inchangée peut servir de preuve. Un sous-dossier ne satisfait pas une demande visant tout le dépôt. Un filtre ou une sortie écrite par le modèle ne donne pas cette preuve. La livraison Git reste indépendante. [Contre-tests](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/tests/test_go_host_summary.py) et [avertissements](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/tests/test_go_notices123.py). Ces changements sont expérimentaux. La suite locale compte 3 420 tests réussis, quatre ignorés. Aucun score de modèle H123 disponible.

### Deux autres mécanismes à isoler

1. **Révision du dépôt.** [Bird](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/birds/standalone.py#L75-L88) inclut les dates et les identifiants de fichiers dans l’empreinte du projet. Réécrire un rapport ignoré par Git, même à contenu inchangé, peut périmer les contrôles. Avec un rapport externe puis interne, un scénario contrôlé passe de trois à quatre requêtes dans Bird et reste à trois dans Qwen Code, qui dispose aussi d’un [cache par fichier](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/fileReadCache.ts#L299-L327). Cela ne prouve pas que le cache explique l’écart. H123 avertit en cas de changement pendant une couverture Go sans ignorer les fichiers du projet.
2. **Contexte.** Le [seuil précoce](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/birds/canvas/work.py#L1889-L1909) de 12 000 jetons estimés n’est relevé que sous certaines conditions de suivi Git. Sur Terminal-Bench, H120 enregistre 176 réductions de contexte et 48 commandes refusées en 316 appels sur fix-ocaml-gc, puis 116 et 37 en 239 appels sur gcode-to-text. Les deux s’arrêtent pour inactivité. Il faut comparer le maintien des diagnostics récents à budget identique avant d’attribuer l’échec au compactage. Sur sept requêtes simulées relisant les mêmes 120 lignes, [la suppression d’une copie strictement identique](https://github.com/dubrouarthur/Bird-Harness/blob/709415c3f7039dd24018af2498764861cda10fa1/tests/test_equal_reads123.py) réduit les entrées de 35 635 à 22 915 jetons. Elle exige un compteur explicite de cache nul. Le transport des essais H120 omet ce compteur, ce gain de 35,7 % ne s’appliquerait donc pas à ce chemin.

Le prochain essai doit séparer ces effets du [rappel avant écriture de H122](https://github.com/dubrouarthur/Bird-Harness/blob/f60280d9a769ddd62b2e42402854c49a7546a259/docs/experiment-122.md) et de la [récupération H121](https://github.com/dubrouarthur/Bird-Harness/blob/39e56baf1facf00ed24cc1bc8dd6c7908198ad65/docs/experiment-121.md). Comparer d’abord sur les mêmes tâches, même fournisseur, effort, vérificateur et accès réseau, puis sur des tâches inédites. Publier les tâches résolues, régressions, activations, appels et coût, y compris les essais sans activation. Garder DeepSWE hors ligne et Terminal-Bench connecté.

## Reproduction et limites

[Instantané 0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json). Les 50 fichiers de verdicts Qwen à effort élevé ont les mêmes empreintes qu’en 0.1.19. Les 720 verdicts concordent avec les contrôles du tirage et les 165 empreintes précédemment conservées concordent avec les nouvelles. Nous ne redistribuons que les empreintes, compteurs, positions et verdicts.

Une écriture est une proposition détectée par nom d’outil ou syntaxe de commande. Les commandes groupées avec une écriture n’établissent aucun ordre. Une sonde est une suite reconnue ou un exemple exécutable détecté. Le comptage strict des signaux exige une seule signature de suite dans une commande et une sortie rattachable à cet appel. Une sortie contenant des indices de succès et d’échec compte comme négative. Les éditions par script, les messages coupés, les langues et les noms d’outils peuvent fausser ces indicateurs. Les compteurs de suite larges et les marqueurs stricts ne sont donc pas interchangeables.

Depuis la racine du dépôt sous Python 3.12, les deux premières commandes Python sont hors ligne. Les trois dernières vérifient les sources distantes sans inférence.

```sh
export PYTHONPATH=bench:bench/campaign
d=bench/campaign/random20
python -B -m unittest random20.test_study121 random20.test_go123
python -B "$d/study121.py" | diff -u "$d/pairs121.md" -
python -B "$d/events121.py" | diff -u "$d/events121.csv" -
python -B "$d/signals121.py" | diff -u "$d/signals121.csv" -
python -B "$d/go123.py" | diff -u "$d/go123.csv" -
```

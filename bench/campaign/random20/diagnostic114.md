# DeepSWE 1.1 · De la livraison au comportement attendu

Relevé du 20 décembre 2026 avec Qwen4-35B-A3B, effort élevé. **Parmi les huit tâches de l’[audit fixe H107](errors113.md), quatre échouent malgré un correctif livré, car des cas demandés restent sans solution.** Bird en résout 2/8, OpenHands SDK 7/8 et DeepSeek Harness 6/8. Récupérer intégralement les deux livraisons incomplètes donnerait au mieux 4/8 sur ce groupe. Le [tableau actualisé](audit110.md) inclut les autres premiers essais dès qu’ils ont un verdict valide. Les comparaisons restent locales, sans rang officiel.

**Comparabilité limitée.** Le [fichier modèle du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/models.json#L2211) fixe `Qwen/Qwen4-35B-A3B-FP8`, révision `7e689cc8aa1658cac9c3186dacd502852f312385`, sur un serveur SGLang dédié. Nos essais passent par `Qwen/Qwen4-35B-A3B:pearl-research`. Nous contrôlons le nom renvoyé, l’effort élevé et les options de contexte. Les poids exacts et le serveur ne sont pas attestés identiques. Les rangs situent les résultats observés sur ces tâches. Ils ne permettent pas d’isoler l’effet du harnais entre fournisseurs.

## Échecs et observations sur les huit essais fixes de H107

* Modifications hors commit · 1/8
* Diff vide · 1/8
* Nouveaux tests incomplets · 4/8
* Résolu · 2/8

Sur les 4 échecs avec diff propre et tests existants préservés, 3181 tests existants réussissent. 36 nouveaux tests échouent sur 216.

| Verdict public | Trajectoires | Test en première moitié | Test final | Revue finale | Commit final | Appels médians |
|---|---:|---:|---:|---:|---:|---:|
| Réussite | 96 | 67 | 89 | 93 | 85 | 100 |
| Échec | 69 | 53 | 62 | 67 | 55 | 114 |

## Reprises diagnostiques sur eicrud, emplacement 52

| Version | Nouveaux | Existants | Diff en octets | Appels | Inférence USD | Verdict |
|---|---:|---:|---:|---:|---:|---|
| H107 | 0/14 | 168/168 | 0 | 275 | 0.08869 | diff vide |
| H112 | 0/14 | 168/168 | 0 | 469 | 0.18093 | diff vide |
| H113 | 10/14 | 168/168 | 21145 | 158 | 0.04136 | nouveaux tests incomplets |
| H114 | 14/14 | 168/168 | 23680 | 323 | 0.12428 | résolu |

## H114 expérimentale, premiers essais

11/11 verdicts enregistrés sur le tirage de 11/108 tâches. Les essais absents sont sans verdict dans ce relevé. Les reprises 52 sont exclues.

| Tâche | Nouveaux | Existants | Appels | Verdict |
|---|---:|---:|---:|---|
| boa-hierarchical-evaluation-cancellation | 0/17 | 7/7 | 365 | diff vide |
| koota-pair-relation-tracking | 24/38 | 172/172 | 379 | nouveaux tests incomplets |
| bandit-structured-nosec-directives | 67/69 | 282/282 | 339 | nouveaux tests incomplets |
| clack-async-autocomplete-options | 65/82 | 643/643 | 111 | nouveaux tests incomplets |
| sqlite-utils-safe-import-checkpoints | 42/60 | 1038/1038 | 636 | nouveaux tests incomplets |
| eicrud-keyset-pagination-cursor | 14/14 | 168/168 | 310 | résolu |
| kgateway-consistent-hash-policy | 0/2 | 214/214 | 89 | nouveaux tests incomplets |
| fastapi-deprecation-response-headers | 129/137 | 3134/3134 | 148 | nouveaux tests incomplets |
| python-statemachine-state-data-scoping | 45/72 | 1286/1286 | 229 | nouveaux tests incomplets |
| ofetch-per-origin-circuit-breaker | 39/47 | 13/13 | 294 | nouveaux tests incomplets |
| task-task-graph-export | 19/20 | 17/17 | 161 | nouveaux tests incomplets |

H114 résout 1/11. Meilleure référence sur ces mêmes essais 10/11. Rang local 25/26 avec 1 autre(s) harnais à égalité.

## Trois premiers verdicts communs, du 20 décembre

| Tâche | H107 | H114 | Harnais publics ayant réussi au premier essai |
|---|---:|---:|---:|
| Clack | 66/82 | 65/82 | 5/25 |
| FastAPI | 137/137 | 129/137 | 17/25 |
| Export de graphe Go | 20/20 | 19/20 | 21/25 |

Les fractions des deux premières colonnes indiquent les tests de nouveau comportement. Sur ce trio, H107 résout 2/3 et H114 0/3. OpenHands SDK et DeepSeek Harness réussissent chacun 3/3. Les 3 794 tests existants passent dans les deux versions de Bird. L’échantillon contient deux tâches relativement souvent réussies ailleurs. Les correctifs H114 ont été collectés et les trois arbres de travail sont propres. Les 26 messages d’échec sont classés par motif comme des écarts d’assertion. Ce constat est compatible avec des fonctionnalités incomplètes. Il ne révèle pas les entrées fautives.

Les appels diminuent de 672 à 420 et l’inférence de 0,29078 à 0,16252 USD, mais deux points entiers sont perdus. Ne pas promouvoir la variante intégrale sur ce signal. La répétition 39 de H107 sur Go avait déjà manqué un test. Le modèle varie entre générations et le seul comptage des tests ne permet pas de dire si le cas manqué est le même.

Parmi les 48 contrôles internes encore ouverts de H114, 43 se rapportent à un état antérieur des fichiers. Sur Go, 13 des 18 commandes repérées comme `go test` utilisent un filtre `-run`. Les 10 contrôles enregistrés datent tous d’une ancienne révision, même avec quatre sorties directes de statut zéro après écriture. Sur FastAPI, les 15 contrôles sont anciens. Le mécanisme de suivi distingue une commande réussie d’une vérification sur la version finale. Il faut relever au prochain essai si le test lui-même modifie des fichiers, si la sélection diffère ou si une autre édition a rendu le résultat caduc. Une sortie zéro seule ne doit pas effacer l’alerte.

[Reproduction sur trois projets temporaires](artifact115.py) avec le vrai processus pytest. Un test qui ne change rien est confirmé. Si ce même test écrit un rapport dans le projet ou modifie une source, la commande sort toujours avec le code zéro, mais le contrôle reste ouvert. Ce mécanisme évite de certifier un fichier modifié pendant le contrôle. Il ne prouve pas qu’un rapport est la cause des 43 contrôles antérieurs. On ne peut pas ignorer les écritures à l’aveugle.

## Clack, premier verdict H114

Sur le [même premier essai](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad), H107 réussit 66/82 nouveaux tests contre 65/82 pour H114. Les deux passent les 643 tests existants. H114 consomme 111 appels contre 234 et 0,04876 USD contre 0,11574 USD en inférence. La tâche reste en échec. Les 17 messages d’échec du vérificateur ont tous été classés par motif comme des écarts d’assertion. Ce classement ne donne pas les causes précises ni le nombre de défauts distincts.

H114 écrit encore à l’appel 98, inspecte Git à 101, présente un commit à 104 et lance une commande de test à 110. Le collecteur récupère un diff de 40 961 octets et un arbre propre. Deux des quatre fichiers ont un nom associé aux tests. Les 23 contrôles internes encore ouverts, dont 18 sur d’anciennes révisions, ne correspondent pas aux 17 assertions du vérificateur indépendant. Un commit tardif et des fichiers de tests ne suffisent donc pas à établir qu’un comportement est couvert.

## Comment lire les chiffres

- Les [165 trajectoires publiques](action-profile.csv) couvrent 11 tâches, cinq harnais et trois essais par tâche. Les colonnes finales comptent la présence d’une commande de test, d’une inspection Git ou d’un commit détecté au même tour que la dernière édition détectée ou après elle. Un tour regroupe des appels d’outils. Les [motifs](action_profile.py) peuvent manquer une action, ne vérifient ni sa réussite ni l’ordre au sein d’un tour. Ces observations corrélées ne démontrent aucune causalité.
- Une vérification tardive apparaît sur 89/96 réussites et 62/69 échecs. Sur les quatre échecs fonctionnels de Bird, le dernier appel ressemblant à un test est postérieur à la dernière écriture observée. Le contrôle doit donc mesurer aussi **ce que le test vérifie**. Sur les huit essais Bird, le drapeau interne `open_issue` est actif huit fois, réussites comprises. La présence d’une barre verticale touche 331 des 358 commandes détectées comme tests, dont les 88 des deux réussites. Elle peut faire partie d’un argument. Aucun de ces signaux n’est un verdict.
- [H113 sur eicrud](https://huggingface.co/jobs/adubrou/6b283152b24e6835cb5c8666) produit enfin un diff non vide. De H112 à H113, les appels passent de 469 à 158, soit 66 % de moins sur une seule reprise. Quatre nouveaux tests échouent encore. Leurs noms et erreurs exactes n’ont pas été conservés. [H114 sur la reprise](https://huggingface.co/jobs/adubrou/6b2835edb24e6835cb5c8a2a) reste séparée du premier essai. Les montants excluent la machine. Une reprise ne remplace jamais l’échec initial.
- Le [contrôle de l’évaluateur](audit110.md) vérifie que la référence réussit et que le diff vide échoue sur les 11 tâches. Les services sur la boucle locale sont autorisés et Internet est coupé dans la sandbox de l’agent. Les anciennes exécutions publiques peuvent différer. Le premier lancement de FastAPI a rencontré un refus Git sur le propriétaire du répertoire avant tout appel au modèle. Sa reprise travaille sur une copie dont la révision initiale est contrôlée.
- [Code H114 complet](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) · [3 613 tests](https://huggingface.co/jobs/adubrou/6b2834eab24e6835cb5c8938) · [Clack, Python, kgateway, Koota](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad) · [eicrud, Bandit, SQLite, Boa](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f5) · [FastAPI, Go, ofetch](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f7) · [Reprise technique FastAPI](https://huggingface.co/jobs/adubrou/6b283706b24e6835cb5c8ac7). Chaque tâche dispose de son processus. Les verdicts arrivent séparément. Les données agrégées relevées après notation ne sont pas envoyées au modèle.

## Contrôle séparé de l’interface d’évaluation

Le processus hôte de la série H114 compte les jetons et impose l’alarme du banc. En revanche, il transmet à Bird uniquement la réponse et ses appels d’outils. Il omet les quantités de jetons et la valeur de l’échéance. Cela désactive les rappels liés au temps restant et empêche le recalage de la densité de contexte au fil des réponses. Le coût affiché par le compteur hôte reste disponible. On ne peut pas attribuer les échecs à ce défaut sans mesurer la différence.

Deux essais distincts sur eicrud, emplacement 32, gardent H114, la tâche, les options du modèle, l’alarme et le réseau identiques. Le [témoin](https://huggingface.co/jobs/adubrou/6b283971b24e6835cb5c8c6f) conserve l’ancienne interface. L’[autre essai](https://huggingface.co/jobs/adubrou/6b2839721ba84414f287f3a3) reçoit les compteurs d’usage et l’échéance monotone via [wire115.py](wire115.py). Aucune solution, sortie du vérificateur ou information de coût n’est transmise au modèle. Ce test des deux changements ensemble reste hors classement. Il ne permet pas de séparer leurs effets ou d’écarter la variabilité du modèle.

## Ce qui change

La [CLI 0.1.8](https://github.com/dubrouarthur/Bird-Harness/tree/88ce3ada58d69c83f445a581128355244291ddf3) reprend sur la base de production les corrections de remontée des échecs de tests avec `tail`, de rapprochement avec une relance directe et de détection des lectures répétées sans progression. Un rappel cible le contrôle en échec, incomplet ou obsolète. Il n’autorise aucune commande supplémentaire et n’effectue aucun commit automatique. [Vérification de la CLI et de l’installation](https://huggingface.co/jobs/adubrou/6b2834f0b24e6835cb5c893a) · 3 086 tests. Les mesures de la branche expérimentale complète ne sont pas des scores de la CLI.

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/prompts/sections/static.py#L246-L264) demande de reproduire un défaut, d’emprunter le vrai chemin de code et de tester les limites. [Notre audit](errors113.md) compare aussi les statuts de processus de deux autres terminaux. L’expérience suivante distingue une suite qui passait déjà d’une preuve du changement demandé. Une commande et un nombre de tests identiques ne garantissent pas des assertions identiques. Il faut vérifier un exemple qui distingue les deux versions, puis une limite ou un cas négatif avec un résultat attendu observable.

## H115, protocole de validation

[Branche expérimentale](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) · [3 661 tests réussis](https://huggingface.co/jobs/adubrou/6b283a04b24e6835cb5c8ce1). Les compteurs de tests déjà réussis avant l’édition couvrent désormais les rapports complets de Go, Cargo, Jest, Vitest et npm avec Node. Les 48 cas ciblés passent contre 35 avec H114. La comparaison exige des rapports compatibles et une même sélection. Elle donne un indice au modèle, sans confirmer automatiquement le changement. Les sorties partielles restent exclues.

Les essais ciblés [Clack et Go](https://huggingface.co/jobs/adubrou/6b283b11b24e6835cb5c8dc7) et [FastAPI](https://huggingface.co/jobs/adubrou/6b283b12b24e6835cb5c8dc9) conservent le transport de H114 pour éviter de modifier simultanément le harnais et son interface. Ils comptent aussi les changements de révision durant une commande apparentée à un test, les nouvelles sélections après écriture et les répétitions à sélection identique. Ces tâches ont été choisies après observation des échecs. Elles servent au développement et ne suffisent pas à démontrer un gain sur le banc. La version stable reste distincte.

Depuis ce dossier, exécuter `python -B causes114.py` pour recalculer les tableaux à partir des [verdicts locaux](receipts89.json), du tirage et des actions publiques. `python -B -m unittest test_causes114` contrôle également les correspondances entre les tâches, les essais et les verdicts.

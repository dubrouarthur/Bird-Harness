# H132 et H133 · Pourquoi Bird peut passer à côté d’un test

[Classement local](../../../README.md#each-candidate-vs-stable-h117) · [Essais par tâche](audit126.md) · [396 profils d’actions](sequence132.csv) · [Recalcul](analysis132.py)

**Verdict du 21 décembre 2026.** Nous avons corrigé un plantage du décodeur et reproduit une régression invisible à cause du compteur d’inactivité. Ces deux changements ont passé les tests locaux. Sur les sept échecs DeepSWE H119, aucune exécution refusée n’est comptabilisée. Ce deuxième mécanisme ne suffit donc pas à expliquer le classement. H132 et H133 n’ont encore aucun résultat Qwen. La version stable reste H117.

## Où les appels sont dépensés

Première tentative sur chacune des onze tâches DeepSWE 1.1 du [tirage initial](schedule.csv), soit 10,19 % des tâches et 3,40 % des 324 essais du banc. Bird H119 se place 23ᵉ sur 26 sur ce sous-ensemble. Les six lignes ci-dessous illustrent la comparaison avec les [25 témoins](public110.csv). Qwen4-35B-A3B en effort élevé, mesures internes Pearl Research pour Bird, mesures du Hub sur son service FP8 pour les autres. Le fournisseur, le comptage, les versions des poids et certaines conditions réseau diffèrent. Aucune place officielle pour Bird.

| Harnais | Résolues | Appels | Jetons d’entrée cumulés | Jetons produits | Production par appel |
|---|---:|---:|---:|---:|---:|
| OpenHands SDK | 10/11 | 1 336 | 128 888 801 | 1 159 016 | 868 |
| DeepSeek Harness | 9/11 | 1 412 | 237 929 580 | 1 650 912 | 1 169 |
| Codex | 6/11 | 1 172 | 102 538 253 | 725 867 | 619 |
| Claude Code | 5/11 | 1 223 | 202 417 140 | 1 682 644 | 1 376 |
| mini-swe-agent | 5/11 | 999 | 75 163 509 | 583 512 | 584 |
| **Bird H119** | **4/11** | **3 288** | **324 963 751** | **1 128 031** | **343** |

Bird et OpenHands génèrent des volumes voisins. Bird effectue 2,46 fois plus d’appels et traite 2,52 fois plus de jetons d’entrée au total. Ces comptes incluent le contexte répété. Allonger chaque réponse ne garantit aucun gain. Les prochains essais devraient compter combien d’observations utiles conduisent à un changement vérifié, ainsi que le nombre d’appels et le coût.

Les [reçus H119](receipts89.json) distinguent plusieurs sources de perte. Sur les sept échecs, 1 465 exécutions, zéro refus recensé dans `runs_refused`, 15 lots mixtes rejetés au décodage et 20 erreurs d’édition. Le compteur d’exécutions refusées ne couvre donc pas toutes les erreurs. Sur les quatre réussites, 1 125 exécutions, quatre refus concentrés sur une tâche, onze lots mixtes rejetés et six erreurs d’édition. Tous les échecs livrent un correctif non vide, tous manquent des exigences et quatre cassent aussi des contrôles existants.

Le marqueur d’une commande de test simple avec sortie zéro après la dernière sauvegarde apparaît sur 4/4 réussites et 2/7 échecs H119. Ce signal n’est ni une attestation du périmètre ni une preuve de conformité. Sur H118 il apparaît sur 0/4 réussites et 1/6 échecs. Un tel raccourci ne doit jamais décider de la réussite.

## Ce que les autres font entre deux modifications

Nous avons relu les 396 fichiers publics des 12 harnais × 11 tâches × 3 essais et vérifié les empreintes des [mêmes trajectoires](events121.csv). [Le programme](sequence132.py) mesure les commandes distinctes après une édition détectée, jusqu’au premier tour comportant une nouvelle édition ou un commit. Il ignore l’ordre interne d’un groupe d’outils et exclut le tour de clôture. Il distingue la plus longue séquence de la dernière. Le compteur porte sur des chaînes de commandes. Un script peut regrouper plusieurs opérations ou masquer une modification. Une tentative de commit peut échouer.

| Trajectoires réussies | Avec édition et commit ultérieur détectés | Au moins huit commandes distinctes dans une séquence | Dans la dernière séquence | Revue après une commande de test dans la dernière séquence |
|---|---:|---:|---:|---:|
| OpenHands SDK | 17/23 | 9/17 | 2/17 | 13/17 |
| DeepSeek Harness | 23/24 | 16/23 | 6/23 | 15/23 |
| Claude Code | 17/18 | 14/17 | 8/17 | 15/17 |
| Qwen Code | 13/18 | 6/13 | 2/13 | 9/13 |
| Codex | 15/15 | 12/15 | 1/15 | 9/15 |
| Tous les témoins | 190/213 | 121/190 | 38/190 | 118/190 |

Sur les 134 échecs avec les mêmes bornes, 91 ont également une longue séquence. En comparant chaque réussite à un échec du même harnais sur la même tâche, avec un rapport des nombres d’appels au plus égal à 1,25, 47 groupes restent comparables. La fréquence moyenne par groupe de ces longues séquences est exactement de 70,21 % de chaque côté. Le seuil de huit chez Bird porte sur l’inactivité accumulée. Huit commandes publiques ne signifient donc ni huit unités d’inactivité chez Bird ni une cause de réussite.

Le [détecteur OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L157-L190) compare les couples action et observation et [détecte aussi les alternances](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L412-L448). Chez Bird, [le traitement de la sortie](https://github.com/dubrouarthur/Bird-Harness/blob/82dc36ec7efa1a55ecdce53c928a540cc51e8654/birds/canvas/work_evidence.py#L1964-L1988) déduplique les résumés et normalise les nombres. Deux modules différents peuvent donner le même résumé. Le test suivant isole ce cas.

## H133 vérifie douze modules distincts

Le [scénario](https://github.com/dubrouarthur/Bird-Harness/blob/280c5c63e2ea48079975bfd2fd32dc4c03a80472/tests/test_module_progress133.py) emploie Git, un vrai processus Python et des appels d’outils programmés. Bird crée une branche de travail, corrige une valeur et reçoit douze demandes de test séparées. Git vérifie la branche initiale. Aucune soumission automatique. La variante négative contient une assertion défaillante dans le dernier module.

| Scénario | H132 | H133 |
|---|---|---|
| Douze modules corrects | 9 modules suivis, 3 commandes refusées, 19 appels | 12 suivis, 0 refus, 19 appels |
| Dernier module en échec | 9 suivis, 3 refus, échec manqué, 19 appels | 12 suivis, 0 refus, échec détecté et ouvert, 18 appels |
| Même module répété | 1 suivi, 10 refus, 18 appels | 1 suivi, 10 refus, 18 appels |

Les appels incluent la clôture programmée. Les refus incluent les autres contrôles demandés, dont Git. Dans la variante négative, « échec manqué » signifie que le test défaillant n’a pas été exécuté. Aucune remise complète n’est revendiquée.

[Le changement H133](https://github.com/dubrouarthur/Bird-Harness/compare/82dc36ec7efa1a55ecdce53c928a540cc51e8654...280c5c63e2ea48079975bfd2fd32dc4c03a80472) reconnaît un nouveau fichier de test après une commande réellement autorisée, terminée et vérifiée sur la révision actuelle. Un premier module établit la référence. Un nouveau module éligible ne consomme ensuite pas de cran d’inactivité. La mémoire locale est limitée à douze empreintes. Changer les options de verbosité, relancer le même module ou afficher un succès sans reçu ne suffit pas. Les échecs restent ouverts. La règle ne relève ni la limite de durée ni le budget d’exécution et ne restaure aucune commande refusée. Elle peut faire exécuter davantage de commandes proposées par le modèle, donc coûter plus cher.

**Limite importante.** La syntaxe reconnue est volontairement étroite. Aucune des 396 traces publiques ne présente deux modules répondant à cette syntaxe dans la même séquence détectée. C’est une correction locale utile. Elle a peu de chances de combler à elle seule l’écart avec les leaders. Un signal plus large à tester concerne les sélections distinctes, y compris derrière les lanceurs de paquets. Sur les 47 groupes comparables, quatre commandes de test distinctes dans une séquence apparaissent dans 37,23 % des réussites contre 23,40 % des échecs. Sur les 67 groupes sans contrainte de longueur, les fréquences deviennent 34,33 % et 33,58 %. Aucun lien causal établi.

## H132 rétablit le contrat entre lanceur et agent

Le [Meter du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/meter.py#L1386-L1428) restitue les compteurs de la réponse. [Qwen Code](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/core/openaiContentGenerator/converter.ts#L2107-L2134) distingue la provenance d’un compteur de cache. Le lanceur historique H117 et H126 de Bird facturait les jetons côté hôte et supprimait le bloc avant de rendre la réponse à la boucle. Un cache inconnu n’équivaut pas à zéro jeton en cache. Autre différence, [OpenHands sur le Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/c331c58f2a3852711c2bd3d901e3d295bda7014f/hlb/data/openhands_run.py#L50-L78) active la continuité d’état. [L’essai H111](audit110.md) avait perdu un contrôle sur vingt avec cette option. Elle reste désactivée.

Un deuxième défaut était indépendant des jetons. L’ancien transport supprimait la présence d’un champ d’appel obsolète, si bien qu’un appel moderne ambigu pouvait passer alors que le décodeur direct le refusait. Sur une réponse tronquée ne contenant que l’ancien champ, le décodeur direct tentait de lire le dernier élément d’une liste vide. [H132](https://github.com/dubrouarthur/Bird-Harness/blob/82dc36ec7efa1a55ecdce53c928a540cc51e8654/tests/test_meter132.py) traite la coupure sans exécuter de commande et limite les mesures utilisées par le contrôleur à des entiers non négatifs précis. [L’adaptateur hôte](transport132.py) conserve la présence et la valeur de vérité de l’ancien champ sans transmettre ses arguments.

| Rejeu programmé | Ancien filtre | Nouveau filtre | Décodage direct corrigé |
|---|---:|---:|---:|
| Écarts sur 294 combinaisons construites | 162 | 0 | référence |
| Champ ancien et appel moderne, actions exécutées | 1 | 0 | 0 |
| Deux lectures identiques, cache explicitement nul, copies visibles | 2 | 1 | 1 |
| Mêmes lectures, cache absent ou positif, copies visibles | 2 | 2 | 2 |
| Fenêtre de 8 192 jetons, plafond de la deuxième requête | 6 589 | 5 487 | 5 487 |
| Fenêtre de 1 048 576 jetons, plafond de la deuxième requête | 393 216 | 393 216 | 393 216 |

La grille croise sept valeurs de l’ancien champ, sept raisons de fin, deux présences d’appel moderne et trois valeurs de contenu. Elle surreprésente les messages mal formés. Les 162 écarts ne mesurent pas la fréquence de l’erreur en production. La petite fenêtre est un contrôle de sensibilité. Elle ne s’appliquait pas à la campagne. Sur le scénario de journal de 600 152 caractères, la lecture de la page retrouve l’emplacement précis de l’erreur avec une seule exécution. Le lanceur comptait les appels à la machine distante. Or [la relecture se fait en mémoire](https://github.com/dubrouarthur/Bird-Harness/blob/82dc36ec7efa1a55ecdce53c928a540cc51e8654/birds/standalone.py#L1104-L1116). L’absence de `project_output` dans ces compteurs historiques ne prouve donc aucune absence d’utilisation. Le nouveau relevé sépare proposition de l’outil et actions observées dans ATIF, erreurs incluses. Un journal absent ou invalide est signalé, sans remplacer une donnée manquante par zéro.

### Deux anciens essais réels retrouvés

Les [reçus résumés](diagnostic132.json) proviennent des deux Jobs exploratoires H114 sur eicrud, créneau 32, Qwen haute intensité, contrôleur DeepSWE hors Internet. Ces essais de diagnostic sont exclus du classement. Ils changent ensemble la transmission des compteurs et celle de l’échéance. Le chronomètre dur reste fixé à 10 800 secondes. On ne peut pas séparer leur effet du tirage du modèle.

| H114 | Appels avec compteurs transmis | Correctif | Nouveaux contrôles | Anciens préservés | Compactions | Note |
|---|---:|---:|---:|---:|---:|---:|
| [Témoin](https://huggingface.co/jobs/adubrou/6b283971b24e6835cb5c8c6f) | 0/230 | 0 octet | 0/14 | 168/168 | 0 | 0 |
| [Compteurs et échéance](https://huggingface.co/jobs/adubrou/6b2839721ba84414f287f3a3) | 247/247 | 20 445 octets | 10/14 | 164/168 | 0 | 0 |

Il reste quatre régressions et quatre nouveaux contrôles en échec dans le second bras. Aucune amélioration du score binaire. Les deux essais n’ont enregistré ni compactage complet ni réduction intermédiaire.

## Vérification et reprise

Suites locales de H132 et H133 respectivement 3 736 et 3 782 réussites, quatre tests ignorés dans chaque suite. L’adaptation des cinq scripts hôtes récupérés sur HF (deux H117 et trois H126) compile dans les deux modes. Aucun de ces scripts remaniés n’a été exécuté sur le fournisseur. Le contrôle de disponibilité de la route Pearl Research du 21 décembre a renvoyé HTTP 402 sur les crédits. Aucun nouvel essai noté, aucun remplacement des interruptions, aucun déploiement AskBird.

À la reprise, utiliser `instrument(install(source, counters=True))` sur les nouveaux lots appariés et le même adaptateur dans les deux bras. Pour isoler le seul rôle des compteurs, comparer avec `counters=False` sur la même révision, même modèle, même échéance. L’adaptateur ne choisit pas la version du code, ne modifie pas les tâches et ne lance aucun Job. Vérifier la révision par bras. Conserver les anciens lots séparément. Respecter DeepSWE 1.1 hors Internet et Terminal-Bench 2.1 en ligne. Seules les notes indépendantes comptent. Le [calendrier à 40 tâches](../random40/README.md) conserve les positions exclues sans les remplacer.

### Recalcul local

Depuis la racine du dépôt principal avec les branches d’expérience accessibles et les dépendances Python de test, utiliser Python 3.11 ou supérieur. Les lectures des fichiers agrégés et les simulations ne requièrent pas de clé. La dernière commande recharge les traces publiques.

```sh
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -B -m random20.analysis132
python -B -m unittest random20.test_sequence132 random20.test_transport132
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h132" 82dc36ec7efa1a55ecdce53c928a540cc51e8654
git worktree add --detach "$tmp/h133" 280c5c63e2ea48079975bfd2fd32dc4c03a80472
PYTHONPATH="$tmp/h132:$PYTHONPATH" python -PB -m random20.parity132
for v in h132 h133
do
  PYTHONPATH="$tmp/$v" python -PB "$tmp/h133/tests/test_module_progress133.py"
done
python -B -m random20.sequence132 | diff -u bench/campaign/random20/sequence132.csv -
```

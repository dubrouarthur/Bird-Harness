# H146 · Pourquoi 1 733 appels chez Bird et 814 chez OpenHands ?

[Branche expérimentale figée](https://github.com/dubrouarthur/Bird-Harness/tree/fec7f98bfa169fc8c68d9b6313d0a8598c68422d) · [Données par tentative](batch146.csv) · [Historique de Bird](../../../docs/fr.md) · [Méthode](study121.md)

**Le travail se fragmente surtout pendant les corrections.** Deux tâches concentrent 541 des 919 appels supplémentaires (58,9 %). Les journaux de H139 montrent deux profils distincts. Sur ofetch, Bird revient sur les mêmes lignes et reteste après de nombreuses modifications. Sur python-statemachine, il multiplie les opérations de lecture en consultant surtout des lignes différentes. Supprimer systématiquement les répétitions manquerait ce second problème et supprimerait des vérifications utiles.

![Appels au modèle par tâche, H139 et OpenHands SDK](calls146-fr.svg)

## Comparer les bons dénominateurs

[H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) et OpenHands SDK, premiers essais communs, DeepSWE 1.1, Qwen4-35B-A3B, effort élevé. Les verdicts proviennent du vérificateur indépendant. Coûts d’inférence en USD hors hébergement. Les lignes en retrait décomposent le même total.

| Sélection | Bird résolu | OpenHands résolu | Appels Bird | Appels OpenHands | Coût Bird | Coût OpenHands |
|---|---:|---:|---:|---:|---:|---:|
| **Dix tâches notées en commun** | **3/10** | **9/10** | **2 517** | **1 154** | **1,1599** | **0,4886** |
| ↳ Six échecs propres à Bird | 0/6 | 6/6 | 1 733 | 814 | 0,9092 | 0,3772 |
| ↳ Trois réussites communes | 3/3 | 3/3 | 719 | 259 | 0,2270 | 0,0790 |
| ↳ Échec commun | 0/1 | 0/1 | 65 | 81 | 0,0237 | 0,0324 |

**Biais de sélection.** Les six cas sont choisis après observation des verdicts. Sur les mêmes six tâches, les deuxième et troisième essais publics d’OpenHands donnent respectivement 4/6 en 948 appels et 3/6 en 866 appels. Ces contrôles restent séparés du premier essai. Aucun nouveau verdict Bird.

Le [tirage fixé](schedule.csv) représente 20/195 tâches (10,26 %). H139 dispose de 19 verdicts (9,74 %), dont 10/11 sur DeepSWE hors Internet avec boucle locale. Le créneau 3 reste sans note. Les neuf tâches Terminal-Bench 2.1 en ligne sont hors de cette comparaison. [Détails sur les compteurs, le réseau et les limites](audit144.md). Le proxy du Hub et la route Pearl Research de Bird diffèrent. On ne peut pas garantir les mêmes poids servis, les mêmes réglages d’inférence ni la même comptabilité des jetons. Aucun rang officiel n’est déduit ici.

## Où les appels s’accumulent

Deux horloges distinctes donnent une indication sur le moment où les trajectoires s’allongent.

| Unité observée sur les six cas | Avant | Pendant | Après | Non localisés |
|---|---:|---:|---:|---:|
| H139, appels du premier ordre d’écriture à la dernière sauvegarde confirmée, bornes incluses | 152 | **1 451** | 130 | 0 |
| OpenHands, tours avec outil entre le premier et le dernier marqueur d’édition, bornes incluses | 167 | **577** | 61 | 9 appels |

Chez Bird, 83,7 % des appels tombent pendant cette phase. Le premier ordre peut échouer. Chez OpenHands, un marqueur d’édition ne garantit pas une sauvegarde. Il serait incorrect de soustraire directement les deux colonnes « Pendant ».

Sur ces six tâches, les [compteurs de jetons](tokens146.py) donnent 152 111 574 jetons d’entrée cumulés pour Bird et 83 295 108 pour OpenHands. En sortie, on mesure 668 012 contre 744 973, soit **385,5 contre 915,2 par appel**. La moyenne de Bird est inférieure sur chacune des dix tâches communes. Davantage d’allers-retours peuvent renvoyer du contexte déjà présent. Ces chiffres ne permettent pas d’en identifier seuls la cause ni la part facturée en cache.

| Tâche | Appels Bird / OpenHands | Bird avant · pendant · après | Observation H139 | Observation OpenHands |
|---|---:|---:|---|---|
| 17 · python-statemachine | 465 / 178 | 31 · 421 · 13 | 134 lectures natives, 223 commandes avec un indice de lecture. 359/7 035 lignes natives déjà vues. Les 21 refus des six tâches se concentrent ici. | 69/85 lectures avec découpage, 34 tours groupés dont 9 groupes d’édition sur un seul fichier. |
| 18 · ofetch | 322 / 68 | 11 · 267 · 44 | 200 lectures natives, 4 118/10 419 lignes déjà vues. 30 des 31 répétitions de sélection de tests suivent une nouvelle révision. | 28 lectures repérées, 10 marqueurs de suite et 23 d’édition. |
| 4 · Koota | 355 / 179 | 37 · 282 · 36 | 1 780/7 599 lignes déjà vues, 43 sauvegardes. Seul arrêt pour absence de progrès dans cette sélection. | 67/88 lectures avec découpage, 8 groupes d’édition sur un seul fichier. |
| 10 · sqlite-utils | 274 / 131 | 23 · 242 · 9 | 220 commandes, 24/25 commandes de test avec un tube, 18/18 contrôles ouverts liés à des révisions dépassées. | 57/61 lectures avec découpage, 12 marqueurs de suite. |
| 14 · kgateway | 218 / 179 | 32 · 170 · 16 | 25 commandes de test. Malgré 39 appels de plus, Bird coûte moins cher ici (0,0704 contre 0,0796 USD). | 72 tours avec outil avant la première édition, puis 90 entre les éditions. |
| 9 · Clack | 99 / 79 | 18 · 69 · 12 | 19/21 commandes de test avec un tube. Un test local vert après écriture laisse un échec au vérificateur. | 28/36 lectures avec découpage. Aucun groupe exclusivement constitué d’éditions. |

Les compteurs Bird sont des agrégats. Ils ne donnent pas l’ordre exact de toutes les actions ni les motifs des 21 refus historiques. Une même commande peut porter plusieurs marqueurs. Parmi les 1 084 commandes, 831 ont un indice de lecture. Les 569 lectures natives ont exposé 28 922 lignes, dont 6 331 déjà vues selon le chemin, la position et le contenu. Les tâches 4 et 18 concentrent 5 898 de ces lignes. Une relecture peut être utile après un changement de contexte.

## Ce que le code et les actions d’OpenHands nous apprennent

Les [18 traces publiques](batch146.csv) couvrent trois tentatives sur chaque tâche. La suite décrit le premier essai. Le collecteur conserve uniquement des compteurs et des empreintes. Aucune solution, sortie de commande ni réflexion privée n’entre dans les tests de Bird.

1. **Lire un extrait riche.** 350 des 421 actions identifiées comme lectures ont un marqueur de découpage (`head`, `tail`, `sed -n`). 179 contiennent plusieurs opérations de lecture apparentes. Seules 10 utilisent le lecteur natif. Ces catégories peuvent se recouper. Le SDK propose des [plages de lignes](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/file_editor/definition.py#L59-L67) et ses [instructions](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/prompts/sections/static.py#L246-L264) recommandent de reproduire le défaut sur le chemin réel.
2. **Grouper les actions compatibles.** Le SDK [découpe une réponse en groupes](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/agent.py#L244-L305) et [associe les résultats aux appels](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/response_dispatch.py#L154-L199). On observe 915 actions sur 805 tours avec outil. Sur 100 tours groupés, 39 regroupent 79 lectures, 34 regroupent 77 éditions et 27 regroupent 54 autres actions. Parmi les groupes d’édition, 20 concernent un seul fichier, 13 des fichiers distincts et un groupe mélange des chemins répétés et distincts. À séquence fixe, déplier toutes les actions ajouterait **110 tours**. Ce seul mécanisme ne suffit donc pas à expliquer 919 appels d’écart. [Dans H139](https://github.com/dubrouarthur/Bird-Harness/blob/66055fb660dad1cf83d36e94d4e1349ce421bc76/birds/standalone.py#L2285-L2335), la restriction à une seule action est conditionnelle, lors d’une récupération. Il y a 16 rejets de lots mixtes parmi 27 appels mal formés.
3. **Séparer preuve et aperçu.** OpenHands [relève le code de sortie avant de tronquer l’affichage](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/definition.py#L173-L200). 82/85 marqueurs de suite comportent un filtre, 71/74 en excluant les actions également classées comme éditions. Un filtre peut masquer le code de retour du test. Chez Bird, 46/47 répétitions de sélection suivent un changement de révision et 64/68 contrôles ouverts concernent une version dépassée. Réutiliser un ancien succès serait dangereux.
4. **Réagir aux preuves nouvelles à la fin.** Le SDK [peut transmettre un retour avant clôture](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L2189-L2217). [Les options de critique automatique](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/settings/model.py#L385-L409) sont désactivées par défaut. Rien ne démontre qu’un tel retour personnalisé était activé pendant les essais du Hub.

### Contrôle interne chez OpenHands

Classons les 18 essais par verdict sur chaque tâche. Chaque paire de nombres indique les lectures détectées puis les appels au modèle. Une lecture peut consulter plusieurs endroits.

| Tâche | Essais réussis · lectures / appels | Essai échoué · lectures / appels |
|---|---|---|
| Koota | 88 / 179 et 73 / 161 | 98 / 176 |
| Clack | 36 / 79 et 19 / 52 | 43 / 85 |
| sqlite-utils | 61 / 131 et 69 / 149 | 85 / 174 |
| kgateway | 123 / 179 et 161 / 239 | 198 / 259 |
| python-statemachine | 85 / 178 et 82 / 222 | 91 / 155 |
| ofetch | 28 / 68, 16 / 72 et 17 / 70 | Aucun |

Sur les cinq tâches avec des verdicts différents, toutes les réussites contiennent moins de lectures détectées que l’échec du même exercice. Un agent en difficulté peut aussi chercher plus longtemps. Sur python-statemachine, l’essai le plus court échoue. Sur ofetch, un essai réussit sans aucun tour groupé. Ces observations motivent la lecture ciblée et un groupement facultatif. Elles ne justifient aucun plafond d’appels et ne permettent pas d’estimer une probabilité de réussite.

## Ce qui change dans H146

| Problème ciblé | Mécanisme expérimental | Limite et test |
|---|---|---|
| Recherche puis nombreuses lectures | `project_read(find=…)` renvoie les occurrences littérales et cinq lignes de contexte de chaque côté, fusionne les chevauchements et pagine avec les coordonnées originales. | Un seul fichier autorisé. Une recherche partielle ne valide pas une sauvegarde et ne remplace pas les autres extraits visibles. Une écriture les invalide. [Tests de lecture](https://github.com/dubrouarthur/Bird-Harness/blob/fec7f98bfa169fc8c68d9b6313d0a8598c68422d/tests/test_windows146.py) |
| Petites modifications liées | Bird accepte deux ou trois appels d’édition compatibles sur des lignes distinctes du même fichier, vérifie les coordonnées et l’ancien contenu puis effectue une sauvegarde commune. | H145 savait déjà regrouper des remplacements sans numéro de ligne. Aucune exécution parallèle de commandes et aucune écriture partielle si une coordonnée manque. |
| Erreur enfouie au milieu du journal | Pour un échec au premier plan, un aperçu partiel rapproche les diagnostics pertinents et le résultat final. Le journal paginé reste consultable. | Exige la correspondance avec la requête et la réponse enregistrées. Les compteurs et le code de sortie restent inchangés. [Tests des journaux](https://github.com/dubrouarthur/Bird-Harness/blob/fec7f98bfa169fc8c68d9b6313d0a8598c68422d/tests/test_focus146.py) |
| Clôture sur une erreur récente | Après les avertissements ordinaires, un seul rappel supplémentaire peut exposer un nouvel échec confirmé par l’hôte et toujours actif sur la même révision. | Aucune exécution forcée. Un succès ultérieur, une sortie partielle ou une donnée périmée ne justifient pas de rappel. Ce mécanisme peut coûter un tour. [Tests de fin de tâche](https://github.com/dubrouarthur/Bird-Harness/blob/fec7f98bfa169fc8c68d9b6313d0a8598c68422d/tests/test_close146.py) |

### Mesures sans inférence

[Sept fichiers synthétiques](replay146.py), 279 lignes attendues avec comparaison exacte du numéro et du texte de chaque ligne. Les stratégies sont imposées pour isoler l’outil. Les deux versions peuvent déjà utiliser la commande optimisée.

| Stratégie | Actions d’outil | Caractères renvoyés | Lignes vérifiées |
|---|---:|---:|---:|
| [H145](reading145.csv) · recherche puis plages fusionnées | 31 | 10 202 | 279/279 |
| [H146](reading146.csv) · lecture ciblée native | 8 | 8 235 | 279/279 |
| Témoin commun · `grep -nF -C5` | **7** | **7 284** | 279/279 |

La lecture ciblée a besoin de deux pages pour le cas dense de 154 lignes. Pendant le développement, le premier essai perdait cinq lignes à la frontière. Un test dédié vérifie désormais la continuité. Six autres cas ont reproduit une perte de contexte entre lecture classique et recherche, dans les deux sens et sur un lot. Le correctif conserve les extraits utiles et le test témoin confirme leur invalidation à l’écriture.

Sur le scénario local à deux échecs pytest de [test_focus146.py](https://github.com/dubrouarthur/Bird-Harness/blob/fec7f98bfa169fc8c68d9b6313d0a8598c68422d/tests/test_focus146.py#L162), H145 montre une comparaison sur deux et 11 325 caractères au premier retour. H146 montre les deux en 2 482 caractères, avec le bilan des échecs. La même commande de test s’exécute une fois dans chaque cas. La taille exacte dépend du journal produit. Le transport du modèle est simulé.

**Validation locale.** 4 604 tests réussis, dont 92 ciblés sur H146. Quatre contrôles optionnels ignorés (deux installations avec téléchargement et deux validations du format Harbor, dépendance absente). Les outils de publication passent 531 tests et 170 sous-tests.

**Décision.** Aucun de ces tests ne mesure les choix de Qwen en situation réelle. Les actions économisées sur des fichiers synthétiques ne se convertissent pas en appels économisés sur DeepSWE. H117 reste la version stable. Avant toute promotion, vérifier sur le tirage fixé les verdicts indépendants, les pertes et gains par paire, les appels et la facturation. Examiner aussi si le nouveau lecteur est choisi, si les refus persistent sur les explorations longues et si les rappels débouchent sur une correction vérifiée.

## Reproduire les contrôles

Depuis la racine de la branche principale, avec les deux révisions expérimentales extraites dans des dossiers séparés. Les commandes suivantes fonctionnent hors ligne dans un environnement de développement Bird.

```sh
export PYTHONPATH=bench:bench/campaign
d=bench/campaign/random20
python -m random20.count146
python -m random20.tokens146
python -m random20.batch146
python -m unittest random20.test_count146 random20.test_batch146 random20.test_chart146
for v in 145 146
do
  PYTHONPATH="$PWD/../candidate$v" python "$d/replay146.py" > "replay-$v.csv"
  diff -u "$d/reading$v.csv" "replay-$v.csv"
done
```

[H145](https://github.com/dubrouarthur/Bird-Harness/tree/ad59eb6375528e74463d9ee01bf866b400bd7329) et [H146](https://github.com/dubrouarthur/Bird-Harness/tree/fec7f98bfa169fc8c68d9b6313d0a8598c68422d) correspondent respectivement à `../candidate145` et `../candidate146`. Pour contrôler les empreintes des traces publiques en ligne, lancer séparément `python -m random20.batch146 --fetch > fresh.csv`, puis `cmp fresh.csv "$d/batch146.csv"`. Aucun appel à un modèle.

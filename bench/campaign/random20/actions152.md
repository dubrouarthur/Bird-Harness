# Ce que les actions des autres harnais permettent de vérifier

**Le défaut de livraison explique une partie des échecs.** Sur 18 premiers essais communs, H147 perd cinq réussites de H117 et en gagne une. Deux des cinq pertes correspondent à des correctifs vides, une à un correctif incomplet, deux à Terminal-Bench. Réduire le nombre d’appels ou empêcher les livraisons vides ne suffit pas à traiter ces trois dernières pertes.

[Vérification du bucket et du Space sur 14 625 essais](analyser152.md) · [Résultats et coûts](method150.md) · [Calcul hors ligne](contrast152.py) · [Mesures d’actions](signals121.csv) · [Limites du protocole](protocol150.md)

## Comparer exactement les mêmes tâches

Sélection après observation de H147, pour diagnostiquer les pertes. Le tableau donne les réussites et le nombre d’appels du premier essai sur chaque groupe. Chaque ligne comprend les mêmes tâches pour tous. Les lignes DeepSWE décrivent le type de livraison de H147.

| Groupe | H117 | H139 | H147 | OpenHands SDK | DeepSeek Harness | Qwen Code |
|---|---:|---:|---:|---:|---:|---:|
| DeepSWE · travail local, correctif vide | 2/3 · 867 | 1/3 · 779 | 0/3 · 974 | 3/3 · 327 | 3/3 · 345 | 3/3 · 317 |
| DeepSWE · correctif non vide rejeté | 1/6 · 1 629 | 1/6 · 1 416 | 0/6 · 1 224 | 5/6 · 718 | 4/6 · 796 | 2/6 · 579 |
| DeepSWE · tâche résolue | 1/1 · 193 | 1/1 · 322 | 1/1 · 125 | 1/1 · 109 | 1/1 · 108 | 1/1 · 74 |
| Terminal-Bench · tous les verdicts communs | 3/8 · 566 | 3/8 · 408 | 2/8 · 685 | 4/8 · 225 | 3/8 · 260 | 7/8 · 239 |

Les six correctifs non vides rejetés de H147 préservent **6 597/6 597** contrôles existants. Ils satisfont **361/422** nouveaux contrôles. Deux manquent un seul test chacun. Une tâche exige tous les contrôles obligatoires, indépendamment de leur nombre. Les six livraisons coûtent 0,456613 USD d’inférence. Les trois livraisons vides coûtent 0,418406 USD. Aucun résultat manquant n’est imputé.

Cette sélection (7, 9, 10, 14, 15, 17) diffère des [six écarts H139 face à OpenHands](audit146.md). Sur ces six tâches H147, les trois essais publics donnent 5, 4 puis 2 réussites pour OpenHands, 4, 4 puis 3 pour DeepSeek Harness et 2, 2 puis 2 pour Qwen Code. Il n’existe pas trois essais comparables de Bird.

## Dans quelles conditions un même harnais réussit-il ?

Parmi 720 trajectoires publiques, 396 couvrent DeepSWE. Nous isolons les **216 trajectoires** sur les six tâches ci-dessus, soit douze harnais et trois essais. Nous comparons, à tâche et harnais identiques, la moyenne des essais réussis à celle des essais échoués. Chaque paire tâche–harnais avec les deux issues pèse autant. Sur 72 paires, 50 permettent ce contraste.

La séquence étudiée enregistre une sortie portant un marqueur d’échec, une modification, puis une sortie positive sur la même sélection de tests détectée. La [détection](signals121.py) est lexicale. Elle ne donne aucune garantie sur les chemins, les filtres ou la couverture réelle. Elle ne consulte aucune solution. Les pourcentages indiquent la fréquence du marqueur selon l’issue, et non la probabilité de réussir en l’imitant.

| Comparaison | Paires | Essais réussis | Essais échoués |
|---|---:|---:|---:|
| OpenHands SDK | 6 | 83,3 % | 41,7 % |
| DeepSeek Harness | 5 | 60,0 % | 40,0 % |
| Qwen Code | 4 | 25,0 % | 62,5 % |
| Douze harnais | 50 | 46,0 % | 42,0 % |
| Douze harnais, avec inspection Git et tentative de commit après la dernière édition détectée | 41 | 46,3 % | 50,0 % |

Le sens de l’écart change selon le harnais et le sous-ensemble. Une tâche facile peut être résolue sans erreur locale. En gardant seulement les essais avec un échec reconnu, cinq paires OpenHands subsistent (100 % contre 60 %) et deux pour Qwen Code (50 % des deux côtés). Une relance imposée à tous manquerait cet effet de sélection.

**Autre piste.** Une écriture contenant un marqueur de test dans les deux premiers tours d’édition apparaît dans 22 % des réussites contre 14 % des échecs sur ces 50 paires. En retirant chacune des six tâches à tour de rôle, l’écart reste entre +5,8 et +10,2 points. Pour OpenHands seul, il s’inverse (8,3 % contre 16,7 %). Sur les 82 paires mixtes de l’ensemble DeepSWE, les fréquences sont de 17,1 % et 9,8 %. Ces associations exploratoires ne démontrent aucun effet causal.

## Décision pour Bird

1. Conserver le test qui a échoué et sa révision. Un autre test vert ne le remplace pas. Le candidat H152 distingue une réécriture confirmée d’une répétition sans changement. Il laisse au plus une occasion de réparation, sans relance automatique.
2. Tester séparément la couverture du comportement demandé. Sur des cas synthétiques inédits, introduire un changement partiel qui préserve tous les tests existants. Comparer à budget constant avec une version qui propose un exemple discriminant tiré de la demande, puis le vérifie sur la version livrée. Garder les tests du vérificateur hors de la conversation.
3. Enregistrer côté Bird, sans texte brut, la succession des types d’action, les changements de révision, les refus et la cause d’arrêt. Les anciens agrégats ne suffisent pas à reconstituer les décisions. Mesurer aussi les appels perdus sur les impasses. Un succès simulé ne déclenche aucune promotion.

Pour reproduire les mesures à la racine du dépôt, lancer `PYTHONPATH=bench:bench/campaign python -m random20.contrast152`. Les entrées sont les reçus contrôlés par [panel147](panel147.py) et les empreintes du [panel public](study121.py). Le tirage couvre 20/195 tâches, les verdicts comparables 18/195. DeepSWE 1.1 hors ligne avec boucle locale, Terminal-Bench 2.1 en ligne. L’identité entre la route Pearl de Bird et le point de service FP8 du Hub reste à établir. Aucun classement officiel.

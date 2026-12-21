# DeepSWE 1.1 · Les cinq tâches de H159 parmi les 108

Les cinq tâches avec verdict H159 dans cet instantané portent les numéros **7, 9, 14, 15 et 19**. Sur le Hub, mini-swe-agent et OpenHands SDK y réussissent ensemble **17 essais sur 30** (56,7 %), contre **335 sur 618** (54,2 %) ailleurs. Ce groupe est proche du milieu de la distribution des réussites publiques. Il demande relativement peu d’appels aux deux témoins.

## Les premiers essais, à tâche identique

| Harnais et fournisseur | Succès | Appels | Jetons de sortie | Sortie par appel | USD déclarés |
|---|---:|---:|---:|---:|---:|
| Bird H159 · Pearl | 0/5 | 917 | 291 830 | 318,2 | 0,347893 |
| mini · Hub | 3/5 | 337 | 191 021 | 566,8 | 0,080231 |
| OpenHands · Hub | 4/5 | 489 | 396 349 | 810,5 | 0,186321 |

Un appel désigne une requête au modèle. Une même requête peut proposer plusieurs outils. Les routeurs, tarifs, limites et conventions de comptage diffèrent. Les identités de poids et de quantification entre Pearl et le Hub restent à établir. Ces coûts ne mesurent donc pas à eux seuls l’efficacité des harnais. Les essais Pearl des témoins, [étudiés séparément](provider.md), sont exclus.

| N° | Bird, appels | mini, succès | mini, appels min–max | OpenHands, succès | OpenHands, appels min–max |
|---:|---:|---:|---:|---:|---:|
| 7 | 137 | 1/3 | 52–73 | 1/3 | 80–151 |
| 9 | 257 | 1/3 | 50–78 | 2/3 | 52–85 |
| 14 | 118 | 0/3 | 91–110 | 2/3 | 179–259 |
| 15 | 255 | 2/3 | 49–64 | 2/3 | 35–94 |
| 19 | 150 | 3/3 | 58–68 | 3/3 | 66–114 |

Bird dépasse les trois nombres d’appels de mini sur chacune des cinq tâches. Face à OpenHands, il dépasse les trois valeurs sur les tâches 9, 15 et 19. Il reste dans leur plage sur la 7 et en dessous sur la 14. Sur la 19, les six essais publics réussissent. Sur la 7, les deux témoins échouent au premier essai, puis chacun réussit une fois.

## Les trois tentatives publiques

| Harnais | Tâches | Succès | Taux | Appels moyens | USD moyens | Sortie moyenne en jetons |
|---|---|---:|---:|---:|---:|---:|
| mini | 5 de H159 | 7/15 | 46,7 % | 67,9 | 0,016358 | 40 213 |
| mini | 103 autres | 161/309 | 52,1 % | 87,7 | 0,030959 | 59 580 |
| mini | 108 | 168/324 | 51,9 % | 86,7 | 0,030283 | 58 683 |
| OpenHands | 5 de H159 | 10/15 | 66,7 % | 110,9 | 0,042353 | 88 162 |
| OpenHands | 103 autres | 174/309 | 56,3 % | 123,6 | 0,055553 | 110 308 |
| OpenHands | 108 | 184/324 | 56,8 % | 123,0 | 0,054942 | 109 282 |

## Où se situent ces cinq tâches ?

On considère les **111 469 176** groupes possibles de cinq tâches parmi les 108. Pour chaque tâche, ses trois tentatives restent ensemble. La ligne combinée garde aussi les deux harnais ensemble. Les colonnes donnent la part des groupes situés sous le total observé, puis la part en incluant les ex æquo.

| Référence | Succès | Moins | Au plus | Appels | Moins | Au plus |
|---|---:|---:|---:|---:|---:|---:|
| mini | 7 | 30,16 % | 45,38 % | 1 019 | 13,44 % | 13,56 % |
| OpenHands | 10 | 64,66 % | 78,37 % | 1 664 | 34,14 % | 34,25 % |
| Ensemble | 17 | 51,32 % | 60,33 % | 2 683 | 23,42 % | 23,48 % |
| Ensemble, tirage de 11 seulement | 17 | 31,82 % | 45,67 % | 2 683 | 6,49 % | 6,71 % |

La dernière ligne restreint le calcul aux **462** groupes possibles dans les onze tâches DeepSWE du tirage initial. Ces positions décrivent les résultats publics. Les cinq verdicts disponibles peuvent dépendre de l’ordre d’exécution et de la durée des essais. Cette comparaison ne donne ni une probabilité d’échec de Bird ni un classement officiel.

## À tâche identique, réussir demande-t-il plus d’appels ?

| Harnais | Tâches avec 0 / 1 / 2 / 3 succès | Tâches mixtes | Appels en cas de succès | En cas d’échec | Écart médian | Moins d’appels en cas de succès |
|---|---:|---:|---:|---:|---:|---:|
| mini | 24 / 28 / 28 / 28 | 56 | 82,8 | 78,7 | 1,8 | 27/56 |
| OpenHands | 21 / 25 / 27 / 35 | 52 | 128,5 | 130,1 | -3,2 | 28/52 |

Pour les tâches où les deux verdicts existent, on calcule séparément les deux moyennes au sein de chaque tâche, puis on donne le même poids à chaque tâche. L’écart médian porte sur les différences succès moins échec au sein de chaque tâche. Les échantillons mixtes des deux harnais diffèrent. Aucun sens de variation uniforme ne ressort.

## Provenance et reproduction

[Archive publique du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz) · [Table de compteurs](deepwide.csv) · [Calcul](deepwide.py) · [Reçus H159](receipts.json) · [Tirage](../random20/schedule.csv)

Version 0.1.19, Qwen4-35B-A3B-FP8, effort élevé, fournisseur hf-endpoint. Une ligne d’infrastructure de mini sans numéro de tentative est écartée. Les 648 lignes notées restent incluses. Le champ `task` désigne le rang du nom de tâche dans l’ordre trié de l’archive. Le champ `slot` vaut zéro en dehors des onze tâches du tirage. Les jetons et les montants reprennent les déclarations agrégées du Hub. Certains relevés par appel sont incomplets, comme le signale [le contrôle détaillé](publicmetrics.md). Aucun montant manquant par appel n’est reconstitué.

Depuis `bench/campaign`, la première commande reconstruit le rapport hors ligne. La deuxième reconstruit la table à partir de la seule archive agrégée, dont l’empreinte est contrôlée avant lecture. Ajouter `--archive CHEMIN` pour une copie locale.

```sh
PYTHONPATH=..:. python -BP -m ovh159.deepwide
PYTHONPATH=..:. python -BP -m ovh159.deepwide --refresh
```

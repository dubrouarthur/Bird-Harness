# Pourquoi le nombre d’appels baisse sans gain de résolution

**DeepSWE 1.1 · Qwen4 35B-A3B · effort élevé.** Les quatre versions de Bird ont un premier verdict sur les mêmes dix tâches. Les rangs sont locaux et portent uniquement sur les réussites. Chaque version de Bird est insérée séparément parmi les 25 références publiques. Les rangs des références incluent H147. Le signe = indique un ex æquo.

| Harnais | Réussites | Rang sur 26 | Appels | Inférence USD | Réussites aux essais 1, 2 et 3 |
|---|---:|---:|---:|---:|---:|
| Bird H117 | 4/10 | =17 | 2689 | 1.46725 | Série incomplète |
| Bird H119 | 3/10 | =23 | 2579 | 1.18340 | Série incomplète |
| Bird H139 | 3/10 | =23 | 2517 | 1.15993 | Série incomplète |
| Bird H147 | 1/10 | =25 | 2323 | 0.90324 | Série incomplète |
| OpenHands SDK | 9/10 | 1 | 1154 | 0.48858 | 9 · 7 · 5 |
| mini-swe-agent | 5/10 | =9 | 893 | 0.28699 | 5 · 3 · 6 |
| Qwen Code | 6/10 | =3 | 970 | 0.65915 | 6 · 5 · 6 |
| DeepSeek Harness | 8/10 | 2 | 1249 | 0.87614 | 8 · 7 · 6 |

## Où vont les appels supplémentaires

Les groupes sont définis après observation des résultats de H147. Chaque cellule donne les réussites et les appels cumulés du premier essai. Les trois groupes ne permettent pas de prédire une prochaine tentative.

| Groupe selon le résultat de H147 | Bird H147 | OpenHands SDK | mini-swe-agent | Écart d’appels avec OpenHands |
|---|---:|---:|---:|---:|
| Correctif vide | 0/3 · 974 | 3/3 · 327 | 2/3 · 230 | +647 |
| Livré et rejeté | 0/6 · 1224 | 5/6 · 718 | 3/6 · 553 | +506 |
| Réussi | 1/1 · 125 | 1/1 · 109 | 0/1 · 110 | +16 |

Les correctifs vides représentent 647 des 1169 appels supplémentaires (55.3%). Un dépôt modifié sans correctif livré ne permet pas de savoir si les changements locaux auraient passé les tests.

Les six correctifs rejetés après livraison préservent 6597/6597 contrôles existants. Ils réussissent 361/422 nouveaux contrôles. Il en manque exactement un sur 2 tâches. Chaque tâche exige tous ses contrôles. Le nombre de tests réussis ne donne aucun point partiel.

## Portée de la mesure

Tirage initial de 20/195 tâches dont 11/108 DeepSWE. Les 10/108 avec verdict commun représentent 9,26 % de DeepSWE. Les répétitions ne remplacent aucun premier essai. Les coûts excluent l’hébergement et les interruptions sans note. Les compteurs et tarifs de Pearl Research diffèrent du proxy du Hub. L’identité des poids avec le FP8 du Hub reste à établir. Bird utilise uniquement la boucle locale sur DeepSWE. Des références historiques ont pu être mesurées en ligne.

[Protocole](../random20/protocol150.md) · [Données publiques](../random20/controls79.csv) · [Reçus Bird](../random20/receipts89.json) · [Traces agrégées](../random20/events121.csv)

Recalcul hors ligne depuis `bench/campaign` avec `PYTHONPATH=..:. python -m ovh157.deepswe`.

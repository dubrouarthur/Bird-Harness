# Série 34 · Sensibilité des coûts aux volumes publics

L’objectif du panel de 24 tâches est de **réexécuter 72 essais indépendants pour chaque candidat**. Cela comprend les 36 essais des douze tâches Terminal-Bench déjà retenues et les 36 essais des douze nouvelles tâches DeepSWE 1.1. Les résultats passés de Bird ne remplacent aucun essai de la nouvelle version. Ce dossier ne contient que les mesures de 25 harnais publics.

## Scénario principal au tarif Pearl avec les entrées en cache

Le calcul reprend les volumes d’entrée et de sortie de chaque harnais et conserve sa propre proportion d’entrée en cache. Les prix Pearl observés au démarrage de la série 33 par million de jetons sont de **0,040 USD pour les entrées hors cache, 0,003 USD pour les entrées en cache et 0,300 USD pour les sorties**. Le minimum, la médiane et le maximum portent sur les 25 dépenses simulées pour chaque lot entier.

| Groupe | Essais par harnais | Réussites médianes | Part médiane des entrées en cache | Pearl min. USD | Pearl médiane USD | Pearl max. USD |
|---|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 36 | 25 | 96,60 % | 0,2876 | 0,6581 | 0,9025 |
| DeepSWE 1.1 | 36 | 23 | 99,38 % | 2,1852 | 3,5107 | 5,2057 |
| Ensemble | 72 | 49 | 99,21 % | 2,8830 | 3,9874 | 6,0214 |

Pour DeepSWE seul et pour le panel complet, **les 25 simulations dépassent 1,30 USD**. Cline produit le minimum dans les deux cas. Sur le panel complet, le harnais qui obtient le meilleur nombre de réussites, OpenHands SDK, présente aussi le coût médian de 3,9874 USD. Le profil de cache des serveurs dédiés du classement peut différer de celui du routeur Pearl.

## Prix du Hub et hypothèses extrêmes sur les tarifs Pearl

| Groupe | Coût HLB médian, USD | Pearl sorties seules, médiane [min – max] en USD | Pearl sans cache, médiane [min – max] en USD |
|---|---:|---:|---:|
| Terminal-Bench 2.1 | 0,3022 | 0,4353 [0,2379 – 0,6143] | 2,2314 [0,6902 – 4,1032] |
| DeepSWE 1.1 | 2,7213 | 1,2466 [0,8325 – 2,3885] | 26,9496 [16,2659 – 48,5349] |
| Ensemble | 2,9668 | 1,6956 [1,2295 – 2,6269] | 29,2698 [17,4923 – 51,9171] |

Chaque médiane porte sur les 25 totaux individuels. Pour la ligne combinée, on additionne les volumes des deux groupes pour chaque harnais avant de prendre la médiane. Les deux groupes ont le même poids puisque chacun comprend 36 essais. Le minimum d’une colonne et celui d’une autre ne désignent pas nécessairement le même harnais.

## Hypothèses

- Les [volumes](task_metrics.csv) proviennent du [classement de référence](https://huggingface.co/spaces/harness-hub/harness-leaderboard) v0.1.19 pour Qwen4‑35B‑A3B‑FP8 en effort élevé, limités aux [24 noms](panel.csv) du [plan figé](https://github.com/dubrouarthur/Bird-Harness/blob/c801abcd5f756702fcfc1cd450194ae34cad1072/bench/campaign/doubling.csv). Chaque tâche compte trois essais notés par harnais. Les deux incidents d’infrastructure dans chaque groupe sont exclus des 1 800 essais notés et de leurs coûts. Les échecs restent dans les totaux.
- Le coût HLB est calculé avec les [tarifs officiels par million de jetons](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/models.json#L2233-L2240) de 0,018743 USD pour les entrées hors cache, 0,003749 pour celles en cache et 0,062476 pour les sorties. La [formule officielle](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L431-L437) est appliquée avant arrondi à chaque tentative. L’écart admis avec le montant publié est de 0,0000005 USD par essai.
- Les deux calculs extrêmes Pearl reprennent les mêmes volumes de jetons que le scénario principal. Le premier valorise uniquement la sortie à 0,30 USD par million en supposant l’entrée gratuite. Le second ajoute toutes les entrées à 0,04 USD par million, y compris les jetons initialement en cache. Ces bornes arithmétiques sont conditionnelles aux volumes et à ces prix. Elles ne prédisent ni les volumes ni la facture de Bird et n’incluent ni hébergement, ni taxes, ni conversion en euros.
- Sur 72 essais, 24 profils sur 25 dépassent déjà 1,30 USD en sorties seules. Sur les essais DeepSWE seuls, 11 le dépassent. Le cache réel de Pearl peut différer fortement de celui d’un serveur dédié. Ce calcul ne constitue pas un feu vert de dépense.
- OpenHands SDK obtient le meilleur nombre observé de réussites sur les seules tâches DeepSWE de ce panel (29/36), ainsi que sur les deux groupes réunis (56/72). Ce calcul ne donne aucun rang officiel.

## Contrôle

Le [script](pricing.py) fonctionne avec Python 3.10+ et la bibliothèque standard. Lancer `python -B pricing.py` dans ce dossier pour refaire les calculs hors ligne depuis les 600 totaux par couple tâche et harnais et vérifier les [profils](profiles.csv) et [résumés](summary.csv). Les coûts dans les totaux par tâche sont en 10⁻¹² USD et les durées en millisecondes.

L’option `--online` relit uniquement l’index public épinglé et les 50 fichiers de scores. Elle contrôle les [51 empreintes](sources.csv) et les [décomptes de réussites](verdict_counts.csv), et reproduit les agrégats à l’octet près. Aucune trajectoire ni solution n’est téléchargée. L’option `--write` réécrit les CSV après validation.

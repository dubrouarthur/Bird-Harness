# Ressources des 25 harnais sur les douze tâches retenues

Sur les douze tâches de Terminal-Bench 2.1, **Copilot CLI et mini-swe-agent réussissent chacun 29 essais sur 36**. Copilot CLI utilise en moyenne 17,97 appels et 694 190 jetons par essai, contre 29,78 appels et 2 593 647 jetons pour mini-swe-agent. Leurs coûts estimés avec le barème de Harness Hub atteignent respectivement 0,004410 et 0,012568 USD par essai.

Ces chiffres concernent Qwen4‑35B‑A3B‑FP8 en effort élevé dans la version 0.1.19 de Harness Hub. Les douze tâches ont été sélectionnées pour le développement de Bird. Ce sous-ensemble ne donne aucun classement officiel. Il exclut les 108 tâches de DeepSWE et 75 autres tâches de Terminal-Bench.

## Médianes des harnais

Chaque colonne donne la médiane des 25 valeurs calculées séparément par harnais. Les médianes de différentes colonnes peuvent provenir de harnais différents. Les chiffres de ressources correspondent à des moyennes par essai noté, sauf indication contraire.

| Périmètre | Réussites | USD par essai | USD par réussite | Temps agent (s) | Appels | Jetons |
|---|---:|---:|---:|---:|---:|---:|
| Six tâches initiales | 15/18 | 0,002344 | 0,002886 | 256,2 | 12,33 | 305 560 |
| Six ajouts | 9/18 | 0,013078 | 0,025743 | 911,1 | 28,44 | 2 177 677 |
| Douze tâches | 25/36 | 0,008394 | 0,011570 | 574,5 | 21,36 | 1 225 363 |

Les six ajouts sont plus coûteux et plus difficiles pour ces références. Le taux de réussite moyen sur l'ensemble des essais passe de 387/450 (86 %) sur le premier groupe à 229/450 (50,9 %) sur le second.

Mistral Vibe affiche le coût le plus bas par essai sur les douze tâches, avec 0,002731 USD et 18 réussites sur 36. Copilot CLI obtient le meilleur indice relatif à 70 % de réussite et 30 % de coût sur ce sous-ensemble, avec 88,58 points. Le calcul porte exclusivement sur les 25 références, sans inclure Bird ou ses tarifs.

## Calcul et vérification

1. Le [script](resources.py) contrôle les [empreintes SHA-256](sources.csv) de l’index gelé et des 25 fichiers publics de résultats. Il ne consulte aucune trace de modèle. Il conserve trois verdicts distincts par tâche et par harnais. Sur les tâches retenues, les 900 essais notés comprennent les échecs. Deux incidents d’infrastructure sont écartés des dénominateurs et des coûts présentés.
2. Le [barème officiel du modèle](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/models.json#L2233-L2240) valorise un million de jetons d’entrée sans cache à 0,018743 USD, en cache à 0,003749 USD et de sortie à 0,062476 USD. Le script recalcule le [coût de chaque essai](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L431-L437) avant arrondi et vérifie que l’écart avec le CSV publié ne dépasse pas 0,0000005 USD. Les coûts à douze décimales dans les fichiers résultent de cette arithmétique. Ils ne mesurent pas la précision d’une facture.
3. Les [agrégats de Harness Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L556-L582) divisent le coût de tous les essais notés par le nombre d’essais ou par le nombre de réussites. Les jetons comprennent les entrées et les sorties. Les entrées en cache sont déjà incluses. Le temps agent est mesuré par Harbor. Le temps modèle additionne les durées des appels, qui peuvent se chevaucher.
4. L’[indice relatif](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L1078-L1109) additionne 70 × taux de réussite / meilleur taux et 30 × coût minimal par essai / coût par essai. Les deux références sont recalculées pour chaque groupe de tâches. Ces valeurs ne se comparent ni entre les trois groupes ni à un indice fondé sur la facturation locale.

Les [totaux par tâche](task_metrics.csv) regroupent trois essais notés. Les durées y sont en millisecondes et le coût en millièmes de milliardième de dollar (10⁻¹² USD). Les [profils](profiles.csv) détaillent chaque harnais et les [médianes](medians.csv) chaque groupe. Les colonnes `rate`, `pass_all3` et `pass_any3` sont des proportions, respectivement la réussite par essai et la part des tâches réussies trois fois ou au moins une fois.

Depuis ce répertoire, `python -B resources.py` vérifie les totaux et recalcule les profils et les médianes hors ligne. Avec Internet, `python -B resources.py --online` repart des 26 fichiers publics épinglés et compare les données au niveau des tâches. L’option `--write` régénère les CSV après validation.

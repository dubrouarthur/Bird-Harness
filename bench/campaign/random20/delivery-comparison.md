# Où les changements se perdent sur DeepSWE

[Résultats du tirage](scores.md) · [Essais Bird](local-git52.csv) · [Compteurs publics](public-git.csv) · [Contrôles Git](experiments.md)

Sur neuf dépôts avec trois essais notés chacun, **Bird 52 réussit 0/27 et DeepSeek Harness 20/27**. Bird a fait plus d’appels par essai en médiane. Le point de rupture le plus fréquent est la transmission du correctif. Seuls trois essais Bird sur ces 27 ont envoyé une différence entre la révision initiale et HEAD. Aucun de ces trois correctifs ne remplit tous les critères.

## Même sélection pour les quatre harnais

Qwen4‑35B‑A3B, FP8, effort élevé. On choisit les trois meilleures moyennes brutes des [25 références publiques](../qwen-deep-swe.csv) sur les 108 tâches DeepSWE 1.1 avant de recalculer les positions sur les neuf tâches complètes de Bird. Elles représentent 8,33 % de ce banc. Les égalités de taux partagent une place. Le rang local inclut les 25 références et Bird. Ce tri descriptif ne mesure pas la significativité statistique.

| Harnais | Essais réussis | Position locale sur 26 | Appels médians | Essais mentionnant git commit |
|---|---:|---:|---:|---:|
| DeepSeek Harness | 20/27 · 74,07 % | 1 | 114 | 26/27 |
| Grok Build | 17/27 · 62,96 % | 4 | 142 | 27/27 |
| Claude Code | 13/27 · 48,15 % | =14 | 96 | 21/27 |
| **Bird 52** | **0/27 · 0 %** | **26** | **131** | **4/27** |

Bird utilise la route Pearl Research de Hugging Face. Les références utilisent hf-endpoint. La route, le chronométrage, la mesure des appels et le traitement des incidents diffèrent. Deux dépôts du tirage n’ont que deux verdicts Bird chacun. Les exclure après coup peut changer les taux. Cette analyse n’attribue aucun rang officiel.

## Ce qu’on observe dans les appels

Pour chaque référence, les trois essais des onze tâches tirées ont été retrouvés dans le [jeu public Harness Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/results). Les 99 verdicts agrégés par tâche concordent avec la table de contrôle. Pour reproduire le rapprochement, utiliser le sous-dossier de chaque harnais, puis `Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv`. Les clés sont le nom de tâche et le numéro d’essai dans [le calendrier](schedule.csv). La colonne fingerprint dans le CSV des compteurs est le SHA-256 des octets de `agent/trajectory.json` pour le chemin trial_path.

Sur les traces publiques, on compte les champs command des appels Bash ou run_terminal_command des étapes de premier niveau. La colonne mention compte la sous-chaîne littérale `git commit`. La colonne joined exige git add et git commit dans le même appel, avec une option -C éventuelle. Les indicateurs review et suite identifient les mentions de status ou diff et de lanceurs de tests connus. Ils ne confirment ni leur exécution ni leur réussite. Pour Bird, la sonde compte la même sous-chaîne **après retour de la commande au contrôleur**. Une proposition refusée en amont n’y apparaît pas. Un commentaire, un alias, une commande composée ou une autre syntaxe peuvent donner des écarts. Ces compteurs ne prouvent aucune causalité.

En réintégrant les quatre essais notés des deux tâches incomplètes, on trouve au moins une mention sur **4/31** pour Bird et **84/93** pour les références correspondantes. Sur les 31 essais Bird, 28 ont un diff vide, dont 22 avec une copie de travail modifiée au dernier relevé. Les quatre commandes Bird qui mentionnent un commit ont un code de retour global en erreur, mais trois essais produisent un diff. Seul le vérificateur indépendant tranche.

Les trois diffs non vides ont respectivement validé 0/69, 73/137 et 0/47 nouveaux contrôles. Ils préservent 282/282, 3 133/3 134 et 7/13 contrôles de non-régression. [Détail par essai](checks52.csv). Voir également le [coût des diffs vides](scores.md).

Depuis le répertoire bench/campaign, `python -m unittest random20.test_git_comparison` contrôle les effectifs, correspondances, rangs, verdicts, médianes et compteurs à partir des fichiers publiés. Aucun contenu de dépôt, commande exécutée ou texte de modèle n’est nécessaire à ce contrôle.

## Quel problème traiter en priorité ?

On garde **une seule référence**, DeepSeek Harness, première en moyenne sur les 16 tâches communes entièrement notées dans les séries 35 et 52. Le classement local repose ici sur la moyenne des deux taux, chacun pesant pour moitié. Les résultats par banc portent donc sur moins de tâches que les taux provisoires du tirage.

| Tâches communes | Bird 52 | DeepSeek Harness | Contribution à l'écart de moyenne |
|---|---:|---:|---:|
| Terminal-Bench 2.1, 7 tâches | 8/21 | 13/21 | 11,90 points |
| DeepSWE, 9 tâches | 0/27 | 20/27 | 37,04 points |
| Moyenne, 16 tâches | 19,05 % · 26/26 | 67,99 % · 1/26 | 48,94 points |

DeepSWE représente 75,68 % du retard constaté. Même si les 24 essais à diff vide devenaient tous des succès et que les autres résultats restaient inchangés, Bird atteindrait 63,49 %. Cette hypothèse extrême illustre ce qu'il reste à améliorer sur la justesse des modifications et sur les tâches de terminal. Elle ne prédit aucun score.

Sur les **31 essais DeepSWE notés** de la série 52, 19 sur 10 dépôts combinent cinq signaux. Le contrôleur a accepté au moins une édition, le dernier état Git signale des changements, l'arrêt est dû à l'inactivité, les commandes retournées ne mentionnent pas `git commit` et le diff final est vide. Ces 19 essais regroupent 2 893 des 4 268 appels et 0,844792 des 1,220816 USD d'inférence, soit 69,2 % de la dépense mesurée sur ce banc. Cette dépense inclut le travail utile avant l'arrêt. La justesse des changements restés dans la copie de travail est inconnue.

Les [contrôles du calcul](test_gap.py) recoupent les verdicts, le dernier état de l'arborescence, les coûts et les appels. Les contrôleurs des séries 35 et 52 diffèrent aussi. L'écart entre ces séries ne permet pas d'isoler l'effet d'une seule modification.

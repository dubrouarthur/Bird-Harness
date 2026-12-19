# Qwen4‑35B‑A3B · les 24 tâches retenues

**OpenHands SDK obtient 56/72** sur les 24 tâches réunies. Sur les douze tâches de terminal, Copilot CLI et mini-swe-agent arrivent en tête. Le changement de sélection modifie donc la cible.

Ces calculs reprennent 1 800 essais publics notés de 25 harnais en effort élevé, après exclusion de 4 incidents d’infrastructure. Les 12 tâches Terminal-Bench 2.1 et les 12 tâches DeepSWE 1.1 ont trois répétitions chacune. Ce sous-ensemble de développement représente 24 des 195 tâches de [Harness Hub 0.1.19](../twelve/leaderboard.md). Aucun rang de Bird n’en découle.

## Quelle cible viser sur chaque sélection ?

| Mesure | Terminal · 36 essais | DeepSWE · 36 essais | Ensemble · 72 essais |
|---|---:|---:|---:|
| Réussites | Copilot CLI, mini-swe-agent · 29 | OpenHands SDK · 29 | OpenHands SDK · 56 |
| Indice relatif 70/30 | Copilot CLI · 88,58 | OpenHands SDK · 89,68 | OpenHands SDK · 90,11 |
| USD par essai | Mistral Vibe · 0,00273 | goose · 0,04764 | goose · 0,02633 |
| USD par réussite | Mistral Vibe · 0,00546 | goose · 0,07457 | mini-swe-agent · 0,04269 |
| Durée par essai en s | Copilot CLI · 328,2 | Cline · 1166,4 | Crush · 842,1 |
| Appels par essai | Mistral Vibe · 12,1 | MiniMax Code · 58,4 | MiniMax Code · 36,1 |
| Tâches réussies trois fois | Copilot CLI · 75,0 % | OpenHands SDK · 66,7 % | OpenHands SDK · 62,5 % |
| **Bird 33 · local** | **24/36** | Non mesuré | Non classé |

Chaque colonne recalcule l’indice des 25 références sur sa seule sélection. Il additionne 70 fois le taux de réussite divisé par le meilleur taux et 30 fois le coût minimal par essai divisé par le coût du harnais. Sur les 24 tâches les deux familles ont le même effectif. Les indices des trois colonnes ont donc des bases différentes.

## Les 25 harnais sur les mêmes 24 tâches

Le tableau est trié par réussites puis par coût. Le symbole ◆ indique qu’aucun autre harnais de cette sélection n’égale ou n’améliore simultanément les réussites, le coût et la durée avec un gain strict sur au moins un critère. Les écarts ne constituent pas des tests de significativité.

| Harnais | Terminal /36 | DeepSWE /36 | Total /72 | 3 sur 3 | USD/essai | s/essai | Appels/essai | 70/30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bird 33 · local** | **24** | Non mesuré | Non classé | — | — | — | — | — |
| OpenHands SDK ◆ | 27 | 29 | 56 | 62,5 % | 0,03928 | 1317,3 | 83,7 | 90,11 |
| fx ◆ | 28 | 25 | 53 | 45,8 % | 0,04593 | 1038,0 | 71,9 | 83,45 |
| Qwen Code | 25 | 28 | 53 | 45,8 % | 0,05043 | 1416,3 | 62,4 | 81,92 |
| Copilot CLI ◆ | 29 | 23 | 52 | 54,2 % | 0,04121 | 974,1 | 68,5 | 84,17 |
| ZCode | 27 | 25 | 52 | 50,0 % | 0,05091 | 1266,0 | 81,7 | 80,52 |
| DeepSeek Harness | 25 | 27 | 52 | 41,7 % | 0,05923 | 1548,6 | 77,2 | 78,34 |
| mini-swe-agent ◆ | 29 | 22 | 51 | 45,8 % | 0,03024 | 922,2 | 66,0 | 89,88 |
| OpenClaw | 23 | 27 | 50 | 54,2 % | 0,03791 | 1181,1 | 60,5 | 83,34 |
| Hermes Agent | 25 | 25 | 50 | 41,7 % | 0,05513 | 1590,7 | 66,1 | 76,83 |
| Codex | 27 | 23 | 50 | 37,5 % | 0,07101 | 1014,1 | 102,0 | 73,63 |
| pi | 28 | 21 | 49 | 54,2 % | 0,03182 | 1195,0 | 70,9 | 86,08 |
| Reasonix | 26 | 23 | 49 | 45,8 % | 0,04598 | 1205,3 | 69,5 | 78,43 |
| Grok Build | 23 | 26 | 49 | 50,0 % | 0,05708 | 1353,1 | 97,0 | 75,09 |
| Bionic | 27 | 21 | 48 | 37,5 % | 0,03649 | 947,8 | 64,4 | 81,65 |
| Oh My Pi | 23 | 25 | 48 | 41,7 % | 0,06372 | 1457,8 | 78,0 | 72,40 |
| Kimi Code | 26 | 21 | 47 | 45,8 % | 0,03797 | 1032,7 | 62,8 | 79,56 |
| Antigravity | 23 | 24 | 47 | 41,7 % | 0,04267 | 1052,1 | 73,8 | 77,26 |
| Claude Code | 22 | 25 | 47 | 45,8 % | 0,06343 | 1644,8 | 75,0 | 71,21 |
| Cline ◆ | 24 | 22 | 46 | 37,5 % | 0,02779 | 870,4 | 58,6 | 85,93 |
| oppi | 24 | 22 | 46 | 29,2 % | 0,04050 | 1023,1 | 77,7 | 77,01 |
| OpenCode | 24 | 22 | 46 | 41,7 % | 0,04949 | 1388,5 | 69,6 | 73,46 |
| goose ◆ | 20 | 23 | 43 | 33,3 % | 0,02633 | 1049,3 | 63,6 | 83,75 |
| Crush ◆ | 23 | 19 | 42 | 37,5 % | 0,03149 | 842,1 | 55,1 | 77,59 |
| Mistral Vibe | 18 | 22 | 40 | 29,2 % | 0,03645 | 1749,2 | 70,0 | 71,67 |
| MiniMax Code ◆ | 20 | 16 | 36 | 29,2 % | 0,02765 | 998,2 | 36,1 | 73,57 |

## Repère local antérieur sur le terminal

Bird 33 a obtenu **24/36**. Parmi les 25 valeurs publiques, 13 sont supérieures, 3 identiques et 9 inférieures. La médiane est de 25/36. Bird a utilisé 31,2 appels et 274,0 secondes par essai. La machine, le chronométrage et les règles d’arrêt diffèrent de Harbor.

Les reçus locaux totalisent 0,777856 USD, soit 0,02161 USD par essai. En conservant les volumes et en appliquant uniquement la grille de prix du classement, le coût théorique devient 0,224169 USD, soit 0,00623 USD par essai. Cette simulation isole l’effet du tarif. Elle ne prédit ni le cache ni le prix d’une exécution sous Harbor.

Les 36 reçus soldés donnent 9 985 664 jetons en cache sur 12 960 808 entrées par reconstruction. Pour chaque reçu, on soustrait le coût payé en milliardièmes de dollar du prix de toutes les entrées à 40 et de toutes les sorties à 300, puis on divise par 37, la réduction unitaire en cache. Les résultats doivent être des entiers compris entre zéro et le nombre d’entrées. Cette méthode suppose ces trois prix constants sans autre frais ni réduction.

[Tâches et résultats](pricing/verdict_counts.csv) · [Volumes et temps](pricing/task_metrics.csv) · [Tarifs et sources](pricing/method.md) · [Essais Bird 33](../twelve/trials.csv) · [Ordre des 72 essais](schedule.csv) · [Recalcul](compare.py)

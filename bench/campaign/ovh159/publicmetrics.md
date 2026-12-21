# DeepSWE 1.1 · Les vingt premiers appels sur le Hub

Qwen4-35B-A3B-FP8, effort élevé. Onze tâches, trois tentatives par tâche et par harnais. Les 66 verdicts portent sur 11/108 tâches. Les tentatives supplémentaires renseignent sur la variabilité au sein de chaque tâche.

## Alignement et couverture

| Harnais | Succès | Compteurs validés | 20 appels alignés | Essai entier aligné | Test avant édition |
|---|---:|---:|---:|---:|---:|
| openhands-sdk | 23/33 | 31/33 | 30/33 | 10/33 | 12/33 |
| mini-swe-agent | 16/33 | 33/33 | 33/33 | 33/33 | 11/33 |

Chaque compteur public doit retrouver le nombre d’appels, les entrées et les sorties archivés. Les groupes et actions des vingt premiers appels sont retenus seulement si les compteurs d’entrée et de sortie concordent entre le compteur du Hub et les étapes agent ATIF à chacune des vingt positions. Un tiret indique une valeur non établie. Aucune valeur n’est imputée.

## Même ensemble de tâches et mêmes vingt appels

Les créneaux 3, 4, 9, 10, 12, 14, 15, 17, 19 ont trois alignements complets par harnais sur les vingt premiers appels. Les colonnes donnent les moyennes sur ces essais. Les rangs sont mesurés en tours avec outils sur l’essai entier.

| Harnais | Essais | Sortie sur 20 appels | Actions sur 20 | Groupes sur 20 | 1re édition | 1er test |
|---|---:|---:|---:|---:|---:|---:|
| openhands-sdk | 27 | 14234,4 | 26,2 | 6,2 | 34,2 | 56,2 |
| mini-swe-agent | 27 | 15922,7 | 29,8 | 9,7 | 22,5 | 38,2 |

## kgateway (14) et FastAPI (15)

Les jetons, tours avec outils, groupes de plusieurs actions et actions concernent les vingt premiers appels. Les deux derniers rangs sont sur l’ensemble de la tentative en tours avec outils.

| Tâche · harnais · essai | Résolu | Entrée | Sortie | Tours | Groupes | Actions | 1re édition | 1er test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 14 · mini-swe-agent · 1 | non | 446667 | 9902 | 20 | 15 | 35 | 27 | 54 |
| 14 · mini-swe-agent · 2 | non | 404642 | 8348 | 20 | 12 | 32 | 29 | 57 |
| 14 · mini-swe-agent · 3 | non | 329238 | 5075 | 20 | 12 | 32 | 25 | 50 |
| 15 · mini-swe-agent · 1 | oui | 420537 | 22148 | 20 | 9 | 29 | 13 | 29 |
| 15 · mini-swe-agent · 2 | non | 346156 | 15436 | 20 | 4 | 24 | 14 | 32 |
| 15 · mini-swe-agent · 3 | oui | 593740 | 34340 | 20 | 8 | 28 | 12 | 32 |
| 14 · openhands-sdk · 1 | oui | 427067 | 4056 | 20 | 4 | 24 | 73 | 105 |
| 14 · openhands-sdk · 2 | non | 592318 | 9060 | 20 | 7 | 27 | 42 | 62 |
| 14 · openhands-sdk · 3 | oui | 671193 | 5507 | 20 | 11 | 31 | 38 | 61 |
| 15 · openhands-sdk · 1 | oui | 536474 | 24321 | 20 | 7 | 27 | 16 | 57 |
| 15 · openhands-sdk · 2 | oui | 472848 | 13740 | 20 | 0 | 20 | 21 | 56 |
| 15 · openhands-sdk · 3 | non | 578267 | 26013 | 20 | 4 | 24 | 14 | 28 |

## Tâches à verdicts mixtes

Pour une tâche et un harnais, on calcule séparément la moyenne des réussites et celle des échecs. Chaque tâche a le même poids. Pour chaque mesure, seuls les triplets complets sont retenus. La dernière colonne compte les tâches où la valeur est strictement supérieure en cas de succès.

| Harnais · mesure | Tâches | Succès | Échec | Écart | Plus grand en cas de succès |
|---|---:|---:|---:|---:|---:|
| openhands-sdk · Jetons de sortie, 20 appels | 8 | 15698,5 | 12735,4 | 2963,1 | 4/8 |
| openhands-sdk · Actions, 20 appels | 8 | 26,5 | 24,8 | 1,8 | 5/8 |
| openhands-sdk · Groupes, 20 appels | 8 | 6,5 | 4,8 | 1,8 | 5/8 |
| openhands-sdk · Appels totaux | 9 | 140,2 | 166,8 | -26,6 | 2/9 |
| openhands-sdk · Jetons de sortie par appel | 9 | 850,6 | 950,4 | -99,7 | 4/9 |
| openhands-sdk · Même rapport, compteurs complets | 8 | 802,3 | 935,3 | -133,0 | 3/8 |
| openhands-sdk · Tours groupés (%) | 9 | 10,3 | 10,0 | 0,2 | 4/9 |
| openhands-sdk · Tour de première édition | 9 | 31,2 | 36,2 | -5,0 | 3/9 |
| openhands-sdk · Tour de premier test | 9 | 54,1 | 48,8 | 5,3 | 7/9 |
| openhands-sdk · Test moins édition (tours) | 9 | 22,9 | 12,7 | 10,3 | 7/9 |
| mini-swe-agent · Jetons de sortie, 20 appels | 6 | 20156,5 | 20675,3 | -518,8 | 3/6 |
| mini-swe-agent · Actions, 20 appels | 6 | 27,8 | 30,2 | -2,5 | 2/6 |
| mini-swe-agent · Groupes, 20 appels | 6 | 7,8 | 9,8 | -2,0 | 2/6 |
| mini-swe-agent · Appels totaux | 6 | 87,1 | 79,4 | 7,7 | 4/6 |
| mini-swe-agent · Jetons de sortie par appel | 6 | 654,3 | 678,9 | -24,7 | 2/6 |
| mini-swe-agent · Même rapport, compteurs complets | 6 | 654,3 | 678,9 | -24,7 | 2/6 |
| mini-swe-agent · Tours groupés (%) | 6 | 13,0 | 16,1 | -3,0 | 3/6 |
| mini-swe-agent · Tour de première édition | 6 | 18,8 | 17,7 | 1,2 | 4/6 |
| mini-swe-agent · Tour de premier test | 6 | 28,8 | 38,8 | -9,9 | 1/6 |
| mini-swe-agent · Test moins édition (tours) | 6 | 10,0 | 21,1 | -11,1 | 1/6 |

La sortie par appel est le rapport entre les jetons de sortie enregistrés et les appels comptés pour un essai entier. Ce rapport reste sensible aux jetons non déclarés. Le premier test désigne une commande reconnue hors tour d’édition, et l’édition une écriture possible. Un groupe peut comprendre des actions sans effet ou non exécutées.

## Variabilité entre les trois tentatives d’une même tâche

Pour chaque tâche, on soustrait le minimum du maximum, puis on prend la médiane de ces amplitudes. L’effectif indique les tâches où les trois mesures existent.

| Harnais | Mesure | Tâches | Amplitude médiane |
|---|---|---:|---:|
| openhands-sdk | Sortie sur 20 appels | 9 | 12643,0 |
| openhands-sdk | Actions sur 20 appels | 9 | 8,0 |
| openhands-sdk | Appels totaux | 11 | 48,0 |
| openhands-sdk | Sortie enregistrée par appel | 11 | 316,1 |
| mini-swe-agent | Sortie sur 20 appels | 11 | 9402,0 |
| mini-swe-agent | Actions sur 20 appels | 11 | 6,0 |
| mini-swe-agent | Appels totaux | 11 | 23,0 |
| mini-swe-agent | Sortie enregistrée par appel | 11 | 173,6 |

Les deux essais OpenHands exclus des totaux initiaux manquent de compteurs à l’appel 19 (créneau 7, essai 2) et aux appels 9 et 11 (créneau 18, essai 3). L’essai 1 du créneau 18 conserve ses jetons mais perd l’alignement des actions après le 15ᵉ appel. Les groupes de tâches mixtes peuvent différer par harnais et mesure. Les différences sont calculées avant arrondi. Ces comparaisons descriptives ne démontrent aucun effet causal.

**Les trois essais sur FastAPI montrent deux évolutions opposées.** La tentative perdante de mini consomme moins de jetons sur vingt appels que chacune de ses réussites. Chez OpenHands, elle en consomme davantage que les deux réussites. Sur l’ensemble des tâches mixtes admissibles, la sortie initiale moyenne est plus élevée dans les réussites pour seulement la moitié des tâches de chaque harnais.

## Reproduction

Depuis `bench/campaign`, exécuter `PYTHONPATH=..:. python -BP -m ovh159.publicmetrics`. L’option `--archive` accepte une copie locale du fichier vérifié par son empreinte SHA-256. Il interroge seulement les données publiques existantes et ne lance aucun agent. Les entrées utilisées sont [les agrégats du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz), les compteurs par appel du Hub et les catégories de [public_replay](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/public_replay.py). Les empreintes vérifient les 66 fichiers ATIF et la projection numérique des compteurs. Aucun texte des conversations ni argument d’outil ne figure dans les mesures.

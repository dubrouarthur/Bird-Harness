# Audit des mesures avant H150

Reproduction hors ligne avec `python audit150.py` ou `python audit150.py --json` dans ce dossier. [Méthode et contrôles](protocol150.md).

Les comparaisons portent sur les premiers essais avec verdict, à poids égal entre DeepSWE 1.1 (DS) et Terminal-Bench 2.1 (TB). Les coûts excluent hébergement et essais sans note. Les lignes brutes portent sur des tâches différentes.

## Résultats bruts par version

| Bras | DS | TB | Macro % | Appels | USD |
|---|---:|---:|---:|---:|---:|
| H117 | 4/10 | 4/9 | 42.22 | 3306 | 1.63484 |
| H118 | 4/10 | — | — | 2438 | 1.02970 |
| H119 | 4/11 | — | — | 3288 | 1.62963 |
| H120 | 1/11 | 3/9 | 21.21 | 4005 | 1.68819 |
| H124 | 1/7 | 3/7 | 28.57 | 1824 | 0.86207 |
| H126 | — | 2/2 | — | 117 | 0.03947 |
| H139 | 3/10 | 3/9 | 31.67 | 3061 | 1.35527 |
| H147 | 1/10 | 2/8 | 17.5 | 3008 | 1.12216 |

## Comparaisons sur les mêmes tâches

Pour A → B, un gain est un échec de A résolu par B. Les différences sont calculées sur les mêmes premiers essais des deux versions. Un tiret indique qu’un banc entier manque pour la moyenne.

| Paire | N DS + TB | Gains / pertes / inchangées | Macro A % | Macro B % | Δ pp | Δ appels | Δ USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| H117→H118 | 9 + 0 | 0/0/9 | — | — | — | +100 | -0.10863 |
| H117→H119 | 10 + 0 | 2/3/5 | — | — | — | -110 | -0.28385 |
| H117→H120 | 10 + 9 | 0/4/15 | 42.22 | 21.67 | -20.56 | -45 | -0.37583 |
| H117→H124 | 7 + 7 | 1/4/9 | 50.0 | 28.57 | -21.43 | +58 | +0.20726 |
| H117→H126 | 0 + 2 | 1/0/1 | — | — | — | -77 | -0.02206 |
| H117→H139 | 10 + 9 | 2/4/13 | 42.22 | 31.67 | -10.56 | -245 | -0.27957 |
| H117→H147 | 10 + 8 | 1/5/12 | 38.75 | 17.5 | -21.25 | -247 | -0.48900 |
| H118→H147 | 9 + 0 | 0/3/6 | — | — | — | -419 | -0.24906 |
| H119→H147 | 10 + 0 | 1/3/6 | — | — | — | -256 | -0.28017 |
| H120→H147 | 10 + 8 | 2/2/14 | 17.5 | 17.5 | 0.0 | -190 | -0.06259 |
| H124→H147 | 7 + 6 | 1/2/10 | 32.14 | 23.81 | -8.33 | +51 | -0.16366 |
| H126→H147 | 0 + 1 | 0/1/0 | — | — | — | +114 | +0.03455 |
| H139→H147 | 10 + 8 | 1/4/13 | 33.75 | 17.5 | -16.25 | +83 | -0.19124 |

## Comparaisons descriptives

Intersection H117, H139, H147 · H117 7/18 (38.75 %) · H139 6/18 (33.75 %) · H147 3/18 (17.5 %)

Intersection des versions des deux bancs · H117 6/13 (45.24 %) · H120 3/13 (23.81 %) · H124 4/13 (32.14 %) · H139 5/13 (38.1 %) · H147 3/13 (23.81 %)

Créneaux communs à H117, H139 et H147 · 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20.

Depuis H117, 8 versions, 119 verdicts dont 113 premiers essais et 6 répétitions. Les essais sans verdict et l’hébergement ne figurent pas dans les 9.617019 USD de ce relevé.

## Variabilité des mesures

* Bird depuis H117 · 2/3 triplets hétérogènes (66.67 %), 44.44 % des paires dissemblables à harnais et tâche fixes.
* 25 références sur les 20 tâches · 261/500 triplets hétérogènes (52.2 %), 34.8 % des paires dissemblables à harnais et tâche fixes.
* Références DeepSWE · 162/275 triplets hétérogènes (58.91 %), 39.27 % des paires dissemblables à harnais et tâche fixes.
* Références Terminal · 99/225 triplets hétérogènes (44.0 %), 29.33 % des paires dissemblables à harnais et tâche fixes.

Nombre de tâches distinctes répétées trois fois chez Bird · 1. Un triplet est hétérogène si le même harnais réussit et échoue sur une même tâche au cours des trois essais. La dispersion des références publiques ne prédit pas celle de Bird.

* Tirage initial · amplitude médiane sur trois macros 15.66 points. OpenHands 73.23 % / 65.15 % / 55.05 %. Qwen Code 66.16 % / 50.51 % / 54.04 %.
* Intersection à trois · amplitude médiane sur trois macros 16.25 points. OpenHands 70.0 % / 66.25 % / 50.0 %. Qwen Code 73.75 % / 50.0 % / 55.0 %.

Les 6 succès initiaux d’OpenHands sur échec de H139 en DeepSWE sont sélectionnés après observation. Sur ces exercices, OpenHands réussit successivement 6/6, 4/6, 3/6.

## DeepSWE · résultats et livraisons

Pour chaque groupe, les catégories de résultats sont exclusives. Les indicateurs de chronologie qui suivent peuvent se recouper.

### H117 à H147

* Correctif vide, arbre propre · 1 cas, 5 appels et 0.000333 USD.
* Correctif vide malgré des modifications locales · 9 cas, 3641 appels et 2.099051 USD.
* Échec de nouveaux tests seulement · 34 cas, 8124 appels et 3.668362 USD.
* Échec sur au moins un test existant · 7 cas, 1709 appels et 0.767052 USD.
* Tâche résolue · 18 cas, 4195 appels et 1.695573 USD.

Chronologie des observations

* Écriture postérieure au dernier diff ou statut observé · 10 cas, 5 tâches, réussites 1/10, 9 livraisons vides avec arbre modifié, 7 arrêts sans progrès.
* Même cas, sans marqueur de commit · 9 cas, 5 tâches, réussites 0/9, 9 livraisons vides avec arbre modifié, 7 arrêts sans progrès.
* Test direct réussi après la dernière écriture observée · 30 cas, 9 tâches, réussites 11/30, 1 livraisons vides avec arbre modifié, 0 arrêts sans progrès.

### H147

* Correctif vide malgré des modifications locales · 3 cas, 974 appels et 0.418406 USD.
* Échec de nouveaux tests seulement · 6 cas, 1224 appels et 0.456613 USD.
* Tâche résolue · 1 cas, 125 appels et 0.028218 USD.

Chronologie des observations

* Écriture postérieure au dernier diff ou statut observé · 3 cas, 3 tâches, réussites 0/3, 3 livraisons vides avec arbre modifié, 2 arrêts sans progrès.
* Même cas, sans marqueur de commit · 3 cas, 3 tâches, réussites 0/3, 3 livraisons vides avec arbre modifié, 2 arrêts sans progrès.
* Test direct réussi après la dernière écriture observée · 5 cas, 5 tâches, réussites 0/5, 1 livraisons vides avec arbre modifié, 0 arrêts sans progrès.

Les marqueurs absents ou détectés trop tôt ne permettent pas de conclure à l’absence réelle d’une opération. Les catégories décrivent les reçus et ne démontrent pas un effet causal.

## Deux correctifs vides et le rôle des filtres

Les créneaux DeepSWE 4 et 19 ont été choisis après observation. Sur son premier essai, H147 y a consommé 763 appels avec 46 refus de répétition et deux correctifs vides malgré des modifications locales.

| Harnais | Réussites au premier essai | Appels au premier essai | Réussites sur les trois essais | Vérifications avec filtre détecté, trois essais |
|---|---:|---:|---:|---:|
| OpenHands SDK | 2/2 | 259 | 5/6 | 63/64 |
| Qwen Code | 2/2 | 244 | 5/6 | 71/71 |

Les compteurs de [traces publiques](events121.csv) repèrent des actions, sans garantir que leur résultat vérifie tout le projet. Un filtre est compatible avec la réussite. Ce constat ne justifie ni d’accepter un code de sortie masqué comme preuve ni d’attribuer l’échec au filtre. Cet échantillon ne sert pas au classement.

## Protocole proposé

* Garder le tirage historique pour le diagnostic. Figer avant toute mesure les deux révisions, le profil matériel et logiciel, le modèle et son empreinte, l’effort, le transport, le vérificateur, les fenêtres et la politique réseau. Sans identité de service, qualifier les comparaisons publiques de descriptives.
* Rejouer sans inférence des scénarios synthétiques généraux. Vérifier la révision réelle avant un arrêt sans progrès quand une livraison Git a été demandée. Interdire toute validation automatique de code non vérifié ou de fichiers étrangers. Reproduire les refus après progrès et les tests verts qui omettent une obligation.
* Définir un nouveau tirage de confirmation indépendant avant de connaître ses résultats, avec au moins 11 tâches DeepSWE et 9 Terminal, et trois tentatives planifiées par tâche et par bras sous la même route. Le coût exige une décision séparée. Tirer au sort l’ordre A/B à l’intérieur des blocs. Écarter les incidents par critères préétablis et documenter leur coût séparément.
* Compter chaque tâche avec le même poids au sein du banc, moyenner les trois essais et les deux bancs, apparier à la tâche et estimer l’incertitude par rééchantillonnage stratifié des tâches entières. Pas de sélection sur les résultats intermédiaires. Un intervalle trop large appelle une conclusion indéterminée. Mesurer aussi les appels, les coûts et le temps par essai et par réussite.
* Se réserver un test indépendant hors des 20 exercices réutilisés pour le développement. Aucune promotion si l’un des bancs régresse. Le rang officiel demeure réservé aux évaluations publiées du Hub.

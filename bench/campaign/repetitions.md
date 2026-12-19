# Bird sur Terminal-Bench 2.1 avec Qwen4‑35B‑A3B

**Une réussite supplémentaire sur douze, à un coût par réussite inférieur de 34 %.** La version 27 gagne une réussite en SPARQL et une en SQLite, et en perd une en annulation asynchrone. Les deux versions réussissent trois fois sur trois sur deux tâches chacune.

![Les résultats par tâche des deux versions](repetitions.svg)

| Tâche | Limite | 26 · essais 1, 2, 3 | 27 · essais 1, 2, 3 | Réussites des 25 références sur 75 |
|---|---:|---|---|---:|
| Annulation asynchrone | 900 s | ✓ ✓ ✓ | ✗ ✓ ✓ | 51 |
| Planning sous contraintes | 1 200 s | ✓ ✓ ✓ | ✓ ✓ ✓ | 74 |
| Requête SPARQL | 900 s | ✗ ✗ ✓ | ✓ ✓ ✗ | 62 |
| Base SQLite tronquée | 900 s | ✗ ✓ ✓ | ✓ ✓ ✓ | 58 |
| Total par répétition | | 2, 3, 4 | 3, 4, 3 | 245 sur 300 |

| Mesure locale | [26](three26.csv) | [27](three27.csv) | Évolution |
|---|---:|---:|---:|
| Réussites | 9/12 | 10/12 | +8,3 points |
| Tâches réussies au moins une fois | 4/4 | 4/4 | stable |
| Tâches réussies à chaque fois | 2/4 | 2/4 | stable |
| Coût total en USD | 0,14005 | 0,10283 | −26,6 % |
| Coût par réussite en USD | 0,01556 | 0,01028 | −33,9 % |
| Durée moyenne par essai | 201,6 s | 155,9 s | −22,7 % |
| Appels au modèle | 301 | 291 | −3,3 % |
| Jetons en entrée | 2 917 893 | 2 612 756 | |
| Jetons en sortie | 360 646 | 246 132 | |
| Jetons au total | 3 278 539 | 2 858 888 | −12,8 % |

Les 24 exécutions ont coûté au total **0,24288 USD** selon les compteurs d’inférence reçus. Les deux répétitions supplémentaires représentent 0,18097 USD. Les fichiers de la version 26 au deuxième essai SPARQL ont échoué au contrôle après un arrêt pour stagnation. Cet essai reste dans le dénominateur. Les 23 autres se sont terminés par une réponse. Les temps sont mesurés localement, avec des essais concurrents. Le planning coûte presque deux fois plus cher en version 27 malgré un taux de réussite identique.

## Que permet de conclure ce test ?

* La version [26](https://github.com/dubrouarthur/Bird-Harness/tree/a22fd01) fournit des fragments numérotés après édition. La [27](https://github.com/dubrouarthur/Bird-Harness/tree/5933523) distingue les opérations proposées des résultats effectivement reçus pour décider quand interrompre un travail sous supervision externe. Les protections du chat ordinaire restent en place. Voir le [premier essai et le détail du changement](classic.md).
* La première série a précédé la décision d’en ajouter deux autres. Les quatre tâches avaient déjà servi au développement. Les différences observées peuvent venir du tirage des réponses, des conditions d’exécution ou des changements du harnais. Le calcul descriptif par rééchantillonnage apparié des quatre tâches donne un intervalle à 95 % de **−16,7 à +33,3 points**. Les 256 tirages ordonnés conservent les trois répétitions des deux versions ensemble. Cette faible diversité de tâches limite la portée de l’intervalle.
* En appliquant uniquement aux deux versions locales la formule relative 70 × taux de résolution / meilleur taux + 30 × coût minimal / coût par essai, on obtient 85,03 puis 100. Le 100 indique que la 27 est la meilleure des deux sur ces deux mesures. Il ne signifie ni 100 % de réussite ni la première place du classement.

## Repères publics et portée

Avec Qwen4‑35B‑A3B‑FP8 en effort élevé, Copilot CLI, mini-swe-agent et Zcode ont 12/12 sur les quatre mêmes noms de tâches. La médiane des 25 harnais est 10/12. Claude Code et DeepSeek Harness ont chacun 9/12. La moyenne des références est de 81,7 % sur ces quatre tâches et de 62,5 % sur la totalité de Terminal-Bench 2.1. Cet échantillon est favorable.

Le [classement de référence](../ranking.md) donne le même poids aux 87 tâches Terminal-Bench et aux 108 tâches DeepSWE 1.1. Les quatre tâches représentent 4/195 des sujets et 2,30 points au maximum dans la moyenne générale. **Il manque 573 trajectoires par version pour couvrir les autres tâches**, même en comptant les douze mesures locales. Aucun classement officiel de Bird. Les images Docker, le matériel, le relevé des coûts et la quantification peuvent différer. Les prix de l’API utilisée ici ne sont pas ceux du proxy officiel.

## Rectificatif et reproductibilité

Le lanceur hors ligne avait omis la copie de `test.py` dans le répertoire de travail du vérificateur de la tâche asynchrone. La première publication donnait 1/4 contre 3/4. **Le premier passage corrigé donne 2/4 contre 3/4.** La préparation du [script amont épinglé](https://github.com/harbor-framework/terminal-bench-2-1/blob/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks/cancel-async-tasks/tests/test.sh) est maintenant reproduite dans le conteneur de vérification. La copie a lieu après le gel des sorties, hors de portée de l’agent. Les tests amont sont inchangés.

Le [contrôle de préparation](grader_setup.py) refuse les scripts non recensés, les fichiers de test manquants et les liens symboliques. Les 24 répertoires figés ont été vérifiés à nouveau, sans nouvelle génération. Cinq des six verdicts d’annulation ont changé et les 18 autres verdicts sont inchangés. Voir les [empreintes et verdicts avant et après](verification.csv). Les mesures historiques touchées sont signalées dans [le rectificatif](corrections.md).

Les CSV retiennent toutes les tentatives des deux candidats. Ils incluent les appels et les jetons d’entrée et de sortie. Même modèle et même fournisseur, Pearl Research via Hugging Face, effort élevé, même plafond réservé de 0,212 USD par exécution. Le temps local commence une fois le conteneur initialisé. Les prix fournis ont été vérifiés pour chaque appel. Les instructions, traces brutes et solutions de test ne sont pas redistribuées.

Depuis ce répertoire, exécuter `python -B repetitions.py` pour recalculer les résultats et le graphique, puis `python -B -m unittest -q` pour vérifier la cohérence. Les [références publiques](qwen-terminal-bench-2.1.csv) proviennent de Harness Hub v0.1.19.

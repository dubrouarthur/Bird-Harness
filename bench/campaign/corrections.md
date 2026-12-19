# Rectificatif sur le vérificateur de Terminal-Bench 2.1

La préparation hors ligne de l’épreuve d’annulation asynchrone était incomplète. Le script de vérification officiel copie un fichier auxiliaire dans le répertoire de travail avant le passage des tests. La reproduction locale lançait directement pytest. Le fichier manquant provoquait des échecs indépendants du travail soumis.

La correction reproduit cette copie après extraction des fichiers figés dans un conteneur de contrôle à usage unique et ne modifie aucun fichier de l’agent. Les tests sont ceux de la [révision d49e28f1](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks/cancel-async-tasks/tests). Aucun nouvel appel de modèle pour la correction des verdicts.

| Panel | Avant | Après |
|---|---:|---:|
| 18 tâches de référence | 8/18 | 8/18 |
| 18 tâches, version 20 | 7/18 | 8/18 |
| 26 tâches notées, version 20 | 11/26 | 12/26 |
| 25 tâches notées, version 21 | 8/25 | 9/25 |
| Annexe de trois tâches, Qwen | 5/9 | 7/9 |
| Même annexe, GLM | 4/9 | 7/9 |
| Même annexe, Inkling | 1/4 | 1/4 |
| Essais exploratoires u10 de la seule tâche asynchrone | 0/3 | 1/3 |
| Premier passage, version 26 | 1/4 | 2/4 |
| Premier passage, version 27 | 3/4 | 3/4 |

Les lignes se recoupent. Elles ne s’additionnent pas. L’annexe fait partie du [rapport Qwen](../qwen.md). Les neuf tâches de son tableau principal excluent la tâche concernée. Les interruptions d’infrastructure restent hors score. L’ancienne [publication](https://github.com/dubrouarthur/Bird-Harness/tree/0f8de64f74d006dfe1a914bef7d49f5233e5b44c/bench) reste consultable.

Le [registre](verification.csv) conserve les deux verdicts, l’empreinte SHA‑256 du manifeste et celle du dictionnaire de fichiers de chaque essai. Les clés de ce dictionnaire sont les chemins relatifs et les valeurs les empreintes des fichiers. Les clés sont triées et le JSON compact est encodé en UTF‑8. Il contient les 24 essais des versions 26 et 27 et 15 enregistrements historiques de la tâche asynchrone. Deux de ces enregistrements sont des interruptions. Aucun décompte des appels, des jetons ou du coût n’a été modifié. Pour les deux versions récentes, les sorties des quatre tâches sont passées dans le [vérificateur corrigé](grader_setup.py) et les six verdicts d’annulation ont été contrôlés deux fois.

Le contrôle de préparation est destiné à un processus isolé après validation des fichiers amont. Pour ce panel, appeler `prepare(Path("/tests"), Path("/app"))` dans le vérificateur et fournir le chemin retourné à pytest. Une erreur de préparation doit arrêter la notation. Les scripts pris en charge sont identifiés par la révision Git de leur contenu. Les nouvelles révisions nécessitent une vérification des prérequis.

[Résultats corrigés sur trois répétitions](repetitions.md)

# Essais longs de Bird avec Qwen4‑35B‑A3B

Les variantes 22 et 23 sont des expériences locales. Les demandes proviennent de [Terminal-Bench 2.1](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks). Les tâches ont été choisies parmi les difficultés observées. Elles ne constituent pas un échantillon représentatif. Le contrôle réutilise les tests publics dans des images adaptées au fonctionnement hors ligne. Une tentative par tâche et par variante. Le fournisseur est Pearl Research via le routeur Hugging Face, effort élevé. La quantification n’est pas confirmée.

### Effet des limites

Les premières séries de développement imposaient 48 étapes et 120 000 jetons de sortie cumulés. Dans les deux essais longs, un compteur de coût externe remplace ces limites locales, avec un contexte annoncé de 1 048 576 jetons et un plafond de 393 216 jetons par génération. Le candidat 22 reprend la réservation de temps déclarée par la commande. Le 23 ajoute le retour d’édition numéroté et une règle expérimentale d’interprétation des demandes Git. Plusieurs mécanismes ont changé ensemble. Ces essais ne mesurent pas l’effet causal du seul retour numéroté.

| Tâche | Durée cible | Série 20 | Série 22 | Série 23 |
|---|---:|---|---|---|
| Planification de l’inférence | 1 800 s | Échec | Réussite, 844,7 s, 176 appels | Réussite, 1 208,9 s, 222 appels |
| Valeur propre dominante | 900 s | Échec | Réussite, 116,4 s, 17 appels | Échec, 473 s, 134 appels |
| Lecture de G-code | 900 s | Échec | Échec, 645,4 s, 183 appels | Hors délai, 1 106,6 s, 326 appels |
| Écriture d’un compresseur | 900 s | Échec | Hors délai, interrompu | Hors délai, interrompu |

La série 20 figure ici pour situer les échecs initiaux. Sur les **deux seuls essais comparables terminés à temps** dans les séries 22 et 23, on observe 2/2 puis 1/2. Le planificateur réussit dans les deux cas, avec un coût de 0,07518 puis 0,14941 USD. La série 23 prend environ 43 % de temps supplémentaire sur cette tâche.

**Limite de mesure.** Le [lanceur](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/worker.py#L135) multiplie par trois le temps d’installation et de construction, pas le temps de travail. [Harbor évalue les fichiers disponibles à la coupure](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py#L325). Le premier pilote local mesurait la durée avec la création et la fermeture du conteneur. Il n’avait pas d’instantané au moment exact de l’échéance. Le test tardif sur le G-code en série 23 échoue. Il est classé en diagnostic. Les deux compresseurs ont été arrêtés après la limite. Aucun des trois cas ne vaut un verdict dans la fenêtre prévue. La durée des deux interruptions part de la création du conteneur. Les montants du [journal d’interruption](incomplete.csv) concernent uniquement les appels soldés. Le plafond de chaque série de cinq essais était de 1,15 USD, appels en attente compris.

### Transfert Git et DeepSWE

| Tomlkit, une tentative par variante | Appels | USD | Commits | Contrôles fonctionnels locaux |
|---|---:|---:|---:|---:|
| [22](extended22.csv) | 158 | 0,06166 | 0 | 0/12 |
| [23](extended23.csv) | 149 | 0,09217 | 0 | 0/12 |
| [25](git25.csv) | 232 | 0,10057 | 0 | 0/12 |

Les trois essais terminent avec des modifications locales non commitées. Les 964 tests de la base réussissent dans le deuxième environnement sur la base intacte. Aucune fonctionnalité nouvelle n’est livrée. Les douze contrôles indépendants servent au diagnostic. Ce ne sont pas les tests officiels de DeepSWE. Le rappel du candidat 25 après un contrôle réussi sur la dernière version ne suffit pas. L’arrêt pour absence de progression reste à traiter.

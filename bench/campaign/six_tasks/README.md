# Qwen4‑35B‑A3B sur six tâches de Terminal-Bench 2.1

**Bird réussit 11 des 12 essais communs, contre 10 en série 27.** Le coût par réussite passe de 0,01028 à 0,01963 USD, soit +90,9 %. Les deux tâches ajoutées apportent 6 réussites sur 6. Le résultat élargi est de **17/18 en local**, sans rang officiel.

![Réussites et coûts par version sur les tâches communes](progress.svg)

## Même périmètre et extension

| Indicateur | [26](../three26.csv) | [27](../three27.csv) | [32 · communes](trials.csv) | 32 · ajouts | 32 · total |
|---|---:|---:|---:|---:|---:|
| Essais réussis | 9/12 | 10/12 | 11/12 | 6/6 | 17/18 |
| Tâches réussies trois fois | 2 | 2 | 3 | 2 | 5 |
| Coût total en USD | 0,14005 | 0,10283 | 0,21588 | 0,02070 | 0,23658 |
| USD par essai | 0,01167 | 0,00857 | 0,01799 | 0,00345 | 0,01314 |
| USD par réussite | 0,01556 | 0,01028 | 0,01963 | 0,00345 | 0,01392 |
| Appels au modèle | 301 | 291 | 576 | 39 | 615 |
| Jetons en entrée et en sortie | 3 278 539 | 2 858 888 | 8 001 255 | 178 775 | 8 180 030 |
| Secondes par essai en moyenne | 201,6 | 155,9 | 265,9 | 42,8 | 191,5 |

| Tâche | 27 | 32 | Coût 32 en USD | Appels 32 par essai |
|---|---|---|---:|---|
| Annulation asynchrone | ✗ ✓ ✓ | ✓ ✗ ✓ | 0,10310 | 62, 109, 101 |
| Planning sous contraintes | ✓ ✓ ✓ | ✓ ✓ ✓ | 0,00704 | 5, 6, 7 |
| Requête SPARQL | ✓ ✓ ✗ | ✓ ✓ ✓ | 0,03961 | 107, 12, 17 |
| Base SQLite tronquée | ✓ ✓ ✓ | ✓ ✓ ✓ | 0,06613 | 67, 58, 25 |
| Filtrage de journaux | — | ✓ ✓ ✓ | 0,01763 | 6, 9, 4 |
| Synthèse des journaux par date | — | ✓ ✓ ✓ | 0,00307 | 8, 7, 5 |

Sur les quatre tâches communes, la différence de résolution est de 8,3 points. L’intervalle descriptif à 95 % va de 0,0 à 25,0 points. Les 256 tirages ordonnés rééchantillonnent les quatre tâches par paires en gardant les trois tentatives de chaque version. Cet intervalle ne tient pas compte du biais de sélection. Les séries ne partagent pas de graine aléatoire contrôlée.

L’indice relatif local donne **93,64 en série 27 et 84,29 en série 32**. Le calcul porte uniquement sur ces deux séries de douze essais. Il additionne 70 × taux de réussite / meilleur taux et 30 × coût minimal / coût par essai. Les deux tâches plus faciles ne participent pas au calcul. Les valeurs dépendent des versions incluses et de la facturation locale.

## Pourquoi le candidat reste expérimental

La série 32 gagne un essai SPARQL. Le coût augmente de 0,11305 USD sur les quatre tâches communes. L’annulation asynchrone absorbe à elle seule 272 des 576 appels et 0,10310 USD. Son deuxième essai atteint la limite de 900 s après 109 appels. La sortie du minuteur est enregistrée à 900,014 s. Les fichiers disponibles échouent aux tests. L’essai et son coût restent dans le calcul, sans relance. Les 17 autres essais terminent par une réponse et réussissent les contrôles.

La baisse de l’indice coût et qualité empêche de promouvoir le candidat tel quel. L’essai suivant doit conserver la capacité de travailler longtemps sur une correction utile tout en réduisant les vérifications répétitives. Le [plan des prochains panels](../doubling.md) fixe les six ajouts avant les nouveaux essais. Au terme de la série 32, le client distribué restait en série 31.

## Ce que mesure le test

Les [six tâches amont](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks) ont déjà servi au développement. Les quatre premières reprennent le [protocole corrigé](../repetitions.md). Chaque essai part d’un conteneur local sans réseau. Les tests de référence restent séparés de l’agent. Après la fin du travail, les fichiers sont figés, contrôlés puis évalués par pytest dans un autre conteneur. Les six états initiaux sans réponse échouent aux contrôles. Le chronomètre commence après l’initialisation du conteneur. La limite est de 900 secondes, sauf pour la planification sous contraintes qui dispose de 1 200 secondes.

Le candidat de la série 32 est figé sous `b0ee08e9c5512cc4eec416768a1f039185e6b1dd`. Les [décisions sur les avertissements de pytest](selection/README.md) sont testées séparément. Depuis la [série 27](https://github.com/dubrouarthur/Bird-Harness/tree/5933523), plusieurs mécanismes ont changé, dont les retours d’édition, le contrôle de livraison Git et le suivi des suites. Les mesures ne permettent pas d’attribuer l’évolution à un seul changement.

Le routeur Hugging Face a servi Qwen4‑35B‑A3B via Pearl Research, effort élevé, fenêtre de 1 048 576 jetons et plafond de 393 216 jetons par génération. Le catalogue annonçait FP8 au lancement de la série 32. Cette indication n’avait pas été contrôlée au lancement des séries 26 et 27. Les poids exacts, la charge et le cache ne sont pas certifiés identiques. Jusqu’à six processus en parallèle dans la série 32 et huit entre les deux séries antérieures. Le coût correspond à la somme des compteurs d’inférence reçus. Les réservations locales sont de 0,212 USD maximum par essai et de 1,30 USD par lot, avec une retenue de 0,170 USD par appel en vol et un minimum de 0,160 USD pour calculer la réserve d’un essai. Les séries précédentes n’avaient pas ce plancher.

## Comparaison avec les résultats publics

Les [25 références](counts.csv) de [Harness Hub v0.1.19](https://huggingface.co/spaces/harness-hub/harness-leaderboard) pour Qwen4‑35B‑A3B‑FP8 en effort élevé obtiennent 245/300 sur les quatre tâches communes et 142/150 sur les deux ajouts. La moyenne sur les six est de 86 %, contre 62,5 % sur les 87 tâches de Terminal-Bench. Sur ces six noms de tâches, Copilot CLI, mini-swe-agent et Zcode ont 18/18. La médiane est de 15/18.

Les images, le matériel, le relevé des coûts et la procédure diffèrent du système Harbor officiel. Ce lot couvre six des 195 tâches et aucun des 108 sujets DeepSWE 1.1. Pour ce modèle, **567 autres trajectoires** seraient nécessaires pour compléter un panel local de trois essais par tâche. Les 585 essais officiels restent à faire.

Le [protocole communautaire](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/community_light.json) comporte 411 essais sur trois autres modèles et coûte environ 35 USD selon ses auteurs, au-delà du budget de cette campagne. La qualification précède la campagne complète. Le [contrôle de financement](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community_eval.py#L30) de la version complète autofinancée exige 3 000 USD de fonds disponibles. Ce montant est une exigence de provision, sans préjuger du coût final.

## Recalcul

Depuis `bench/campaign`, les commandes suivantes contrôlent les métriques et reconstruisent le graphique. Les données publiées se limitent aux [mesures par essai](trials.csv), aux empreintes des manifestes et aux [références publiques](sources.csv). Elles permettent de recalculer les résultats et ne contiennent ni prompts ni solutions.

```bash
python -B -m six_tasks.summary
python -B six_tasks/verify.py
python -B -m unittest -q
```

Avec Internet, `python -B six_tasks/verify.py --online` contrôle les empreintes des 26 fichiers de référence et les 150 résultats par couple tâche et harnais.

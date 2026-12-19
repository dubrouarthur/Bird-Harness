# Qwen4‑35B‑A3B · échantillon aléatoire enregistré

**Cible minimale par itération** — 20 des 195 tâches du [classement de référence](https://huggingface.co/spaces/harness-hub/harness-leaderboard/tree/b440a1d965b6a02f991521321de96a6c56d5c76d), avec trois essais indépendants par tâche et par version. Départ sur Bird 0.1.4, effort élevé. La première mesure prévue utilise le fournisseur Pearl Research, différent de l’infrastructure du classement. Aucun rang officiel.

| Banc | Population | Tâches tirées | Part prévue | Essais prévus |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 87 | 9 | 10,34 % | 27 |
| DeepSWE | 108 | 11 | 10,19 % | 33 |
| Ensemble | 195 | 20 | 10,26 % | 60 |

Le [calendrier](schedule.csv) est fixé avant la première tentative de cette expérience. Le tirage est sans remise dans chaque banc. Une graine de 32 octets produite par le système a été enregistrée une seule fois dans [seed.txt](seed.txt). Le script classe les noms par empreinte de la graine, du banc et du nom de la tâche. Il ignore difficulté, coût, résultats publics, disponibilité de l’image et résultats précédents. Une tâche déjà vue en développement peut donc réapparaître. Aucun verdict antérieur n’est réutilisé. Le panel est conservé pour comparer les versions. Ce panel de développement public ne constitue pas un test aveugle.

**Décompte** — Une tâche est couverte lorsque les trois verdicts du vérificateur de référence sont disponibles. Chaque tableau doit séparer les réussites des essais notés, les tâches couvertes et la population. Un essai manquant, une erreur technique et une adaptation locale restent distincts d’un échec. Aucun remplacement en fonction du résultat ou de la difficulté. Une tâche bloquée reste inscrite. Le score de résolution global n’est calculé que lorsque les deux bancs sont complets sur ce tirage. Les taux de résolution des deux bancs ont chacun un poids de 50 %. L’indice de coût et résolution 70/30 est distinct et exige des coûts comparables.

Pour contrôler la [population figée](../coverage.csv), la graine et les 60 créneaux, exécuter `python3 -B bench/campaign/random20/draw.py` depuis la racine du dépôt. Le script ne lance aucune inférence.

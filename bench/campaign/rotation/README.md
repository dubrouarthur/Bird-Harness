# Rotation DeepSWE 1.1 sur Qwen4‑35B‑A3B

[Difficulté des deux groupes et des 108 tâches](difficulty.md) · [Résultats agrégés](difficulty.csv)

Le [calendrier de développement](schedule.csv) garde 11 tâches fixes à chaque étape et fait tourner les 97 autres sans remise. Chacune a trois tentatives prévues par étape où elle figure. La première étape conserve exactement les 66 tentatives DeepSWE du [tirage à 40 tâches](../random40/), dans le même ordre. La suite reprend la [graine initiale](../random20/seed.txt) et l’ordre du tirage, sans utiliser les scores ni la difficulté.

| Étape | Fixes | Nouvelles par étape | Tentatives par étape | Tâches distinctes cumulées |
|---|---:|---:|---:|---:|
| 1 | 11 | 11 | 66 | 22 |
| 2 | 11 | 13 | 72 | 35 |
| 3 | 11 | 13 | 72 | 48 |
| 4 à 8 | 11 | 12 | 69 | 60, 72, 84, 96, 108 |

Chaque étape couvre 20,37 à 22,22 % des 108 tâches. Les 555 tentatives prévues sur huit étapes incluent les répétitions du groupe fixe. Ce calendrier ne lance et n’autorise aucun essai. Les exclusions applicables sont conservées. Les créneaux manquants restent visibles, sans substitution ni score imputé.

Pour comparer deux versions, utiliser les mêmes tâches, les trois tentatives et les mêmes conditions d’exécution. Publier séparément le groupe fixe, les nouvelles tâches et les incidents. Le cumul de plusieurs versions ne constitue pas un score global pour une version donnée. Cette rotation publique sert au développement et ne confère aucun rang officiel.

Vérification hors ligne depuis `bench/campaign`

```sh
python -B -m rotation.schedule
python -B -m unittest rotation.test_schedule
```

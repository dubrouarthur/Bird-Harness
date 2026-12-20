# Extension du tirage Qwen4‑35B‑A3B

[Calendrier enregistré](schedule.csv) · [Mesures du groupe initial](../random20/scores.md)

Le tirage passe de 20 à 40 tâches sur 195. **Aucune note sur les 20 tâches ajoutées à la date de l’enregistrement.** Leurs noms sont fixés avant l’évaluation de la nouvelle version. Ce calendrier décrit le tirage brut et ne déclenche aucune exécution.

| Banc | Groupe initial | Ajout | Tirage total | Essais prévus |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 9 | 9 | 18/87 · 20,69 % | 54 |
| DeepSWE 1.1 | 11 | 11 | 22/108 · 20,37 % | 66 |
| Total | 20 | 20 | 40/195 · 20,51 % | 120 |

Le calendrier reprend à l’octet près les 60 premiers créneaux. Pour chaque banc, il prend les tâches suivantes dans l’ordre du [tirage initial](../random20/), sans changement de graine ni utilisation des résultats. Les essais 61 à 120 appartiennent à un groupe distinct. Ils ne remplacent aucun verdict ou incident. Chaque version doit obtenir trois verdicts indépendants sur une même tâche avant qu’elle entre dans la couverture complète. On publiera séparément les résultats du groupe initial, les résultats sur les tâches supplémentaires et les comparaisons à créneaux identiques.

Le tirage reste soumis aux règles de sécurité de l’environnement. Les positions 70, 74 et 79 et leurs répétitions sont exclues de l’exécution dans cet atelier. Aucune substitution, aucun résultat imputé. Le maximum réalisable ici est de 37 tâches sur 195 (18,97 %), soit 111 essais éligibles. Les essais de diagnostic et les contrôles synthétiques restent exclus du classement.

Depuis `bench/campaign`, vérifier le calendrier et ses invariants hors ligne avec

```sh
python -m random40.expansion
python -m unittest random40.test_expansion
```

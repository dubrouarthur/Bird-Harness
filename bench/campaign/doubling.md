# Élargissement du panel Qwen4‑35B‑A3B

À partir de la série 32, chaque itération vise deux fois plus de tâches distinctes, dans la limite de 195. Les trois tentatives sont répétées pour chaque nouvelle révision. Le nombre cible et le nombre réellement noté restent séparés.

| Tâches prévues | Terminal-Bench 2.1 | DeepSWE 1.1 | Essais par modèle et niveau d’effort |
|---:|---:|---:|---:|
| 6 | 6 | 0 | 18 |
| 12 | 12 | 0 | 36 |
| 24 | 12 | 12 | 72 |
| 48 | 22 | 26 | 144 |
| 96 | 43 | 53 | 288 |
| 192 | 86 | 106 | 576 |
| 195 | 87 | 108 | 585 |

Le [panel de 12](twelve/README.md) conserve les six tâches de la [série 32](six_tasks/README.md). Il ajoute ajustement de spectres, fusion de modifications, expressions régulières pour les échecs, composition LaTeX, calcul de valeur propre et programmation C/Python. Ces tâches ont déjà servi au développement. Les étapes suivantes réutilisent l’ordre déterministe par strate de l’[inventaire](expansion.py). L’[ordre des 195 tâches](doubling.csv) est fixé avant la prochaine évaluation. L’ancien panel de 18 tâches avec une tentative conserve son historique séparé.

Comparer d’abord les tentatives des tâches communes, puis présenter les ajouts à part. La note finale de résolution donne le même poids aux deux familles. Quand une famille manque, aucune moyenne générale n’est calculée. Un dépassement de temps n’est jamais une réussite. Une erreur d’infrastructure laisse le panel incomplet. Les réservations de budget, les limites d’exécution et la disponibilité des environnements peuvent empêcher de terminer un palier. Le générateur n’engage aucune dépense.

Depuis ce répertoire, afficher le [prochain lot de 24 tâches](next24/README.md) avec `python -B doubling.py --size 24`. Vérifier une série avec `python -B doubling.py --size 12 --results twelve/trials.csv`. Le contrôle refuse les doublons, les tâches extérieures et le mélange de candidats ou de configurations. Un lot incomplet renvoie un code de sortie non nul. Il ne valide ni le contenu des solutions ni une inscription officielle.

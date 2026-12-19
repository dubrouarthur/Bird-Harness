# Itération 34 · quand changer de stratégie

La [série 33](../twelve/README.md) établit le point de départ sur le terminal. La [comparaison publique](../next24/comparison.md) couvre les 24 tâches du panel élargi. Les comparaisons ci-dessous servent à choisir les changements à tester. La version distribuée reste la 0.1.3.

## Le nombre d’appels dépend du problème

Chaque cellule donne les réussites sur trois tentatives, puis le total d’appels au modèle. Ce sont trois exemples choisis après examen des résultats. Les 12 tâches et les 25 références sont disponibles dans les [mesures publiques](../twelve/references/task_metrics.csv) et les [mesures locales de Bird](../twelve/by_task.csv).

| Tâche | Bird 33 en local | Copilot CLI | mini-swe-agent | Codex |
|---|---:|---:|---:|---:|
| Récupération SQLite | 1/3 · 124 | 3/3 · 42 | 3/3 · 32 | 3/3 · 46 |
| Mise en page LaTeX | 1/3 · 165 | 3/3 · 57 | 2/3 · 137 | 2/3 · 85 |
| Expressions régulières et échecs | 0/3 · 35 | 0/3 · 9 | 2/3 · 374 | 2/3 · 365 |

La différence de contrôle des coûts importe ici. Les trois tentatives de Bird sur le dernier problème ont épuisé la capacité à réserver un nouvel appel. Sur SQLite un instantané accepté par le vérificateur a été arrêté par la même règle. Les résultats restent inchangés. La [simulation de réservation](reserve/README.md) évalue un plafond de sortie adaptatif pour des expériences locales séparées. Elle conserve une réserve pour le prix entier des entrées. Le protocole à limite fixe reste distinct.

Les [sources examinées](../../../docs/prior-art.md) documentent la conservation des diagnostics chez mini-swe-agent, celle des messages récents chez Codex et OpenCode, et la détection de cycles chez OpenHands. Les chiffres de Copilot décrivent un résultat observable. Ils ne permettent pas de connaître son mécanisme interne.

## Un rappel quand une correction laisse échouer la même assertion

Le premier prototype repérait les noms de tests en échec après changement de révision. Il pouvait suggérer de changer de méthode quand une nouvelle assertion venait en fait d’être atteinte. Le prototype révisé repart de la version 0.1.3, sans les deux rappels expérimentaux de la série 33. Il compare le dossier, le lanceur, les noms de tests, la ligne source et l’emplacement de l’assertion. Il conserve des empreintes en mémoire et au plus un rappel par tour. Une réussite complète dans ce dossier efface le signal. Le rappel ne valide rien et ne lance aucune commande.

| Diagnostic sur les mêmes scénarios | 0.1.3 | Premier prototype | Prototype révisé |
|---|---:|---:|---:|
| Rappels ciblés observés | 0/11 | 11/11 | 11/11 |
| Rappels indus | 0/17 | 5/17 | 0/17 |

Les [28 scénarios de développement](paired.csv) contiennent de vraies modifications de fichiers et des exécutions de pytest avec un modèle simulé. Le comptage vise le nouveau rappel précis, indépendamment des autres conseils déjà présents. Le pilote choisit à l’avance les actions. La version 0.1.3 et le prototype révisé consomment chacun 222 tours et 190 appels d’outils sur ces scénarios. Les extensions du panel ont servi à corriger le prototype. Ce résultat ne mesure donc ni la généralisation ni un gain de résolution sur Qwen.

## Prochain test

Comparer séparément la détection d’échecs récurrents et la réservation adaptative, à tâches, prix, modèle et effort identiques. Mesurer aussi la réussite de la première correction, les appels après le premier échec, les tests encore ouverts et le coût complet. Un rappel pertinent n’implique pas que le modèle sache appliquer la correction.

La commande `python3 -B verify.py` dans ce dossier recalcule les agrégats publiés hors ligne. Les prototypes ne sont pas inclus dans le paquet distribué.

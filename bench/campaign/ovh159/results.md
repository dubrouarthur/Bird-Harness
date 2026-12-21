**DeepSWE 1.1 · Qwen4-35B-A3B · effort élevé**

H159 a reçu 0/11 verdicts sur le tirage. Premiers essais communs sur 0/108 tâches.
Comparaison en attente.

| N° | Verdict H159 | Appels | USD | Correctif en octets |
|---:|---|---:|---:|---:|
| 3 | Sans verdict | — | — | — |
| 4 | Sans verdict | — | — | — |
| 7 | Sans verdict | — | — | — |
| 9 | Sans verdict | — | — | — |
| 10 | Sans verdict | — | — | — |
| 12 | Sans verdict | — | — | — |
| 14 | Sans verdict | — | — | — |
| 15 | Sans verdict | — | — | — |
| 17 | Sans verdict | — | — | — |
| 18 | Sans verdict | — | — | — |
| 19 | Sans verdict | — | — | — |

## Quand les autres harnais commencent-ils à modifier le code ?

| Harnais | Verdict | Essais | Premier tour avec édition, médiane | Après 20 | Après 40 | Après 60 |
|---|---|---:|---:|---:|---:|---:|
| OpenHands SDK | Succès | 23 | 26 | 15 | 5 | 1 |
| OpenHands SDK | Échec | 10 | 34,5 | 7 | 5 | 0 |
| mini-swe-agent | Succès | 16 | 16 | 5 | 0 | 0 |
| mini-swe-agent | Échec | 17 | 25 | 11 | 0 | 0 |

Les colonnes après 20, 40 et 60 comptent les essais dont la première édition observée arrive après ce nombre de tours d’outils. Les trois tentatives sont incluses. Un tour peut regrouper plusieurs outils. Les appels du fournisseur peuvent aussi contenir du texte seul. Ces deux unités ne sont donc pas interchangeables.

## À tâche identique, quel rythme distingue les réussites des échecs ?

Pour chaque harnais, on garde les tâches qui ont au moins un succès et un échec parmi les trois tentatives. On calcule les deux moyennes au sein de chaque tâche, puis la moyenne sur les tâches avec le même poids pour chacune. Les colonnes indiquent le rang moyen du premier tour observé pour chaque action.

| Harnais | Tâches mixtes | Action | Succès | Échec | Plus tôt en cas de succès |
|---|---:|---|---:|---:|---:|
| OpenHands SDK | 9 | Édition | 31,17 | 36,17 | 6/9 |
| OpenHands SDK | 9 | Test sans édition simultanée | 54,11 | 48,83 | 2/9 |
| mini-swe-agent | 6 | Édition | 18,83 | 17,67 | 1/6 |
| mini-swe-agent | 6 | Test sans édition simultanée | 28,83 | 38,75 | 5/6 |

Le premier test repéré arrive en moyenne plus tard dans les réussites d’OpenHands et plus tôt dans celles de mini-swe-agent. Les séries portent sur des tâches en partie différentes. Elles ne permettent ni de fixer un délai universel ni de déduire qu’un test précoce cause un succès. La détection repose sur les catégories d’outils et de commandes du [relevé public](../random20/events121.py).

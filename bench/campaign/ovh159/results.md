**DeepSWE 1.1 · Qwen4-35B-A3B · effort élevé**

H159 a reçu 7/11 verdicts sur le tirage. Premiers essais communs sur 7/108 tâches.

| Harnais | Résolues | Appels modèle | Inférence USD |
|---|---:|---:|---:|
| H159 | 0/7 | 1606 | 0.612279 |
| H147 | 1/7 | 1259 | 0.438704 |
| H117 | 3/7 | 1499 | 0.738778 |
| OpenHands SDK | 6/7 | 776 | 0.311916 |
| mini-swe-agent | 3/7 | 635 | 0.198541 |

Les totaux excluent l’hébergement et les essais sans paire. Bird utilise Pearl Research. La parité FP8 reste à confirmer. Hors classement officiel.

Tous verdicts H159 confondus, y compris les tâches sans paire, 0/7 résolues, 1606 appels et 0.612279 USD hors hébergement.

| N° | Verdict H159 | Appels | USD | Correctif en octets |
|---:|---|---:|---:|---:|
| 3 | Sans verdict | — | — | — |
| 4 | Sans verdict | — | — | — |
| 7 | Échec | 137 | 0.065462 | 39524 |
| 9 | Échec | 257 | 0.106927 | 0 |
| 10 | Sans verdict | — | — | — |
| 12 | Échec | 303 | 0.114166 | 0 |
| 14 | Échec | 118 | 0.038468 | 51572 |
| 15 | Échec | 255 | 0.095127 | 53650 |
| 17 | Échec | 386 | 0.150219 | 28366 |
| 18 | Sans verdict | — | — | — |
| 19 | Échec | 150 | 0.041910 | 20246 |

## Inférence observée en dehors du score

Dernier compteur cumulé par essai, hors hébergement. Un incident remplace le relevé précédent. Une exécution partielle donne un minimum. [Relevés](incomplete.json)

| N° | Source | Appels | USD |
|---:|---|---:|---:|
| 4 | Incident | 332 | 0.210326164 |

**H159** · 332 appels sans note (0.210326164 USD). Total observé avec les essais notés **0.822604840 USD**. Les [essais natifs des témoins](provider.md) sont comptabilisés séparément.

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

# DeepSWE · Quand un seul harnais réussit

Sur les 108 tâches du premier essai Qwen4-35B-A3B à effort élevé, OpenHands SDK en résout 61 et mini-swe-agent 55. Les compteurs ci-dessous viennent de 216 trajectoires publiques. Chaque cellule donne OpenHands puis mini.

| Résultat des deux harnais | Tâches | Tâches avec suite après la dernière édition | Tâches avec revue Git après la dernière édition | Intervalles avec test entre deux éditions, médiane | Appels, médiane |
|---|---:|---:|---:|---:|---:|
| OpenHands seul | 23 | 18 / 12 | 20 / 22 | 5 / 2 | 109 / 71 |
| mini seul | 17 | 11 / 14 | 10 / 17 | 5 / 3 | 86 / 73 |
| Les deux | 38 | 29 / 28 | 37 / 37 | 4 / 3 | 101,5 / 67 |
| Aucun | 30 | 16 / 20 | 25 / 29 | 4 / 2 | 118,5 / 86,5 |

Sur les 23 succès propres à OpenHands, celui-ci lance une suite après sa dernière édition dans 18 cas, mini dans 12. Sur les 17 succès propres à mini, le sens s’inverse (11 contre 14). Les deux harnais vérifient aussi des tâches qu’ils ratent. Pour Bird, l’hypothèse à tester est de repérer une vérification invalidée par une édition ultérieure et de relancer uniquement le contrôle concerné.

Le nombre brut de tours ne donne pas une règle d’arrêt. OpenHands effectue davantage d’appels médians dans les quatre groupes. Ces groupes sont constitués après observation du résultat. Un indice de test ne prouve ni son exécution complète, ni sa couverture, ni son succès.

Le [contrôle de fin d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/critic_mixin.py#L76-L137) peut proposer une reprise bornée. Sa présence dans le code ne démontre pas son activation lors des essais du Hub.

[Source et limites des compteurs](peer_phases.md) · [Données](peer_phases.csv) · [Calcul](view162.py)

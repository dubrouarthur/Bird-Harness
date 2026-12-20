# Bird · Vérifier les comportements et récupérer après un refus

Relevé de développement du 20 décembre 2026. **Aucun rang officiel.** Qwen4-35B-A3B sur Pearl, effort élevé. La révision exacte des poids et le serveur FP8 du Hub ne sont pas attestés identiques. Les premiers essais portent sur un tirage fixe de 11 tâches parmi 108. H115 et la reprise FastAPI de H117 exploitent des tâches déjà observées. H117 reprend les onze tâches du tirage. Les prix mentionnés concernent uniquement l’inférence.

## Ce qui a changé

- **[H114](diagnostic114.md)** a résolu eicrud lors du [premier essai](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f5) puis du [diagnostic séparé](https://huggingface.co/jobs/adubrou/6b2835edb24e6835cb5c8a2a). Les deux ont réussi 14/14 nouveaux tests et 168/168 anciens. Le premier a coûté 310 appels et 0,0934 USD. Le second ne compte pas comme un nouvel exercice.
- **[H115 sur FastAPI](https://huggingface.co/jobs/adubrou/6b283b12b24e6835cb5c8dc9)** a réussi 137/137 nouveaux tests et 3 134/3 134 anciens en 345 appels pour 0,1223 USD. H114 en avait manqué huit en 148 appels. Le marqueur du conseil de comparaison n’a pas été observé. On ne peut pas attribuer le succès à ce conseil. Les 26 entrées de contrôle restées ouvertes concernaient des états antérieurs. Cette différence entre le registre interne et le correcteur externe mérite un suivi séparé.
- **[H116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9)**, [3 673 tests](https://huggingface.co/jobs/adubrou/6b283e231ba84414f287f6a5), rend navigables les diagnostics en couleur, convertit les positions en octets vers les décalages de caractères et propose un contre-exemple après modification sans mesure initiale. Un ancien succès reste périmé. Sur [FastAPI](https://huggingface.co/jobs/adubrou/6b283f61b24e6835cb5c916b), cinq lots mixtes refusés, 14 appels, aucune écriture. Ce zéro reste enregistré.
- **[H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa)**, [3 677 tests réussis](https://huggingface.co/jobs/adubrou/6b284151b24e6835cb5c9322), expérimente une reprise limitée à la lecture quand le lot rejeté mélange lecture et commande. Le modèle reformule sa demande. Aucun préfixe du lot refusé n’est joué. Les quatre simulations échouaient sur H116. Les 74 tests ciblés passent après modification. Un test simulé n’est pas une réussite DeepSWE. Les quatre lots du tirage sont [1](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa70), [2](https://huggingface.co/jobs/adubrou/6b2842871ba84414f287fa72), [3](https://huggingface.co/jobs/adubrou/6b2842881ba84414f287fa74), [4](https://huggingface.co/jobs/adubrou/6b2842891ba84414f287fa76).

## Points de comparaison

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/definition.py#L177-L199) distingue le statut de la commande de son affichage. [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L113-L126) garde les extrémités d’une longue sortie. Bird ajoute un accès direct aux diagnostics masqués, sans nouvelle exécution. Le [guide de revue DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/.agents/skills/dsh-code-review/SKILL.md#L54-L66) motive une expérience avec un cas réel et un cas voisin négatif. Un mécanisme documenté ne prouve pas son activation lors du classement.

Le [premier lot Go](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad) a échoué avant l’agent sur kgateway en voulant vérifier la chaîne de compilation. Pour la [reprise](https://huggingface.co/jobs/adubrou/6b283ec4b24e6835cb5c90e3), le préparateur copie aussi le point de contrôle de la base de sommes Go. La vérification hors ligne des modules et Go 1.26.1 ont abouti. Le correctif rendu a ensuite échoué sur les deux nouveaux tests et préservé les 214 anciens. La machine agent et le correcteur restent hors Internet, avec boucle locale. Une erreur de préparation n’est jamais convertie en échec ou réussite de l’agent.

Recalculer les tableaux avec `python -B coverage116.py`. Les sources sont les [profils d’actions](action-profile.csv), les [verdicts](receipts89.json) et les témoins publics contrôlés par empreinte. Les résultats d’un unique essai sont très sensibles à la trajectoire.

## Retester le comportement pendant les modifications

Sur les 96 trajectoires publiques réussies, 49 présentent une première suite repérée après la première édition et une suite après la dernière édition. Une comparaison exigeant une mesure avant écriture ne couvre donc pas tous ces parcours.

Pour chaque couple harnais et tâche ayant à la fois des réussites et des échecs parmi ses trois essais, on soustrait la moyenne des échecs de celle des réussites. Chaque couple a le même poids.

| Mesure | Plus lors des réussites | Égalité | Moins | Écart médian | Écart moyen |
|---|---:|---:|---:|---:|---:|
| Tours avec signature de test | 25/33 | 0 | 8 | +2.5 | -1.4 |
| Appels | 17/33 | 0 | 16 | +0.5 | -8.9 |
| Tours de revue | 18/33 | 3 | 12 | +0.5 | +0.9 |
| Tours avec édition | 21/33 | 1 | 11 | +2.0 | +2.5 |

Les catégories sont des indices lexicaux. Elles ne prouvent ni l’exécution ni la couverture d’un cas distinct. Les valeurs extrêmes modifient la moyenne. Plusieurs catégories ont été examinées après observation des résultats. Aucune conclusion causale.

## Premiers essais par tâche

Chaque cellule indique les nouveaux tests réussis, les anciens tests préservés et le verdict. La note porte sur la tâche entière. Les tirets indiquent l’absence de verdict. H115 vise trois cas de développement sélectionnés sur les échecs de H114.

| Tâche | H114 | H115 | H116 | H117 | Réussites publiques au même essai |
|---|---|---|---|---|---:|
| boa-hierarchical-evaluation-cancellation | — | — | — | — | 16/25 |
| koota-pair-relation-tracking | — | — | — | — | 12/25 |
| bandit-structured-nosec-directives | 67/69 · 282/282 · nouveaux tests incomplets | — | — | — | 4/25 |
| clack-async-autocomplete-options | 65/82 · 643/643 · nouveaux tests incomplets | — | — | — | 5/25 |
| sqlite-utils-safe-import-checkpoints | — | — | — | — | 16/25 |
| eicrud-keyset-pagination-cursor | 14/14 · 168/168 · résolu | — | — | — | 13/25 |
| kgateway-consistent-hash-policy | 0/2 · 214/214 · nouveaux tests incomplets | — | — | — | 12/25 |
| fastapi-deprecation-response-headers | 129/137 · 3134/3134 · nouveaux tests incomplets | 137/137 · 3134/3134 · résolu | 0/137 · 3134/3134 · diff vide | — | 17/25 |
| python-statemachine-state-data-scoping | 45/72 · 1286/1286 · nouveaux tests incomplets | — | — | — | 5/25 |
| ofetch-per-origin-circuit-breaker | 39/47 · 13/13 · nouveaux tests incomplets | — | 0/47 · 13/13 · diff vide | — | 19/25 |
| task-task-graph-export | 19/20 · 17/17 · nouveaux tests incomplets | — | — | — | 21/25 |

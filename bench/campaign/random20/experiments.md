# DeepSWE 1.1 · pourquoi un correctif peut disparaître

[Résultats du tirage de 20 tâches](scores.md) · [Contrôles de livraison](git-delivery.csv) · [Essais supplémentaires](pilots.csv)

Le vérificateur compare le commit initial au dernier commit. Un fichier modifié uniquement dans le répertoire de travail ne lui parvient pas. Une différence Git vide peut aussi signifier que le modèle n’a jamais produit le changement demandé.

## Le test indépendant de Git

Le 19 décembre 2026, sur les onze images de dépôts du tirage, Bird a essayé de remettre le même petit fichier synthétique dans un répertoire initialement propre. Chaque essai utilise une machine neuve. Ces contrôles ne résolvent aucune tâche et n’utilisent aucun modèle.

| Contrôle | Résultat |
|---|---:|
| Identité Git utilisable au démarrage | 0/11 |
| Fichier ajouté à l’index | 11/11 |
| Commit ordinaire sans identité | 0/11 |
| Commit avec une identité limitée à la commande Git, changement retrouvé | 11/11 |
| Série 49, commande ordinaire passée par la boucle avec un modèle simulé, changement retrouvé | 11/11 |
| Configuration de départ conservée après la série 49 | 11/11 |

La série 49 fournit une identité technique temporaire dans le processus isolé quand la tâche demande un commit et que le dépôt est propre. Elle laisse intactes les identités configurées. Elle ne décide pas de créer un commit, de choisir les fichiers ou de publier des modifications. Le test vérifie la présence du texte attendu dans la différence binaire. Les essais Qwen doivent déterminer si l’agent remet des corrections utilisables. L’absence d’identité ne suffit pas à expliquer chaque échec.

## Comparaisons avec Qwen4‑35B‑A3B

Les pilotes sont des diagnostics ciblés. Ils n’ajoutent aucun point au tirage, y compris lorsqu’un dépôt est commun. Le [CSV](pilots.csv) réunit les tentatives terminées, y compris les incidents. Les cellules vides désignent une mesure indisponible. Les frais des créneaux interrompus restent comptés. Les temps sont en secondes et les montants d’inférence en dollars américains. Les variantes utilisent l’effort élevé, Pearl Research et les vérificateurs de la série 35. Les essais des séries 46, 47 et 49 comparent Koota (relations), Bandit (directives en Python) et Eicrud (pagination). Les trois tâches font partie de DeepSWE.

| Série | Changement évalué | Limite observée ou question à vérifier |
|---|---|---|
| 40 | Demande de reprise après deux lots invalides | Trois correctifs vides sur Koota. |
| 41 | Reconnaissance de variantes non ambiguës du format des éditions | Le correctif de 184 octets sur Task n’a satisfait aucun des vingt nouveaux contrôles. |
| 42 | Rappels en cas de répétitions | Tests simulés uniquement. |
| 43 | Possibilité de terminer un commit explicitement demandé après examen du diff | Neuf simulations de remise réussies, deux échecs sur Koota. |
| 44 et 45 | Lecture par plage de lignes et reconnaissance des extraits de code nouveaux | Les trois essais Koota de la série 45 échouent. |
| 46 | Nouvelle demande ciblée après deux lots rejetés sans exécution | Sur Koota, 106 appels, modifications non enregistrées et correctif vide. |
| 47 | Un outil de commande, échéance externe et contrôle des répétitions, sans couper les commandes après huit lectures | Sur Koota, 263 appels et correctif vide. Le changement de protocole et celui du compteur sont évalués ensemble. |
| 48 | Alerte de régression si un même test passait avant modification | Vingt exécutions locales réelles avec Node et pytest. Aucun point de classement. |
| 49 | Identité Git limitée au processus, isolée des autres changements expérimentaux | Vérification de la remise et de la qualité par les tests externes. |

Sur le créneau 50 de SQLite, la version évaluée en série 35 conserve 375 des 1 038 tests existants et échoue aux 60 nouvelles exigences. Sur une machine neuve sans correction, le même vérificateur conserve les 1 038 tests et échoue aux 60 nouvelles exigences. Réussir un commit ne garantit donc pas la qualité du travail.

## Références de conception

- [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/models/utils/actions_toolcall.py#L11-L76) expose un outil de commande. Son [contrôleur](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L96-L116) détecte les erreurs de format successives.
- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/utils.py#L125-L234) normalise des valeurs selon le type attendu. Bird rejette les lots dont une opération reste ambiguë.
- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/2f97f60455605e915b8176d9170cae337bfedcc6/packages/guard/repeat-tool-reminder/src/index.ts#L36-L53) introduit des avertissements pour les appels répétés. Une lecture nouvelle ne se traite pas comme un nouvel essai du même appel.

La prochaine comparaison sur d’autres modèles attend une version stable et une première place démontrée sur un critère comparable de Qwen. L’ordre prévu commence par DeepSeek‑V4.1‑Flash en effort élevé, puis faible, puis GLM‑5.3‑Flash. Les niveaux d’effort sont des configurations distinctes du même modèle.

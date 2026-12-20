# Où Bird perd les tâches DeepSWE

**Sur huit premiers essais, six échecs.** Quatre correctifs arrivent avec un arbre propre et échouent aux nouvelles exigences. Deux autres essais s’arrêtent avec du travail en dehors du commit. Même si la livraison Git suffisait à récupérer ces deux tâches, Bird atteindrait 4/8 sur cet échantillon, contre 7/8 pour OpenHands SDK et 6/8 pour DeepSeek Harness.

## Comparer à périmètre fixe

Photographie du 20 décembre 2026. Qwen4-35B-A3B, huit tâches communes sur les 108 du Hub (7,4 %), essai 1 uniquement. Les huit numéros restent fixes pour cet audit. Les reprises et les tâches sans verdict au moment du relevé restent séparées. Voir le [tableau recalculé](audit110.md) pour les dernières mesures, les exclusions réseau et les 25 références. Les points de terminaison et l'accès réseau historique peuvent différer. Il s’agit d’un diagnostic local, sans classement officiel.

Les deux colonnes de tests indiquent le nombre de tests réussis sur le total. La réussite exige tous les nouveaux tests et tous les anciens. Le reliquat indique les fichiers modifiés hors index puis les fichiers non suivis. Aucun fichier dans l’index à la collecte sur ces huit essais.

| Tâche et journal Bird 107 | Nouveaux | Anciens | Octets du diff | Reliquat | Appels Bird | Appels OpenHands SDK et verdict |
|---|---:|---:|---:|---:|---:|---:|
| [4 · koota-pair-relation-tracking](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac) | 0/38 | 172/172 | 28956 | 6 + 1 | 612 | 179 · réussi |
| [7 · bandit-structured-nosec-directives](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac) | 0/69 | 282/282 | 0 | 3 + 1 | 72 | 81 · échec |
| [9 · clack-async-autocomplete-options](https://huggingface.co/jobs/adubrou/6b2821ef1ba84414f287e2c1) | 66/82 | 643/643 | 45672 | 0 + 0 | 234 | 79 · réussi |
| [10 · sqlite-utils-safe-import-checkpoints](https://huggingface.co/jobs/adubrou/6b2821dfb24e6835cb5c78ac) | 51/60 | 1038/1038 | 64208 | 0 + 0 | 302 | 131 · réussi |
| [14 · kgateway-consistent-hash-policy](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9) | 0/2 | 214/214 | 54680 | 0 + 0 | 232 | 179 · réussi |
| [15 · fastapi-deprecation-response-headers](https://huggingface.co/jobs/adubrou/6b2821eeb24e6835cb5c78b9) | 137/137 | 3134/3134 | 62791 | 0 + 0 | 167 | 70 · réussi |
| [17 · python-statemachine-state-data-scoping](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dffd) | 63/72 | 1286/1286 | 52395 | 0 + 0 | 303 | 178 · réussi |
| [19 · task-task-graph-export](https://huggingface.co/jobs/adubrou/6b281d761ba84414f287dff9) | 20/20 | 17/17 | 32788 | 0 + 0 | 271 | 80 · réussi |

Bird 107 réussit 2/8, Bird 86 0/8. Sur ce sous-ensemble, Bird 107 utilise 2 193 appels pour 794 472 jetons générés, OpenHands SDK 977 pour 805 692. Cela représente 2,24 fois plus d’allers-retours chez Bird pour un volume de sortie voisin. Les compteurs de fournisseurs différents sont indicatifs. Un appel plus long ne garantit rien. [Mesures publiques](public110.csv) · [Calcul](compare110.py) · [Mesures Bird](receipts89.json).

## Trois erreurs distinctes

1. **Le banc peut rejeter un correctif juste.** Sur ofetch, la référence réussit 47/47 nouveaux tests avec et sans TCP local. Sur les tests existants elle passe de 8/13 à 13/13 en autorisant uniquement la boucle locale. Le verdict s’inverse. Pour eicrud, il faut aussi vérifier le commit initial abrégé de la branche et autoriser la base locale. Le [contrôle sur 11 tâches](audit110.md) utilise pour chacune la référence et un diff vide. Ces 22 essais vérifient le banc. Ils ne mesurent pas Bird. La reprise ofetch de Bird 107 reste à 46/47 et 13/13, soit un échec.
2. **L’agent peut écrire sans livrer.** Le [collecteur de Koota](https://github.com/datacurve-ai/deep-swe/blob/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks/koota-pair-relation-tracking/task.toml#L31-L34) compare le commit initial à HEAD. Sur Koota, premier commit observé à l’appel 302, écriture réussie encore à 548, arrêt à 612. Les sept fichiers restants ne permettent pas de conclure que les intégrer aurait réparé la tâche. Sur Bandit, le diff est vide. Ces deux essais s’arrêtent pour absence de progrès. La valeur initiale `git: clean` décrit la première lecture Git. Utiliser `dirty` et `tree_counts` à la collecte pour connaître l’état final.
3. **Un correctif propre peut être fonctionnellement incomplet.** Il manque 16 tests sur Clack, neuf sur sqlite-utils, deux sur kgateway et neuf sur python-statemachine. Pour kgateway le lot porte un statut d’erreur à cause d’une autre tâche. Le verdict individuel de kgateway est pourtant complet. Le traceur y relève quatre erreurs de l’outil de commit, puis un commit réussi et 54 680 octets collectés. Les 214 anciens tests passent et aucun des deux nouveaux. Résoudre le transport Git seul ne valide donc pas la fonctionnalité.

## Deux arrêts différents sur eicrud

Les deux reprises 52 utilisent la même révision, le réseau local seul et le collecteur du banc. Elles restent hors du calcul ci-dessus.

- [Bird 107](https://huggingface.co/jobs/adubrou/6b282a79b24e6835cb5c80f3) effectue 275 appels et 34 écritures réussies. Deux propositions de commit sont invalides. La boucle s’arrête sur un lot refusé et remet zéro octet. Six fichiers modifiés et deux non suivis restent sur place. Verdict 0/14 nouveaux, 168/168 existants. La trace historique ne contient pas la cause précise du rejet des arguments.
- [Bird 112](https://huggingface.co/jobs/adubrou/6b282cd3b24e6835cb5c8304) effectue 469 appels et 11 écritures réussies. Dernière écriture enregistrée à 329, dernier appel ressemblant à un test à 336, première revue à 459. Le modèle a encore effectué 140 appels après cette écriture. Aucun commit observé, 14 rappels d’inspection et arrêt pour absence de progrès. Le diff fait zéro octet et cinq fichiers modifiés restent hors index. Le correcteur indépendant valide 0/14 nouveaux tests et 168/168 anciens. La correction du décodage de commit n’intervient pas quand le modèle ne propose aucun commit.

Point de mesure à conserver pour l’itération suivante, le délai entre la dernière écriture, le premier contrôle utile et la revue du diff. Déclencher plus tôt une revue en lecture seule quand les inspections n’apportent plus de lignes utiles. Comparer à configuration constante avec la stratégie actuelle. Aucun ajout automatique des fichiers non suivis.

## Ce que les autres font et ce qu’on a vérifié

Les [traces publiques d’actions](action-profile.csv) donnent sur Koota, au premier essai, une dernière édition détectée à 184 puis un dernier commit à 190 sur 194 appels pour DeepSeek Harness. OpenHands SDK édite encore à 174, dernier commit à 176 sur 179. Sur eicrud, les couples dernière édition et dernier commit sont respectivement 100 et 104 sur 108, puis 99 et 105 sur 109. Ces quatre trajectoires réussissent. Les deux harnais échouent sur Bandit malgré des commits tardifs. Ces repères, extraits par motifs, ne suffisent pas à établir une causalité.

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/terminal/terminal_session.py#L247-L275) distingue l’absence de code de retour de la troncature du texte et [évite les options globales du shell persistant](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/descriptions.py#L12-L16). [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/terminal/terminal-bash/src/session.ts#L517-L529) attend la fin de la sortie et stocke le statut du processus séparément. Ces mécanismes ont motivé un test spécifique à Bird. Ils ne démontrent pas que les concurrents résolvent le même cas de pipeline.

Dans la télémétrie, `test_with_pipe` détecte des textes de commande contenant une barre verticale, y compris dans une expression régulière. Sur eicrud 107 les 100 occurrences ne prouvent donc pas 100 erreurs. `piped_check_prompt: 71` indique le tour du rappel. Les 41 contrôles périmés sur 42 portent sur des états antérieurs du projet. Une modification légitime peut également les périmer.

## Bird 113 et reproduction locale

[Diff entre 112 et 113](https://github.com/dubrouarthur/Bird-Harness/compare/8f62021846584238496f84fe01b374a7e4b21ca4...c54d7af927f25a40891dbd6c564c9d797e7f4f42) · [Script de reproduction](replay113.py)

Depuis la racine d’une copie de chaque révision, avec Python 3.11 ou supérieur, Bash, le groupe de dépendances de test et pytest dans le PATH, exécuter `python -B - < /chemin/vers/replay113.py`. Le script imprime le chemin du module importé. Le test utilise un répertoire temporaire par cas, une assertion fausse puis une vraie, chacune exécutée avec et sans `2>&1 | tail -1`.

| Vérification locale avec pytest | Bird 112 | Bird 113 |
|---|---|---|
| Assertion fausse, dernière ligne seule | sortie 0, indéterminé | sortie 1, échec |
| Même assertion fausse sans filtre | sortie 1, échec | sortie 1, échec |
| Assertion vraie, dernière ligne seule | indéterminé | indéterminé |
| Même assertion vraie sans filtre, même état | ancien contrôle toujours ouvert | succès confirmé |

Bird 112 n’accordait pas de réussite sur l’assertion fausse. Il perdait le signal d’échec. La 113 applique `pipefail` dans un shell dédié pour les commandes de test reconnues avec un seul filtre final `tail` littéral. Elle ne modifie pas les chaînes arbitraires, les filtres `head` ou les pipelines complexes. La réconciliation exige la commande exacte sans filtre, un résumé complet reconnu, le même répertoire et la même révision. Elle ne supprime pas un échec existant. Après un premier commit confirmé, une nouvelle écriture suivie d’une confirmation Git de modifications restantes peut déclencher une alerte unique, sans créer de commit.

Sur les 37 cas de régression ajoutés, Bird 112 en réussit 25 et Bird 113 les 37. Les douze écarts portent sur huit lanceurs de tests simulés, trois contrôles non résolus et un cas Git réel. Le script ci-dessus ajoute une reproduction avec un vrai processus pytest. [Suite complète](https://huggingface.co/jobs/adubrou/6b28303bb24e6835cb5c855a) de la 113, 3 578 tests réussis. L’[essai de Bird 113 sur eicrud](https://huggingface.co/jobs/adubrou/6b283152b24e6835cb5c8666) est une reprise diagnostique distincte. Aucun gain sur DeepSWE ne se déduit des tests de régression.

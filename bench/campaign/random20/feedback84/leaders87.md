# Où Bird peut gagner sur Qwen4‑35B‑A3B

**[Les mesures appariées des versions 86 et 87 sont disponibles](../paired88.md).** Cette page conserve la comparaison historique de la 79. Aucun de ces résultats partiels ne vaut classement sur les 195 tâches du Hub. Le [diagnostic de la 87](closing87.md) mesure la gestion d’une boucle de lecture sur un exercice Git. Une réponse plus rapide sur cet exercice ne prouve aucun gain de résolution sur DeepSWE.

## La même tentative sur les mêmes cinq dépôts

Premier essai des cinq tâches DeepSWE déjà notées pour Bird 79. Le fournisseur de Bird est Pearl Research. La précision des poids et le traitement des outils ne sont pas certifiés identiques à ceux du Hub.

| Harnais | Tâches réussies | Appels cumulés |
|---|---:|---:|
| Bird 79 | 0/5 | 1 400 |
| OpenHands SDK | 5/5 | 669 |
| DeepSeek Harness | 4/5 | 640 |
| Claude Code | 2/5 | 614 |
| Les 25 harnais publics réunis | 76/125 | 14 718 |

Bird 79 avait aussi réussi 3/5 tâches de terminal. [Le détail des 10 essais et leurs limites](../sessions81.md) situe Bird à la 24ᵉ place sur 26 en local. L’échantillon ne couvre que 5,13 % des tâches et 1,71 % des tentatives. [L’analyse du tirage](../../rotation/difficulty.md) ne montre pas de surreprésentation de tâches insolubles.

## Réussir souvent et réussir de façon répétable

[Snapshot du 20 décembre](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json) · Qwen4‑35B‑A3B FP8, effort élevé, 87 tâches Terminal-Bench 2.1 et 108 DeepSWE 1.1, trois essais chacune. Les deux bancs pèsent autant dans les moyennes. Parmi les 25 harnais, 18 sont dans le [premier groupe statistique](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/2058142a15d32288d112851f443a672ad5816bd3/hlb/scoring.py#L1044-L1069). Une différence non concluante avec le premier ne prouve pas l’équivalence.

| Harnais | Score moyen | Au moins 1 succès sur 3 | 3 succès sur 3 | USD par succès |
|---|---:|---:|---:|---:|
| Bird 86 et 87 | [partiel](../paired88.md) | — | — | — |
| Claude Code | 61,86 % | 78,10 % | 44,73 % | 0,08543 |
| OpenHands SDK | 61,54 % | 83,38 % | 36,89 % | 0,05732 |
| DeepSeek Harness | 60,09 % | 78,10 % | 37,93 % | 0,08418 |
| Grok Build | 59,94 % | 80,17 % | 38,51 % | 0,08997 |
| mini-swe-agent | 58,30 % | 78,54 % | 37,10 % | 0,03737 |
| Pi | 53,60 % | 72,19 % | 35,95 % | 0,03694 |

### Ce qu’on peut réellement observer

Les [165 trajectoires de cinq harnais](../action-profile.csv) couvrent le panel historique de 11 tâches DeepSWE, trois essais par tâche. Le [classement des actions](../action_profile.py) repose sur des motifs de commandes. Il ne prouve ni l’exécution ni le succès du test. Le premier changement détecté arrive au tour médian 25 dans les 96 succès **comme dans les 69 échecs**. Un test apparaît après le dernier changement dans 88/96 succès et 61/69 échecs. Une revue apparaît dans 93/96 et 67/69. Avancer le premier test ou demander une revue supplémentaire ne suffit donc pas comme critère de qualité.

- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L412-L448) compare aussi les observations dans les alternances. [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/guard/repeat-tool-reminder/src/index.ts#L183-L230) tient un compteur par agent avec arguments normalisés et tient compte des refus. Dans Bird 87, la nouveauté des lignes lues permet de voir aussi les plages qui se décalent. L’intervention reste ponctuelle, sans nouveaux droits.
- [Codex](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/compact.rs#L686-L761) conserve les demandes récentes séparément du résumé et marque les sources incomplètes en cas de troncature. [Grok Build](https://github.com/xai-org/grok-build/blob/2bdd1d6a6369de0e8c68132ea4539e9abd9e14a8/crates/common/xai-grok-compaction/src/code_compaction/assemble.rs#L48-L101) réinsère les instructions du projet. La révision publique étudiée de Grok est la 1.0.45, le Hub mesure la 1.0.77. Bird garde déjà la demande originale et protège certaines lectures lors du compactage léger.
- [Claude Code](https://github.com/anthropics/claude-code/blob/94506ff0d3bd9185f1752da36e968775021fb48f/LICENSE.md) est propriétaire. Les scores, traces d’outils et paramètres d’intégration publics ne donnent pas accès à tout son moteur. Les audits de [Qwen Code, OpenHands et DeepSeek](../competitors80.md) et de [Pi, Oppi et mini-swe-agent](../interface80.md) identifient les sources accessibles.

## Expérience suivante proposée

Sur sqlite-utils, le [correctif 79](../checks79.csv) a préservé les 1 038 tests existants mais a raté un des 60 nouveaux contrôles. Retenir la meilleure révision vérifiée dans un espace isolé, associer chaque exigence au test qui la distingue de la version initiale et conserver les résultats hors résumé. Sur une exigence sans preuve, chercher un contre-exemple indépendant. Évaluer la nouvelle révision et la précédente avec le même test. Ne jamais modifier automatiquement le dépôt utilisateur pour revenir en arrière.

Tester séparément la conservation de révision, le contre-exemple et leur combinaison. Utiliser uniquement les exigences et le dépôt accessibles à l’agent. Garder les tests cachés dans un vérificateur indépendant. Figer les versions avant le tirage de confirmation, employer un panel non utilisé pour la conception, publier les trois essais par tâche, les incidents, les coûts et le temps. Comparer les taux appariés par tâche, la couverture et les réussites 3/3. Aucun gain n’est attribué à cette proposition.

[Calcul reproductible des comparaisons](leaders87.py) · [Validation des 14 625 verdicts et des 1 500 témoins](check_hub.py). Exécuter depuis `bench/campaign/random20` avec `python -B feedback84/leaders87.py` puis `python -B feedback84/check_hub.py`.

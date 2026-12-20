# Bird 72 · comprendre ce que mesurent les tests

[Classement local](scores.md) · [Protocole avant inférence](experiments.md#série-72--protocole-fixé-avant-inférence) · [Relectures contrôlées](replay72.csv) · [Contexte](pressure72.csv)

Sur les 16 tâches complètes communes aux séries 35 et 52, Bird passe de **28,04 % à 19,05 %**. L’intervalle apparié à 95 % de la différence va de −20,90 à +2,38 points. La baisse observée est compatible avec du bruit d’échantillonnage. L’écart avec DeepSeek Harness, premier sur ce sous-ensemble à 67,99 %, est beaucoup plus net. Bird 52 est 26e sur 26 dans cette comparaison locale. Le prototype 72 ne reçoit aucun rang par héritage.

## Corriger la comparaison

La [fonction cell du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/scoring.py#L748-L773) donne le même poids à chaque tâche, puis la macro le même poids aux deux bancs. La mesure historique par essai et le calcul par tâche ne coïncident que lorsque les tentatives sont équilibrées ou que les écarts se compensent. La série 52 a 57 verdicts sur 60 et seulement 17 tâches entièrement évaluées sur les 195 du banc Qwen, soit 8,72 %.

| Série 52 | Terminal | DeepSWE | Moyenne des bancs |
|---|---:|---:|---:|
| Par essai disponible | 11/26 · 42,31 % | 0/31 | — |
| Par tâche avec au moins un verdict | 40,74 % sur 9 | 0 % sur 11 | 20,37 % |
| Trois verdicts dans les deux séries | 8/21 · 38,10 % | 0/27 | 19,05 % |

Les trois lectures répondent à des questions différentes. Le calcul [reproductible](test_method72.py) conserve les incidents, refuse les doublons et laisse la macro absente quand un banc entier manque. Les bornes du tirage restent inchangées. Le [score combiné du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/scoring.py#L1098-L1106) exige des résultats complets et des coûts comparables. La route Pearl Research diffère du serveur du Hub, notamment par le prix et la chaîne qui interprète les appels d’outils. Les plafonds demandés sont les mêmes. L’équivalence complète du moteur et du modèle servi reste à démontrer.

Les [19 arrêts avec travail non livré](delivery-comparison.md) de la 52 regroupent 436 refus pour 1 570 propositions de commandes. La nature exacte de chaque refus manque aux compteurs historiques. Les trois correctifs transmis échouent aussi. Dans le [pilote 57](pilot-comparison.md), une seule commande est refusée pour 1 632 exécutions. Eicrud cumule à lui seul 717 appels au modèle, 590 compactages légers et zéro diff livré. Les trois petits tests Git réussis par la 57 ne démontrent donc aucun gain sur les tickets de dépôt.

## Ce que le code des autres harnais nous a appris

| Code lu | Observation | Adaptation dans Bird 72 |
|---|---|---|
| DeepSeek Harness 0.2.2-rc.1, [rappels](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/guard/repeat-tool-reminder/src/index.ts#L196-L238) | Il compare l’outil et les arguments normalisés consécutifs. Le rappel ne refuse pas lui-même l’opération. | Un résultat de recherche d’une ligne peut apporter une information. Bird vérifie le reçu, la révision, le caractère nouveau de la ligne et son contenu normalisé. Au plus 16 résultats courts distincts peuvent ainsi interrompre une série de commandes improductives. |
| DeepSeek Harness, [compactage](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/compaction/compaction-basic/src/index.ts#L324-L364) | Il mesure la pression de contexte avant et après l’élagage. | Sur les grands contextes supervisés avec livraison Git, Bird espace les passes légères après une réduction effective, jusqu’à quatre étapes ou 12 000 caractères supplémentaires. La vérification de la limite réelle reste systématique. |
| OpenHands SDK 1.62.0, [contrôle de fin](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L2189-L2217) | Un contrôle facultatif peut signaler une obligation non satisfaite après la réponse. | Une consigne directe de lancer une suite exige un bilan positif reconnu durant ce tour, sur la révision courante. Une simple inspection après Git ne fait plus disparaître ce manque. Un rappel au maximum, sans fabriquer de commande. Les formats inconnus restent non vérifiés. |
| Goose 1.63.0, [collecte](https://github.com/aaif-goose/goose/blob/b36eb94b2627949b741a07834646bb6b41717061/crates/goose/src/agents/platform_extensions/developer/shell.rs#L575-L615) et OpenHands, [texte coupé](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/utils/truncate.py#L83-L118) | Goose traite séparément la fin du processus et la fin de lecture. OpenHands sait conserver une sortie si une destination lui est fournie. | Le terminal autonome distingue code de retour et collecte intégrale. Une pipe restée ouverte donne un reçu non vérifié. Les deux dernières sorties texte admissibles de 12 001 à 131 072 octets sont expurgées et consultables par pages de 4 000 caractères, en mémoire le temps du tour. |

Ces références expliquent des mécanismes. Elles ne démontrent pas ce qui cause le score d’un concurrent.

## Ce que les contrôles démontrent

Les neuf paires de scénarios de [relecture](replay72.csv) utilisent de vrais dépôts Git jetables avec un transport à propositions fixées. Le test avec douze recherches distinctes récupère les quatre lectures perdues. La proposition de fin après un simple `ls` et un commit non testé est signalée. Sur les neuf cas, le nombre de correctifs justes reste inchangé. Le cas de commandes équivalentes s’arrête encore et la 72 y exécute une commande de plus. Un test rouge bloque toujours la livraison. Le test de sortie longue retrouve le quatrième diagnostic sans exécuter deux fois le programme.

Dans [trois séquences simulées](pressure72.csv) de 144 lectures, le même fichier est parcouru par fenêtres de 8, 20 puis 44 lignes. On vérifie à chaque envoi si l’extrait reçu sept lectures plus tôt est encore présent dans les messages, via un marqueur synthétique. Le premier envoi précède les lectures. Le décompte des jetons est local avec le tokenizer Qwen et son gabarit. La facture réelle dépend notamment du cache.

| Indicateur | 71 | 72 |
|---|---:|---:|
| Compactages légers | 87 | 45 |
| Extraits encore présents | 295/414 | 327/414 |
| Jetons d’entrée sur 435 envois | 3 249 339 | 3 329 881 |
| Résumés complets | 0 | 0 |

Ce compromis augmente de 2,48 % le volume de jetons d’entrée. La présence d’un marqueur ne prouve pas que le modèle exploite correctement l’information. Les 60 autres contrôles Git à propositions identiques conservent leurs résultats, y compris quatre avertissements de vérification sur huit corrections valides. Sur une copie locale, 2 046 tests autonomes passent, 3 sont ignorés. Sur la copie d’intégration AskBird, 2 691 passent, 27 sont ignorés. Les 34 modules communs comparés sont identiques. Ces vérifications n’attestent aucun déploiement.

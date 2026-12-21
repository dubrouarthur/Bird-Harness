# Comment sept harnais publics traitent les résultats des outils

**Deux priorités pour Bird ressortent de la lecture du code.** Après une édition, montrer immédiatement les lignes réellement modifiées. Après un groupe de commandes, garantir que la plus longue sortie ne masque pas les autres résultats. On peut tester ces propriétés sans appel au modèle. Leur effet sur le nombre de tâches résolues reste à mesurer.

## Comparaison sur les mêmes tâches

Instantané de six premiers essais avec verdict H159, créneaux 7, 9, 12, 14, 15 et 19 de DeepSWE 1.1. Les deux colonnes de droite couvrent les 108 tâches du Hub, au premier essai uniquement. Le modèle demandé est Qwen4-35B-A3B à effort élevé, y compris pour le logiciel **DeepSeek Harness**. Ces chiffres ne mesurent donc pas le modèle DeepSeek chez OVH.

| Harnais | Succès sur 6 | Appels sur 6 | Inférence USD sur 6 | Succès sur 108 | Appels sur 108 |
|---|---:|---:|---:|---:|---:|
| **Bird H159** | **0** | **1 220** | **0,462059** | — | — |
| Qwen Code 0.25.2 | 3 | 467 | 0,243922 | 64 | 10 031 |
| OpenHands SDK 1.62.0 | 5 | 598 | 0,225009 | 61 | 13 050 |
| oh-my-pi 18.18.3 | 2 | 655 | 0,352931 | 61 | 12 711 |
| Hermes Agent 0.22.1 | 3 | 464 | 0,256735 | 59 | 10 253 |
| DeepSeek Harness 0.2.2-rc.1 | 5 | 665 | 0,367907 | 57 | 12 714 |
| mini-swe-agent 2.4.6 | 3 | 447 | 0,110705 | 55 | 9 371 |
| goose 1.63.0 | 2 | 511 | 0,167625 | 54 | 10 167 |
| Oppi 1.2.0+oppi.69332e8 | 3 | 508 | 0,132943 | 53 | 10 944 |
| Pi 1.2.0 | 3 | 400 | 0,100249 | 43 | 9 779 |

**Le choix du témoin change avec l’échantillon.** Sur six tâches, DeepSeek Harness réussit deux tâches de plus que Qwen Code. Sur les 108, Qwen Code en réussit sept de plus. Le nombre d’appels ne tranche pas non plus. Sur six tâches, Pi et Oppi ont le même nombre de succès. Sur l’ensemble, Oppi en compte dix de plus. Aucun mécanisme isolé ne peut être crédité de cette différence.

Les [reçus Bird](receipts.json) proviennent de Pearl Research. Les témoins utilisent les [mesures du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz) sur son infrastructure FP8. Les tarifs d’inférence, la révision des poids et certaines conditions réseau historiques diffèrent. L’hébergement est exclu. Les six tâches représentent 5,56 % de DeepSWE. Les essais sans verdict demeurent en dehors du calcul. Les tirets signalent une mesure indisponible. Ce tableau descriptif ne donne aucun rang officiel.

## Ce que fait réellement le code

Les [versions déclarées par le Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/harnesses.json) orientent vers les révisions citées ci-dessous. La lecture établit le comportement de chaque fonction, sans garantir qu’elle a été appelée sur un essai donné. Le fichier d’extension Oppi correspond aussi à l’[exemplaire du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/oppi.ts). Les deux autres témoins font l’objet de [l’analyse des messages](diagnostic.md).

### Réparer une erreur d’outil dès le tour suivant

- **Oppi** énumère [les paramètres requis, facultatifs et inconnus](https://github.com/huggingface/oppi/blob/69332e8895509ca4c76d756fbe5dcd53316d23c3/extension/oppi.ts#L79-L99) en cas d’argument manquant. Après une édition réussie, il renvoie [un extrait du diff produit par l’éditeur](https://github.com/huggingface/oppi/blob/69332e8895509ca4c76d756fbe5dcd53316d23c3/extension/oppi.ts#L365-L388). Pour une sortie longue, il indique [les lignes omises et le moyen de les retrouver](https://github.com/huggingface/oppi/blob/69332e8895509ca4c76d756fbe5dcd53316d23c3/extension/oppi.ts#L122-L145). La distinction utile pour Bird est celle entre ce que l’agent voulait modifier et ce qui a effectivement été enregistré.
- **Pi** [rejette toute la réponse tronquée](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/agent/src/agent-loop.ts#L258-L277), même lorsque certains arguments semblent complets. Il associe [une erreur à chaque identifiant d’outil](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/agent/src/agent-loop.ts#L473-L503) et demande une nouvelle émission. Il [sérialise le groupe entier](https://github.com/earendil-works/pi/blob/06a466935536f8c9bcacb2d5efc0fc021be1bdff/packages/agent/src/agent-loop.ts#L515-L522) si une opération exige cet ordre. Il ne faut donc pas conclure de la présence de plusieurs actions dans une trace qu’elles ont tourné en parallèle.

### Répartir la place entre les résultats

- **Qwen Code** [réserve la taille exacte des réponses courtes](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/tool-response-finalizer.ts#L171-L201), puis partage le solde entre les longues. Avec 3 000 caractères pour trois résultats de 100, 1 200 et 9 000 caractères, cela donne 100, 1 200 et 1 700 avant mise en forme. [L’aperçu final](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/tool-response-finalizer.ts#L226-L264) privilégie la fin du texte. Un [autre mécanisme de troncature](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/truncation.ts#L185-L211) garde le texte original lorsque l’enveloppe explicative annulerait l’économie.
- **Qwen Code** utilise également [une empreinte stable du contenu complet](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L265-L315) pour ignorer les chemins temporaires qui changent entre deux lectures. Le [suivi des résultats qui évoluent](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L496-L542) est limité à [task_list dans cette révision](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L126-L132). Appliquer ce principe au terminal de Bird serait une extension. L’empreinte devrait provenir de l’exécuteur et porter sur la sortie complète avant mise en forme. Un contenu tronqué à la capture ne suffit pas pour conclure à l’identité de deux exécutions.
- **DeepSeek Harness** [sépare la sortie standard, les erreurs et l’état du processus](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/render.ts#L11-L65). Il indique le dépassement de délai même si le programme intercepte le signal et termine avec le code zéro. **goose** [distingue en plus les octets perdus et les erreurs de collecte](https://github.com/aaif-goose/goose/blob/b36eb94b2627949b741a07834646bb6b41717061/crates/goose/src/agents/platform_extensions/developer/shell.rs#L336-L378). Bird [distingue déjà le délai, la capture incomplète et le changement de révision](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L1978-L2038). La question restante concerne la conservation de ces informations dans l’aperçu effectivement transmis au modèle.

### Garder des preuves cohérentes au fil de la session

- **DeepSeek Harness** [décale la coupe de l’historique](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/compaction/compaction-basic/src/region.ts#L109-L154) pour conserver ensemble une demande d’outil et sa réponse. S’il réduit un résultat, il [relie le remplacement à l’événement d’origine](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/compaction/compaction-tool-result-pruner/src/index.ts#L136-L180). **oh-my-pi** [écarte aussi les coupures devant un résultat isolé](https://github.com/can1357/oh-my-pi/blob/21f1188cf88b2f534c092181968cd5a4d1a9c296/packages/agent/src/compaction/compaction.ts#L430-L455) et [compare la consommation annoncée par le fournisseur à sa propre estimation](https://github.com/can1357/oh-my-pi/blob/21f1188cf88b2f534c092181968cd5a4d1a9c296/packages/agent/src/compaction/compaction.ts#L365-L391) pour déclencher la réduction du contexte. La facturation reste fondée sur la consommation annoncée.
- **Hermes Agent** [conserve deux résultats récents](https://github.com/NousResearch/hermes-agent/blob/28106ea1a3230177edb30a0a4e8a099d839bbc2f/agent/context_compressor.py#L524-L526) lorsqu’il [tente de raccourcir un résumé devenu trop long](https://github.com/NousResearch/hermes-agent/blob/28106ea1a3230177edb30a0a4e8a099d839bbc2f/agent/context_compressor.py#L560-L593). Il rejette cette nouvelle version si elle n’est pas plus petite ou si elle ne contient plus de message utilisateur.
- **Qwen Code** [borne les prolongations imposées par les contrôles de fin](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/hooks/stopHookCap.ts#L7-L47). **DeepSeek Harness** [revérifie l’état de l’agent et les demandes en attente](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/goal/goal-round-driver/src/index.ts#L99-L129) avant de reprendre un objectif actif. Ces garde-fous régulent les reprises. Ils ne prouvent pas qu’un correctif fonctionne.

## Essais à mener avant de comparer les scores

| Situation | Observation attendue dans Bird |
|---|---|
| Deux substitutions valides et une ambiguë sur le même fichier | Aucun changement partiel. Le message indique l’élément bloquant. Après correction, l’extrait provient du fichier réellement enregistré. |
| Une commande volumineuse entre deux résultats courts | Les deux résultats courts et les trois statuts restent lisibles. Chaque portion omise peut être retrouvée sans relancer la commande. |
| Même sortie sous deux identifiants, puis changement au milieu d’un long journal | La nouvelle identité technique seule n’indique aucun progrès. La modification du contenu interrompt la série de répétitions. |
| Réponse coupée au cours d’un groupe de commandes | Aucune exécution. Chaque appel identifiable reçoit un résultat d’échec lié à son identifiant. |
| Dernier test réussi puis édition ou capture incomplète | La preuve de réussite reste liée à la révision testée. Une vérification manquante reste explicitement ouverte. |

Une fois ces contrôles satisfaits, comparer sur **les mêmes tâches** avec la même route, le même modèle et le même effort. Mesurer les verdicts indépendants, les transitions échec → succès et succès → échec, les appels et les jetons. Une baisse des appels seule ne justifie aucune promotion.

### Méthode de calcul

Le [lecteur d’archive](../random20/frozen_hub.py) contrôle l’empreinte du fichier. Pour chaque harnais, le tableau retient les lignes de `Qwen4-35B-A3B-FP8_high/deep-swe/trials.csv` dont `attempt` vaut 1 et `verdict` vaut `pass` ou `fail`. Les 108 identifiants de tâche sont distincts. La jointure avec les six identifiants Bird donne six lignes pour chaque témoin. Les colonnes additionnent les succès, `calls` et `cost_usd`. Pour Bird, le coût est la somme de `nano` divisée par un milliard. L’[état courant](results.md) peut couvrir davantage de tâches que cet instantané.

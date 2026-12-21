# Qwen4 et H147 · audit du protocole

**Le premier correctif porte sur le transport des trois jobs.** Le compteur de facturation reçoit les jetons. Le contrôleur Bird reçoit uniquement la réponse projetée sur le rôle, le texte, les appels d’outil et le motif d’arrêt. L’alarme du processus fonctionne, mais l’échéance monotone ne parvient jamais au contrôleur.

L’audit porte sur les scripts des [trois jobs H147](https://github.com/dubrouarthur/Bird-Harness/blob/39b76bb36f833748febe68f1b1096fae26140a28/bench/campaign/random20/run147.json). La projection, l’alarme et la session sont aux lignes 535, 537, 540–541 de la commande DeepSWE 33d et 33f, et 152, 154, 157–158 de Terminal 343.

- [Bird](https://github.com/dubrouarthur/Bird-Harness/blob/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab/birds/canvas/work.py#L1945-L1973) ne peut donc pas calibrer la densité du contexte à partir des jetons réellement reçus ou distinguer un cache absent d’un cache explicitement nul. La [revue avant échéance](https://github.com/dubrouarthur/Bird-Harness/blob/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab/birds/standalone.py#L3154-L3165) exige aussi le suivi de commit.
- Sur le relevé initial de [13 verdicts H147](https://github.com/dubrouarthur/Bird-Harness/blob/39b76bb36f833748febe68f1b1096fae26140a28/bench/campaign/random20/receipts89.json), 1 944 appels, 167 microcompactages dont 122 sur le seul créneau 5, aucun compactage global, maximum de 153 789 jetons. Dix arrêts answer et trois no_progress, dont le créneau 19. Ces observations ne démontrent aucun dépassement de délai ni aucun gain potentiel chiffré.

**Deux autres différences interdisent de conclure à une exécution identique.** Le [Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/models.json#L2211-L2306) épingle Qwen4-35B-A3B-FP8 sur son endpoint dédié. Bird appelle Pearl Research avec le nom sans suffixe FP8. L’effort high et les plafonds de contexte et sortie concordent. Les poids, le parseur et le gabarit exacts du fournisseur restent à confirmer.

Le [lanceur officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/openhands_run.py#L50-L72) active la continuité des tours précédents dans [OpenHands 1.62.0](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/message.py#L336-L337). Le [gabarit Qwen](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/7e689cc8aa1658cac9c3186dacd502852f312385/tokenizer-compat/chat_template.jinja#L175-L194) sait la conserver. [Bird](https://github.com/dubrouarthur/Bird-Harness/blob/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab/birds/standalone.py#L2073-L2086) retire ce champ. L’unique paire de H111 ne justifie pas de l’activer.

## Ce qui est comparable

Le [rapport par paires](method150.md) est recalculé à chaque ajout de verdict. Les créneaux 34 et 54 sont des répétitions et restent hors des premiers essais. Les 20 tâches du tirage représentent 10,26 % des 195 tâches du Hub. La couverture des verdicts communs peut être inférieure. Un créneau sans note ne produit ni zéro ni réussite. Les coûts des lignes notées excluent l’hébergement et les appels sans verdict.

Le classement provisoire n’utilise que la première tentative de chaque harnais sur les tâches communes. Le protocole public en utilise trois. Ce tirage sert à diagnostiquer les versions. Un nouveau tirage indépendant et des répétitions sont nécessaires pour confirmer un gain. Le [code de Qwen Code et ses traces](qwen150.md) montrent pourquoi réduire les filtres à tout prix serait un mauvais objectif.

## Isoler le transport avant de comparer les agents

[transport150.py](transport150.py) prépare quatre configurations pour le même lanceur de référence. Le contrôle conserve la projection historique. Deux configurations ne transmettent que les compteurs ou que l’échéance. La quatrième transmet les deux. Toutes conservent les mêmes limites externes et la politique réseau. DeepSWE 1.1 n’a que la boucle locale et Terminal-Bench 2.1 reste en ligne. L’absence de compteurs de cache reste distincte d’une mesure à zéro.

[collect_transport150.py](collect_transport150.py) vérifie séparément les empreintes des commandes et du manifeste, l’affectation des lots et les profils. Les résultats restent hors du registre historique et du classement. Ces outils hors ligne ne lancent aucun travail. Aucun effet de performance n’a encore été mesuré pour ces configurations.

Depuis le répertoire `bench/campaign/random20` avec Python et pytest installés, les commandes suivantes contrôlent les transformations et reproduisent les comparaisons.

```sh
python -m pytest -q test_transport150.py test_collect_transport150.py test_audit150.py
python audit150.py
python audit150.py --json
```

[H150](https://github.com/dubrouarthur/Bird-Harness/blob/f20b4303762a328050f0947e8804df825c7d1d80/bench/campaign/random20/audit150.md) est une branche expérimentale. Son contrôle sur scénarios scriptés ne constitue pas un score Qwen4.

## Clôture de H147, le 21 décembre 2026

Les trois lots sont terminés. Les 18 premiers essais notés représentent 9,23 % des 195 tâches. Le coût d’inférence observé sur les verdicts s’élève à 1,122162108 USD. Les deux autres créneaux ont des compteurs mais aucun verdict indépendant.

| Créneau sans note | Banc | Appels comptabilisés | Inférence observée, USD |
|---|---|---:|---:|
| 2 | Terminal-Bench | 2 | 0,009837140 |
| 3 | DeepSWE | 18 | 0,004640816 |

Coût observé des trois lots, hors hébergement, 1,136640064 USD. Ces compteurs ne garantissent pas la facture du fournisseur. Les deux lots marqués en erreur contiennent aussi des verdicts contrôlés un par un. Les deux incidents restent exclus des scores, des rangs et des coûts par réussite.

Les deux traces d’incident finissent dans [le décodeur de H147, ligne 2200](https://github.com/dubrouarthur/Bird-Harness/blob/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab/birds/standalone.py#L2197-L2200). Le fournisseur a renvoyé un motif de fin que le décodeur ne reconnaît pas. Sa valeur précise est absente des traces. Impossible d’en déduire une erreur de quota, une réponse utilisable ou un échec au test.

Les entrées filtrées `incident147` contiennent les [compteurs finaux](incidents147.json) et le motif normalisé `unexpected_stop`, après vérification de la dernière frame du décodeur et rattachement au profil du lot. Aucun message du modèle ni texte d’exception n’est conservé. Le compteur terminal remplace le dernier relevé intermédiaire. Une seconde lecture des trois lots n’ajoute aucune note.

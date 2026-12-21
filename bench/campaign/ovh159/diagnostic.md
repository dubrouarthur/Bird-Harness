# FastAPI · Ce que Qwen reçoit avant de modifier le code

**Sur la même route Pearl, mini et OpenHands terminent en 67 et 75 appels. Bird en est encore à l’exploration.** Son premier enregistrement par l’éditeur arrive au 81ᵉ appel, son premier indice de commande de test au 202ᵉ. Au 255ᵉ, le correcteur valide 125 des 137 tests à corriger. Les deux autres harnais en passent 137. Tous préservent les 3 134 tests existants.

Ce diagnostic distingue deux expériences. Les [essais sur Pearl](provider.md) contrôlent le fournisseur. Les six [traces publiques du Hub](first20.md) permettent d’examiner l’enchaînement des messages sur une autre infrastructure. Les comparaisons portent sur Qwen4-35B-A3B à effort élevé. Le Hub utilise la version FP8 sur SGLang. Les poids exacts et la quantification servis par Pearl restent inconnus.

## Même fournisseur, première requête très différente

Jetons mesurés sur Pearl pour FastAPI. Les cumuls comptent à nouveau l’historique lorsqu’il est retransmis.

| Harnais | Entrée initiale | Entrée cumulée, appels 1 à 20 | Sortie cumulée, appels 1 à 20 | Appels sur toute la tâche | Verdict |
|---|---:|---:|---:|---:|---|
| Bird H159 | 2 633 | 308 834 | 1 616 | 255 | Échec |
| mini-swe-agent 2.4.6 | 1 722 | 367 885 | 19 404 | 67 | Réussite |
| OpenHands SDK 1.62.0 | 7 318 | 528 411 | 28 980 | 75 | Réussite |

Mini commence avec **35 % de jetons en moins** que Bird. Sur les vingt premiers appels, il cumule 19 % d’entrée en plus et douze fois la sortie. Les trois grandeurs mesurent des phénomènes différents. Une longue sortie peut servir à réfléchir, à transmettre les arguments d’un outil ou à écrire du texte visible.

Les [compteurs](provider.json) et le [premier relevé Bird](activation.json) renseignent sur la taille des échanges. Ils ne conservent pas les corps HTTP. Le compteur de Bird attribue 68 de ses 1 616 jetons de sortie au raisonnement. La ventilation des deux témoins sur Pearl manque.

## Même énoncé public, assemblages différents

Les six trajectoires du Hub contiennent **exactement les mêmes 3 071 caractères de demande**, saut de ligne final inclus. Les tailles ci-dessous sont constantes sur les trois essais de chaque harnais. Les deux dernières colonnes proviennent du compteur du Hub. Les autres décrivent le format de trajectoire ATIF.

| Harnais sur le Hub | Système, caractères | Utilisateur, caractères | Contexte dynamique séparé, caractères | Corps initial, octets | Entrée initiale, jetons |
|---|---:|---:|---:|---:|---:|
| mini | 62 | 5 953 | — | 6 551 | 1 722 |
| OpenHands | 15 228 | 3 071 | 85 | 31 559 | 7 317 |

- **Mini** ajoute 25 caractères avant la demande et 2 857 après. Son [gabarit](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L1-L57) détaille la reproduction du défaut, le changement, la nouvelle vérification et les cas limites. Il propose un seul outil, Bash, avec un nouveau shell par commande. Plusieurs commandes peuvent partir dans un tour. La [boucle](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L126-L166) ajoute le message puis les observations. Son [adaptateur](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/models/litellm_model.py#L61-L105) conserve le message complet et enlève la clé interne `extra` avant LiteLLM. Les transformations ultérieures du fournisseur restent à vérifier.
- **OpenHands** laisse l’énoncé intact. Son système comporte 16 sections. La [méthode de résolution](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/prompts/sections/static.py#L246-L264) demande de comparer plusieurs approches et de tester les chemins réels du code. Les [métadonnées reçues](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/message.py#L328-L339) accompagnent la [première action](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/response_dispatch.py#L173-L184) du groupe. Le SDK [reconstitue le message](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/event/base.py#L192-L200) et [réinclut le champ facultatif](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/llm/message.py#L534-L542) `reasoning_content` si présent et autorisé. Le [lanceur du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/openhands_run.py#L50-L72) active ce comportement pour la route testée.
- **Bird H159** cumule les [consignes Git et les restrictions de groupe](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L3394-L3466). Le client de test ne transmet à Bird que le rôle, le texte et les appels d’outil du message. Le [décodeur natif](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L2474-L2479) conserve les actions validées et remplace le texte d’accompagnement par une chaîne vide. La [préparation de l’envoi](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L2146-L2166) retire aussi `reasoning_content`. Corriger seulement ce dernier point laisserait la perte en amont.

## Ce qui grossit entre deux appels

Dans les six essais publics, le maximum de jetons de raisonnement parmi les vingt premiers appels survient pendant une inspection, avant la première édition repérée. Voici ce qui arrive juste après ce maximum au premier essai de chaque témoin.

| Harnais | Appel | Raisonnement, jetons | Entrée avant → après, jetons | Croissance du corps HTTP, octets | Observations, octets | Texte visible, octets | Arguments, octets |
|---|---:|---:|---:|---:|---:|---:|---:|
| mini | 11 | 7 874 | 22 695 → 31 482 | +38 181 | 2 920 | 80 | 550 |
| OpenHands | 8 | 11 420 | 13 090 → 25 482 | +56 417 | 3 948 | 0 | 257 |

**Le texte visible explique très peu de cette croissance.** Sur les 120 appels initiaux, le compteur attribue 104 331 des 135 998 jetons produits au raisonnement (76,7 %). Les chiffres sont compatibles avec une transmission d’état entre les tours. Ils ne permettent pas d’en identifier chaque champ. Les observations et le texte sont comptés en UTF-8, les arguments en JSON compact. Les enveloppes, échappements et transformations de l’historique peuvent aussi modifier la taille de l’envoi.

Le [compteur du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/meter.py#L3188-L3227) mesure `req_bytes` à la réception. Sur les **368 POST** des six essais complets, l’effort demandé et transmis vaut toujours `high`. Le proxy complète le plafond à 393 216 jetons par appel et [active la diffusion vers le fournisseur](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/meter.py#L1386-L1393). Le journal conserve une sélection de paramètres. Un champ absent de cette sélection peut avoir circulé.

Un contrôle distinct sur **DeepSeek-V4.1-Flash-1017 chez OVH**, avec une demande synthétique et le même résultat d’outil, donne 618 jetons d’entrée sans renvoi du champ `reasoning` et 991 avec renvoi. L’écart de 373 correspond au compteur du tour précédent. Cette paire mesure le coût en contexte sur cette route. Elle ne mesure ni le taux de réussite ni le comportement de Qwen.

## Où intervenir dans Bird

1. **Réduire les allers-retours inutiles.** Sur FastAPI, Bird rejette trois groupes dans les vingt premiers appels. Après une proposition mêlant lecture et terminal, la [reprise](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L3193-L3214) peut ne proposer que la lecture suivante. Ce mécanisme se déclenche au sixième appel. Le [reçu](receipts.json) compte aussi sept erreurs d’édition sur la session. Ces incidents ne suffisent pas à expliquer les 180 appels d’écart avec OpenHands sur Pearl.
2. **Conserver les informations utiles entre deux décisions.** Dans le profil Git isolé de [H160](https://github.com/dubrouarthur/Bird-Harness/blob/ecc7944c57e0030c8f7dddafb1e69bdd81f0e501/birds/harness/terminal_profile.py), la livraison passe par le terminal. Jusqu’à trois inspections indépendantes peuvent être groupées. Un [court message visible validé](https://github.com/dubrouarthur/Bird-Harness/blob/ecc7944c57e0030c8f7dddafb1e69bdd81f0e501/birds/standalone.py#L2291-L2306) peut rester dans l’historique. Ce dernier changement ne rétablit pas le champ facultatif du fournisseur.
3. **Vérifier la livraison et la correction séparément.** Sur un [rejeu Git scénarisé](https://github.com/dubrouarthur/Bird-Harness/blob/ecc7944c57e0030c8f7dddafb1e69bdd81f0e501/tests/test_git_replay160.py), le même diff demande 14 appels simulés sous H159 et 11 sous H160 avec le groupe initial. En opérations séparées, chaque version en demande 13. Le [correctif H159 de FastAPI](receipts.json) a bien été livré, mais douze tests échouent encore. Aucune de ces mesures ne vaut score DeepSWE pour H160.

Dans la [décomposition par phases](calls.md), l’écart maximal avec les premiers essais publics se situe **entre la première et la dernière édition**. Il faut donc aussi vérifier que le modèle reteste les exigences après chaque changement pertinent. Davantage de jetons en début de session ne prédit pas systématiquement la réussite sur les [66 tentatives](publicmetrics.md). Les [216 trajectoires](peer_phases.md) et [648 verdicts](deepwide.md) couvrent les 108 tâches pour les deux témoins uniquement. Les deux contrôles Pearl ont été sélectionnés après observation des échecs de Bird et ne donnent aucun rang officiel.

## Contrôles reproductibles

Le [CSV des tailles](message_sizes.csv) contient uniquement des compteurs. Le [script](message_sizes.py) vérifie les empreintes des six paires de fichiers publics, l’identité de l’énoncé et l’alignement des 21 premières mesures. Le [test local](opening_git.py) intercepte l’envoi avant tout appel au modèle avec une demande synthétique de même longueur et une branche demandée absente. Il mesure 3 187 caractères système et six outils pour H159, puis 2 204 et cinq pour H160. Ces deux valeurs sont des reconstructions locales.

Depuis `bench/campaign`, avec les deux révisions extraites dans les répertoires indiqués par `H159` et `H160`, seule la première commande télécharge des fichiers publics. Aucune ne lance d’inférence.

```sh
PYTHONPATH=..:. python -BP -m ovh159.message_sizes --check
PYTHONPATH="$H159:..:." python -BP ovh159/opening_git.py
PYTHONPATH="$H160:..:." python -BP ovh159/opening_git.py
```

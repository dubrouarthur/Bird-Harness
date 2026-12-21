# DeepSWE 1.1 · Bird, mini et OpenHands sur la même route Pearl

**Le correcteur indépendant a évalué 4 des 4 nouveaux essais.** Bird H159 a échoué sur les deux tâches en 373 appels au total. Les créneaux 15 (FastAPI) et 14 (kgateway) ont été choisis après ces deux échecs. Cette comparaison ciblée couvre 2 des 108 tâches de DeepSWE. Elle ne donne aucun rang officiel.

**FastAPI** · mini-swe-agent en 67 appels et OpenHands SDK en 75 appels. Chaque témoin cité a réussi avant le rang du premier enregistrement par l’éditeur de Bird (81ᵉ appel). Bird termine au 255ᵉ appel avec 12 tests encore en échec. La comparaison porte sur les requêtes au modèle, indépendamment de leur durée.

## Verdicts sur Pearl Research

| Tâche · harnais | Verdict | Appels | À corriger | À préserver | Octets du diff | Entrée | Sortie | Inférence USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 · Bird H159 | Échec | 255 | 125/137 | 3 134/3 134 | 53 650 | 17 286 261 | 68 799 | 0,095126684 |
| 15 · mini-swe-agent | Réussite | 67 | 137/137 | 3 134/3 134 | 64 124 | 3 184 572 | 46 546 | 0,027100152 |
| 15 · OpenHands SDK | Réussite | 75 | 137/137 | 3 134/3 134 | 77 771 | 6 217 672 | 91 459 | 0,051274564 |
| 14 · Bird H159 | Échec | 118 | 0/2 | 214/214 | 51 572 | 5 313 638 | 33 242 | 0,038467688 |
| 14 · mini-swe-agent | Réussite | 136 | 2/2 | 214/214 | 79 816 | 9 474 121 | 48 086 | 0,050731568 |
| 14 · OpenHands SDK | Réussite | 142 | 2/2 | 214/214 | 66 356 | 14 135 678 | 108 818 | 0,088270536 |

« À corriger » compte les tests initialement en échec qui passent. « À préserver » compte les tests déjà réussis qui passent encore. Le correcteur indépendant évalue le diff collecté dans un environnement séparé. Les colonnes d’entrée et de sortie comptent les jetons. Un tiret indique une donnée manquante.

Les derniers relevés des deux nouveaux jobs cumulent **420 appels et 0,217376820 USD** pour mini et OpenHands ensemble, hors Bird et frais d’hébergement. Chaque exécution est comptée une seule fois.

Chaque ligne retient uniquement les tâches où les deux harnais ont reçu un verdict. Un écart positif indique davantage d’appels pour Bird.

| Témoin | Tâches | Succès Bird | Succès témoin | Appels Bird | Appels témoin | Écart |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| mini-swe-agent | 15, 14 | 0/2 | 2/2 | 373 | 203 | +170 |
| OpenHands SDK | 15, 14 | 0/2 | 2/2 | 373 | 217 | +156 |

## Les vingt premiers appels sur Pearl

| Tâche · harnais | Entrée | Sortie | Entrée max. | Tours outils | Groupes | Actions | Inférence USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 · Bird H159 | 308 834 | 1 616 | 24 742 | 17 | 3 | 20 | 0,003901328 |
| 15 · mini-swe-agent | 367 885 | 19 404 | 38 867 | 20 | 9 | 29 | 0,008379288 |
| 15 · OpenHands SDK | 528 411 | 28 980 | 53 968 | 20 | 0 | 20 | 0,012520360 |
| 14 · Bird H159 | 319 040 | 1 793 | 32 028 | 17 | 1 | 18 | 0,003396524 |
| 14 · mini-swe-agent | 330 551 | 4 039 | 29 113 | 20 | 0 | 20 | 0,003967180 |
| 14 · OpenHands SDK | 477 966 | 2 845 | 42 817 | 20 | 0 | 20 | 0,004513836 |

Entrée et sortie cumulent les jetons sur exactement vingt réponses facturées. Le maximum porte sur une requête. Chaque groupe contient au moins deux actions dans un seul tour. Bird compte les actions enregistrées après validation. Les deux autres compteurs recensent les appels d’outil proposés par le modèle, y compris ceux dont l’exécution reste inconnue. Ces vingt appels sont déjà inclus dans les relevés plus longs.

Sur FastAPI, Bird ne consigne aucune édition pendant ces vingt appels et rejette trois lots. La sortie cumulée de mini représente 12,0 fois celle de Bird, celle d’OpenHands 17,9 fois. Les compteurs ne distinguent pas le code des autres jetons produits. Ils ne prouvent ni une modification plus précoce ni sa qualité.

## Premiers essais publiés par le Hub

| Tâche · harnais | Verdict essai 1 | Appels essai 1 | Succès sur 3 essais |
| --- | ---: | ---: | ---: |
| 15 · mini-swe-agent | Réussite | 49 | 2 |
| 15 · OpenHands SDK | Réussite | 70 | 2 |
| 14 · mini-swe-agent | Échec | 110 | 0 |
| 14 · OpenHands SDK | Réussite | 179 | 2 |

Le [relevé public](public_replay.csv) et [l’analyse des appels](calls.md) portent sur des exécutions distinctes. Les chiffres du Hub restent hors des paires Pearl.

## Protocole et vérification

Les trois harnais passent par le [routeur Hugging Face](https://huggingface.co/docs/inference-providers/en/tasks/chat-completion) à l’adresse `https://router.huggingface.co/v1/chat/completions`, avec un effort élevé et le modèle `Qwen/Qwen4-35B-A3B:pearl-research`. Le proxy vérifie le nom retourné, `Qwen/Qwen4-35B-A3B`. Les environnements des agents et des correcteurs autorisent uniquement la boucle réseau locale. Les exécutions natives utilisent [mini-swe-agent 2.4.6](https://pypi.org/project/mini-swe-agent/2.4.6/) avec LiteLLM 1.103.5 et [OpenHands SDK et outils 1.62.0](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/locks/openhands-sdk/requirements.txt) avec LiteLLM 1.105.7. Le [lanceur OpenHands](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/openhands_run.py) utilise ses réglages natifs sans navigateur.

La [configuration du Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/691a23e49763d061bc3fbf64f269512c65e451ac/hlb/data/models.json#L2211-L2306) fixe [Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/7e689cc8aa1658cac9c3186dacd502852f312385) sur SGLang. Le nom FP8 présenté à mini et OpenHands sur Pearl sert d’alias local. La révision exacte des poids, la quantification, le cache et le traitement des outils sur Pearl restent à confirmer. La fenêtre de référence atteint 1 048 576 jetons, avec une limite de sortie de 393 216 jetons au plus par appel. Les gabarits et l’historique transmis varient selon le harnais.

Les [compteurs filtrés](provider.json) lient chaque job à l’empreinte de sa commande. [mini-swe-agent](https://huggingface.co/jobs/adubrou/6b29686a1934d40f2283c5bd) · [OpenHands SDK](https://huggingface.co/jobs/adubrou/6b29688b1934d40f2283c5cd) · [Jobs H159](../random20/run159.json) · [Verdicts H159](receipts.json) · [Actions H159](actions.json)

Le [contrôle hors ligne](provider_check.py) vérifie les identités, le démarrage simulé, l’ordre des relevés, les sommes et la concordance entre fin de session, empreinte du diff et verdict. Le test simulé ne consomme aucun appel facturé. Depuis `bench/campaign`, exécuter

```sh
PYTHONPATH=..:. python -BP -m ovh159.provider_check
PYTHONPATH=..:. python -BP -m unittest ovh159.test_provider_check
```

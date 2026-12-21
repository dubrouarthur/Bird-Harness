# FastAPI · Les vingt premiers appels des six essais publics du Hub

**104 331 des 135 998 jetons de sortie (76,7 %) relèvent du raisonnement selon le compteur du Hub.** Dans chaque essai, le pic de raisonnement accompagne uniquement des actions classées comme inspection, avant le premier signal d’édition. Aucun appel ne porte de marqueur de lancement de suite de tests.

DeepSWE 1.1, créneau 15, Qwen4-35B-A3B-FP8 sur le point de terminaison du Hub, effort élevé. Le verdict concerne l’essai entier. Ces chiffres ne décrivent aucune exécution Pearl.

| Essai | Résolu | Entrée | Sortie | Dont raisonnement | Reste | Message (car.) | Arguments (car.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| mini 1 | oui | 420 537 | 22 148 | 15 107 | 7 041 | 547 | 23 995 |
| mini 2 | non | 346 156 | 15 436 | 11 186 | 4 250 | 507 | 13 257 |
| mini 3 | oui | 593 740 | 34 340 | 26 340 | 8 000 | 1 013 | 25 892 |
| OpenHands 1 | oui | 536 474 | 24 321 | 21 983 | 2 338 | 327 | 5 599 |
| OpenHands 2 | oui | 472 848 | 13 740 | 12 495 | 1 245 | 0 | 2 493 |
| OpenHands 3 | non | 578 267 | 26 013 | 17 220 | 8 793 | 353 | 29 657 |

| Essai | Actions | Groupes | Appels avec inspection | Avec édition | 1re édition | Rang du pic | Jetons du pic |
|---|---:|---:|---:|---:|---:|---:|---:|
| mini 1 | 29 | 9 | 17 | 6 | 13 | 11 | 7 874 |
| mini 2 | 24 | 4 | 18 | 4 | 14 | 12 | 2 770 |
| mini 3 | 28 | 8 | 17 | 4 | 12 | 6 | 9 363 |
| OpenHands 1 | 27 | 7 | 16 | 3 | 16 | 8 | 11 420 |
| OpenHands 2 | 20 | 0 | 18 | 0 | > 20 | 13 | 7 992 |
| OpenHands 3 | 24 | 4 | 13 | 6 | 14 | 10 | 4 184 |

| Phase | Appels | Avec inspection | Groupes | Sortie | Raisonnement | Part | Arguments (car.) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Avant | 84 | 79 | 30 | 105 631 | 97 185 | 92,0 % | 18 508 |
| Dès le signal | 36 | 20 | 2 | 30 367 | 7 146 | 23,5 % | 82 385 |

La seconde phase débute à l’appel portant le premier signal d’édition. Les vingt appels d’OpenHands 2 restent dans la première phase. Les marqueurs peuvent coexister, sans garantir l’exécution, la sauvegarde ou le résultat d’une commande. Un groupe réunit plusieurs actions en une réponse.

Le [détail par appel](first20.csv) conserve l’ordre des outils et des catégories, séparés par `/`. Le signe `+` réunit les catégories d’une même action. `view` indique une inspection, `edit` une édition possible, `suite` un lancement de tests et `other` l’absence de marqueur. Les longueurs comptent les caractères Unicode du champ ATIF `message` et la somme des longueurs des arguments sérialisés en JSON compact. Le reste des jetons de sortie peut inclure le protocole des outils. Il ne se déduit pas de ces longueurs.

Le [script](first20.py) compare les entrées et sorties de chaque appel aux étapes ATIF. Il lit le champ numérique `reasoning` du compteur, également vérifié dans les métriques ATIF de mini. Il contrôle les empreintes des douze fichiers ainsi que les totaux des essais dans [l’archive publique](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz). Aucun texte de la trajectoire n’est reproduit.

Vérification locale puis relecture facultative des sources publiques depuis ce dossier. La variable `BIRD` désigne la racine du dépôt contenant `bench/campaign/ovh159/public_replay.py`.

```sh
python -BP first20.py
PYTHONPATH="$BIRD/bench:$BIRD/bench/campaign" python -BP first20.py --refresh
```

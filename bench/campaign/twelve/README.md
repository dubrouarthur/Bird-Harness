# Qwen4‑35B‑A3B sur douze tâches Terminal-Bench 2.1

**Sur 12 tâches et trois essais chacune, le candidat Bird 33 réussit 24/36 en local.** Sur les six tâches communes, le résultat passe de 17/18 à 15/18. Le coût par essai évolue de -15,0 %, le nombre d’appels de -41,0 % et la durée moyenne de -20,8 %. Les six tâches ajoutées obtiennent 9/18. Bird n’a pas de rang officiel.

![Trois tentatives, coût et temps par version](progress.svg)

Le candidat 33 reste hors production car il résout moins d’essais sur les six tâches communes. La version distribuée reprend la série 31 avec un [correctif Git indépendant](../git-review/README.md). Ce correctif n’entre pas dans les mesures du candidat 33.

## Ce qui a changé

Le [panel préenregistré](../doubling.csv) passe de six à douze tâches. Le moteur reçoit au plus deux rappels guidés par les résultats des commandes après au moins dix exécutions. L’un invite à isoler un échec et l’autre à regrouper les contrôles encore nécessaires sur le fichier enregistré. Ils utilisent la version contrôlée et le résultat du processus. Aucun ne valide la tâche ni ne relance une commande. Les limites de l’agent restent inchangées.

Le candidat inclut aussi le traitement des délais explicites et le correctif des avertissements de sélection de pytest. Les évolutions de ce lot ne permettent pas d’isoler l’effet causal de chacun de ces changements.

## Mesures et évolution

| Mesure locale | 32 · communes | 33 · communes | 33 · ajouts | 33 · total |
|---|---:|---:|---:|---:|
| Essais réussis | 17/18 | 15/18 | 9/18 | 24/36 |
| Tâches réussies trois fois | 5 | 4 | 2 | 6 |
| Tâches réussies au moins une fois | 6 | 6 | 4 | 10 |
| USD au total | 0,23658 | 0,20111 | 0,57675 | 0,77786 |
| USD par essai | 0,01314 | 0,01117 | 0,03204 | 0,02161 |
| USD par réussite | 0,01392 | 0,01341 | 0,06408 | 0,03241 |
| Appels au modèle | 615 | 363 | 760 | 1 123 |
| Jetons en entrée | 7 652 528 | 3 190 680 | 9 770 128 | 12 960 808 |
| Jetons en sortie | 527 502 | 539 073 | 1 557 239 | 2 096 312 |
| Secondes par essai | 191,5 | 151,7 | 396,3 | 274,0 |
| Délais atteints | 1 | 0 | 0 | 0 |
| Arrêts pour budget | 0 | 1 | 4 | 5 |
| Indice local 70/30 | 95,50 | 91,76 | — | — |

**Fichiers à l’arrêt.** Le vérificateur de fichiers accepte 25/36 instantanés. La note principale conserve 24/36 réussites selon la règle locale fixée avant le test. Les arrêts pour budget ou délai comptent comme des échecs, y compris lorsque les fichiers passent. Cas concernés par cet écart — `sqlite-db-truncate` (essai 2). Le champ `frozen_verdict` du [relevé par tentative](proposals.csv) permet de refaire le calcul.

L’écart de résolution est de -11,1 points sur les six tâches communes. L’intervalle descriptif à 95 % va de -33,3 à 0,0 points. Les [46 656 rééchantillonnages](differences.csv) conservent les trois tentatives de chaque version pour chaque tâche tirée. Les tâches ont déjà servi au développement. Les versions n’utilisent pas de graine commune. Le calcul ne corrige ni ce biais de sélection ni la variabilité du modèle à tâche constante.

L’indice relatif local additionne 70 × taux de réussite / meilleur taux et 30 × coût minimal / coût par essai. Les deux versions sont les seules références, sur les mêmes 18 tentatives par version. Le référentiel change entre les comparaisons 27–32 et 32–33. Les indices ne sont donc pas directement comparables entre ces deux tableaux.

| Tâche | 32 | 33 | Appels 33 par tentative | USD 33 | Références publiques |
|---|---|---|---|---:|---:|
| Annulation asynchrone | ✓ ✗ ✓ | ✗ ✓ ✓ | 10, 36, 25 | 0,02668 | 51/75 |
| Planning sous contraintes | ✓ ✓ ✓ | ✓ ✓ ✓ | 12, 5, 21 | 0,01235 | 74/75 |
| Requête SPARQL | ✓ ✓ ✓ | ✓ ✓ ✓ | 10, 42, 15 | 0,02419 | 62/75 |
| Base SQLite tronquée | ✓ ✓ ✓ | ✓ ✗ ✗ | 26, 55, 43 | 0,10331 | 58/75 |
| Filtrage de journaux | ✓ ✓ ✓ | ✓ ✓ ✓ | 9, 18, 21 | 0,03151 | 69/75 |
| Synthèse par date | ✓ ✓ ✓ | ✓ ✓ ✓ | 5, 5, 5 | 0,00307 | 73/75 |
| Ajustement de spectres | — | ✗ ✗ ✗ | 60, 121, 89 | 0,10548 | 2/75 |
| Fusion de modifications | — | ✓ ✓ ✓ | 19, 11, 23 | 0,01539 | 74/75 |
| Échecs et expressions régulières | — | ✗ ✗ ✗ | 21, 3, 11 | 0,35518 | 19/75 |
| Composition LaTeX | — | ✗ ✓ ✗ | 97, 35, 33 | 0,02983 | 41/75 |
| Valeur propre maximale | — | ✗ ✓ ✓ | 106, 19, 36 | 0,05112 | 19/75 |
| Programme C et Python | — | ✓ ✓ ✓ | 16, 41, 19 | 0,01974 | 74/75 |

Chaque colonne d’essais suit l’ordre des tentatives. Une croix indique un échec, un tiret une tâche absente du panel précédent. La colonne de droite donne le nombre d’essais réussis parmi les 25 harnais publics, chacun testé trois fois. Les six tâches précédentes cumulent 387/450 réussites chez ces harnais, contre 229/450 sur les ajouts.

[Courbes à tâches constantes, code et bureautique](../trends/README.md) · [Données par série](../trends/progress.csv)

## Contrôle des documents

Le [rejeu sur huit fichiers synthétiques](office.csv) porte sur les contrôles du harnais. Aucune nouvelle génération bureautique par le modèle dans ce lot. Les huit fichiers s’ouvrent, les 14 pages converties par LibreOffice passent les 32 contrôles PDF. Le barème natif initial accepte sept fichiers sur huit. Il refuse un titre PowerPoint dont la taille de 40 points est héritée du paragraphe. Une copie avec la taille explicite produit le même texte aux mêmes coordonnées dans le PDF et passe le barème. Le [script de reproduction](office_replay.py) vérifie cette équivalence. Le deuxième barème de présentation valide 70 critères sur 70 sur ces quatre présentations de contrôle.

Sur les [24 cas Word réservés](../../quality/audit/word/v2/README.md), le barème expérimental donne 22 décisions correctes contre 18 pour le premier. Un faux refus et une acceptation indue subsistent. Les mesures d’inférence historiques sont conservées, y compris les refus. La dernière série comparable avec modèle reste la [22](../../quality/round22/README.md) avec 8/12 pour PowerPoint et 6/12 pour Word.

## Essais les plus longs en nombre d’appels

| Tâche et essai | Appels | Secondes | USD | Verdict et arrêt |
|---|---:|---:|---:|---|
| raman-fitting · 2 | 121 | 534,2 | 0,05202 | fail · budget |
| largest-eigenval · 1 | 106 | 386,9 | 0,03531 | fail · no_progress |
| overfull-hbox · 1 | 97 | 254,0 | 0,01710 | fail · answer |
| raman-fitting · 3 | 89 | 385,1 | 0,03810 | fail · no_progress |

Les [propositions du modèle](proposals.csv) comportent 811 demandes de commande et 241 demandes d’écriture ou d’édition. 8 propositions de commande reproduisent le même texte et le même dossier depuis la dernière proposition d’écriture. Ces compteurs ne prouvent ni l’exécution ni l’absence d’erreur. Une modification minime de la commande suffit à sortir de cette définition. La réussite exige à la fois un verdict positif du vérificateur indépendant et le respect des limites locales.

## Contrôles de comportement

Sur un scénario contrôlé, après modification du fichier, le moteur pouvait rejouer à 60 secondes un test demandé avec un délai de 3 ou de 150 secondes. Le candidat signale le contrôle à reprendre et garde son statut ouvert. L’agent peut demander explicitement un nouveau contrôle. Le moteur ne confond plus une relance au délai par défaut avec la demande initiale.

| [Contrôle des délais](deadline_probe.py) | [Version distribuée 31](deadlines31.csv) | [Candidat 33](deadlines33.csv) |
|---|---:|---:|
| Décisions conformes | 16/32 | 32/32 |
| Commandes réellement exécutées | 64 | 56 |
| Tours de modèle simulés | 128 | 144 |
| Vérifications encore ouvertes à la remise | 0 | 8 |

Ces 32 scénarios fixent la réussite ou l’échec du premier test, le dossier, le délai et la réponse après rappel. Les huit contrôles ouverts correspondent à des réponses simulées sans revalidation explicite. Les fichiers et les processus Python sont réels. Aucune attente artificielle de 150 secondes ni inférence n’est nécessaire. Le changement évite huit relances et coûte seize tours simulés. Le [contrôle des sélections pytest](../six_tasks/selection/README.md) passe également de 8 à 36 décisions correctes sur 36 entre 31 et 33.

## Mise en perspective avec les harnais publics

Les [25 références](references/resources.md) sont calculées sur 900 essais notés, sur ces douze tâches avec Qwen4‑35B‑A3B‑FP8 en effort élevé. Copilot CLI et mini-swe-agent obtiennent chacun 29/36. La médiane est de 25/36. Les différences d’images, de matériel, de cache, de chronométrage et de supervision excluent un classement de Bird à partir de ces chiffres.

| Moyenne par essai | Réussites | Appels | Jetons | Secondes agent |
|---|---:|---:|---:|---:|
| Bird 33, exécution locale | 24/36 | 31,19 | 418 253 | 274,0 |
| Copilot CLI, Harbor | 29/36 | 17,97 | 694 190 | 328,2 |
| Médiane des 25 références, Harbor | 25/36 | 21,36 | 1 225 363 | 574,5 |

Les compteurs Pearl donnent 0,021607 USD par essai et les réservations restantes totalisent 0,00000 USD. Les prix de l’entrée hors cache, de l’entrée en cache et de la sortie sont de 0,040, 0,003 et 0,300 USD par million de jetons. Les jetons de sortie représentent 0,62889 USD.

Le [contrôle de tarification](meter_check.py) retrouve, pour chaque essai, le nombre entier de jetons d’entrée en cache compatible avec le coût déclaré et ces trois seuls tarifs. Le compteur de cache n’a pas été conservé directement. Sur les volumes observés du candidat, la part de cache ainsi déduite est de 77,05 %. Au [barème de référence](references/resources.md), le coût simulé par essai serait de 0,006227 USD. Les bornes théoriques avec toutes les entrées en cache ou aucune sont 0,004988 et 0,010386 USD. Il s’agit d’une [analyse de sensibilité](sensitivity.csv), distincte d’une mesure par le proxy officiel.

## Protocole et limites

L’identifiant Git du candidat figé est `ee06ffbb417cff99d2733343320ca8416999f2d4`. Les [tâches publiques](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks) sont exécutées dans des conteneurs temporaires sans réseau. Les vérificateurs restent hors de l’espace de travail du modèle. Après la fin du travail, les fichiers sont figés, contrôlés puis notés séparément. Les douze bases sans solution ont échoué aux contrôles. Le CSV publie les empreintes des manifestes, sans les fichiers de travail ni les conversations.

Qwen4‑35B‑A3B via Pearl Research, effort élevé, FP8 annoncé, fenêtre de 1 048 576 jetons, plafond de 393 216 jetons par génération. Quatre essais simultanés au maximum, contre six en série 32. Le chronomètre commence après l’initialisation. Limite de 900 s, sauf la planification (1 200 s), les expressions régulières d’échecs (3 600 s) et LaTeX (750 s). À la coupure, aucun retour tardif du modèle n’est transmis à l’agent. Jusqu’à 90 s peuvent servir uniquement à récupérer la facturation. Une échéance ou coupure budgétaire compte comme échec local, même si les fichiers disponibles passent. Harbor peut noter le travail disponible à l’échéance.

Plafond du lot de 1,30 USD et de 0,212 USD par essai avec réserve anticipée d’au moins 0,160 USD avant un appel. Le lot immobilise 0,170 USD par appel en vol. Le plafond de l’essai peut ainsi être atteint alors que le montant réellement payé est bien plus faible. Les dépenses inconnues restent réservées. Les [mesures](trials.csv) séparent l’état d’arrêt du verdict.

Le panel de développement couvre **12 des 195 tâches** de la version 0.1.19 de [Harness Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard). Il reste 75 tâches Terminal-Bench 2.1 et 108 DeepSWE 1.1, soit 549 tentatives supplémentaires pour couvrir les noms localement. Les 585 essais officiels par configuration restent à réaliser dans les conditions du classement. Aucun score global des deux bancs n’est calculé.

Le [prochain palier](../next24/README.md) prévoit 24 tâches et **72 nouveaux essais**. Les images DeepSWE représentent 3,12 Go de couches compressées uniques, au-delà de l’espace disponible dans cet atelier. Aux tarifs Pearl et aux volumes avec cache des 25 références, les [simulations pour 72 essais](../next24/pricing/method.md) donnent de 2,88 à 6,02 USD, avec une médiane de 3,99 USD. Cette fourchette ne prédit pas la facture de Bird.

La [qualification communautaire](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/community_light.json) porte sur 411 essais sur trois autres modèles et coûte environ 35 USD selon ses auteurs. Le [contrôle de financement de la campagne complète](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community_eval.py#L30) exige 3 000 USD de fonds disponibles pour l’option autofinancée. Ce montant est une provision. Les deux voies dépassent le budget de cette campagne.

## Recalcul

Depuis `bench/campaign`, ces commandes n’appellent aucun modèle. Les contrôles en ligne des empreintes sont facultatifs.

```bash
python -B doubling.py --size 12 --results twelve/trials.csv
python -B -m twelve.summary --check
python -B -m twelve.meter_check
python -B -m unittest -q twelve.test_summary twelve.test_meter_check
python -B twelve/references/verify.py
python -B twelve/references/resources.py
python -B next24/schedule.py
python -B next24/pricing/pricing.py
```

Le [script de contrôle des délais](deadline_probe.py) s’utilise avec le paquet Bird de la révision examinée sur le chemin Python. Les versions 31 et 33 sont comparées avec la même suite de réponses prédéfinies. Les tableaux de résultats ne reproduisent pas les générations elles-mêmes.

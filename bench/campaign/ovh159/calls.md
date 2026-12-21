# H159 · Où passent les appels sur kgateway et FastAPI ?

**Sur FastAPI, Bird échoue en 255 appels. mini-swe-agent réussit en 49 et OpenHands SDK en 70 au premier essai.** La phase qui contribue le plus à cet écart se situe entre la première et la dernière édition détectées, avec 103 tours de plus que mini et 85 de plus qu’OpenHands. Le décalage commence avant la première édition. À ce stade, Bird a déjà consacré 76 tours aux outils, davantage que le total de chacun des deux premiers essais concurrents.

**Sur kgateway, Bird et mini échouent tous deux après 110 tours avec outils.** Les huit appels supplémentaires de Bird correspondent à cinq propositions rejetées et trois réponses sans action enregistrée. OpenHands réussit au premier essai avec 61 appels de plus que Bird. Il consacre 43 tours de plus à la phase d’édition, puis 18 de moins à la phase qui suit.

Cette analyse fige les deux premiers [verdicts de Bird](receipts.json) sur le [tirage DeepSWE 1.1](../random20/schedule.csv). Elle couvre **deux tâches sur 108**, avec un essai H159 par tâche et trois essais par référence. Pour la couverture complète, voir le [suivi de la campagne](results.md). Les répétitions du Hub renseignent sur la variabilité de chaque tâche.

## Écarts entre premiers essais

Toutes les différences sont calculées en soustrayant la référence à Bird, sur le **premier essai**. Les deux premières colonnes chiffrées décrivent les **trois essais** de chaque référence. La colonne « hors tours » mesure la différence entre les deux soldes « appels moins tours avec outils ». L’écart d’appels est la somme de cet écart et des trois écarts de phase.

| Tâche · référence | Succès Hub | Médiane appels Hub | Δ appels | Δ hors tours | Δ avant | Δ pendant | Δ après |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 · mini | 0/3 | 94 | +8 | +8 | +5 | -14 | +9 |
| 14 · OpenHands | 2/3 | 239 | -61 | +5 | -41 | -43 | +18 |
| 15 · mini | 2/3 | 56 | +206 | +7 | +64 | +103 | +32 |
| 15 · OpenHands | 2/3 | 70 | +185 | +7 | +61 | +85 | +32 |

Sur les deux premiers essais cumulés, Bird résout **0/2** en 373 appels, mini **1/2** en 159 et OpenHands **2/2** en 249. L’excédent total de 124 appels face à OpenHands combine deux mouvements opposés, −61 sur kgateway et +185 sur FastAPI. Les six essais publics de FastAPI ont chacun moins de tours que Bird dans chacune des trois phases.

## Décompte par essai et par tour avec outils

Le créneau 14 correspond à `kgateway-consistent-hash-policy` et le 15 à `fastapi-deprecation-response-headers`. Un tour regroupe les actions d’une même réponse chez Bird ou d’une même étape ATIF avec outils sur le Hub. Un groupe de deux lectures compte pour un tour et deux actions. Les appels au modèle proviennent des compteurs propres à chaque fournisseur. Un écart entre appels et tours publics ne donne pas le motif des appels supplémentaires.

La phase « avant » s’arrête juste avant la première édition détectée. La phase « pendant » englobe les deux éditions extrêmes et tous les tours intermédiaires, y compris les lectures et les tests. La phase « après » commence au tour suivant la dernière édition. Les deux dernières colonnes donnent les **rangs des tours** portant un marqueur de test, à partir de 1. Le relevé du Hub exclut de ces rangs les tours qui comportent aussi une édition.

| Tâche · essai | Résolu | Appels | Tours | Actions | Avant | Pendant | Après | 1er test | Dernier test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 · Bird H159 | non | 118 | 110 | 111 | 31 | 47 | 32 | 68 | 110 |
| 14 · mini 1 | non | 110 | 110 | 134 | 26 | 61 | 23 | 54 | 109 |
| 14 · mini 2 | non | 91 | 91 | 107 | 28 | 35 | 28 | 57 | 85 |
| 14 · mini 3 | non | 94 | 94 | 111 | 24 | 50 | 20 | 50 | 82 |
| 14 · OpenHands 1 | oui | 179 | 176 | 182 | 72 | 90 | 14 | 105 | 171 |
| 14 · OpenHands 2 | non | 259 | 255 | 276 | 41 | 195 | 19 | 62 | 247 |
| 14 · OpenHands 3 | oui | 239 | 236 | 255 | 37 | 176 | 23 | 61 | 232 |
| 15 · Bird H159 | non | 255 | 248 | 256 | 76 | 132 | 40 | 198 | 248 |
| 15 · mini 1 | oui | 49 | 49 | 59 | 12 | 29 | 8 | 29 | 47 |
| 15 · mini 2 | non | 56 | 56 | 61 | 13 | 33 | 10 | 32 | 52 |
| 15 · mini 3 | oui | 64 | 64 | 74 | 11 | 45 | 8 | 32 | 58 |
| 15 · OpenHands 1 | oui | 70 | 70 | 78 | 15 | 47 | 8 | 57 | 64 |
| 15 · OpenHands 2 | oui | 94 | 94 | 94 | 20 | 60 | 14 | 56 | 90 |
| 15 · OpenHands 3 | non | 35 | 35 | 40 | 13 | 17 | 5 | 28 | 31 |

Chez Bird, une édition correspond à une action native qui a modifié la révision. Sur le Hub, le [classement des actions](../random20/events121.py) repère une demande d’édition ou une écriture possible dans une commande. Il peut inclure une tentative infructueuse ou manquer une écriture indirecte. La comparaison situe le travail observé, sans établir le moment du premier changement utile.

## Requêtes de Bird et actions enregistrées

Dans ce tableau, les rangs et les trois phases utilisent **tous les appels au modèle**. Les trois dernières colonnes sont des comptes d’événements.

| Tâche | 1re édition | 1er envoi en écriture | 1er W | Dernière édition | Avant | Pendant | Après | Rejets | Sans action | Erreurs ou refus d’outil |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | 35 | 35 | 42 | 83 | 34 | 49 | 35 | 5 | 3 | 3 |
| 15 | 81 | 81 | 197 | 212 | 80 | 132 | 43 | 4 | 3 | 7 |

- Les premières éditions enregistrées sont deux `project_edit` (symbole `A`), aux appels 35 et 81. Le champ `first_write_request` coïncide ici avec ces rangs. Le champ `changed` ne repère le changement de révision qu’à la commande shell suivante, aux appels 37 et 82. Le [code de sauvegarde](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L1536-L1549) transmet aussi [les éditions partielles](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L1839-L1854) au processus de travail via `project_write`. Les premières écritures complètes demandées directement au moyen de cet outil (`W`) arrivent aux appels 42 et 197.
- La [projection](flow.py) conserve un groupe par appel. Ici, chaque rejet de proposition (`b`) et chaque réponse sans action (`-`) occupe un groupe entier. Aucun refus de commande répétée (`d`) n’apparaît. Les 3 et 7 erreurs ou refus au niveau de l’outil (`f`) restent dans les actions enregistrées. Leur présence ne garantit pas l’exécution du processus. Un retour de commande non nul (`e` ou `E`) forme une catégorie distincte. [Définition des résultats](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone_trace.py#L254-L286)
- **Sensibilité à la dernière édition.** Après la dernière sauvegarde native, 3 commandes sur kgateway et 11 sur FastAPI modifient encore la révision. Si on déplace la borne jusqu’à la dernière de ces commandes, aux appels 101 et 254, les trois phases en tours deviennent respectivement **31 / 65 / 14** et **76 / 172 / 0**. Un rapport généré peut suffire à modifier la révision. Le nombre de tours après sauvegarde ne mesure donc pas à lui seul un temps perdu.

## Ce que les tests permettent de conclure

Le correcteur indépendant distingue les nouveaux comportements attendus (F2P) et les contrôles de non-régression (P2P).

| Tâche | F2P réussis | P2P réussis | Fichiers dans le diff | Verdict |
| --- | ---: | ---: | ---: | --- |
| kgateway | 0/2 | 214/214 | 8 | Échec |
| FastAPI | 125/137 | 3 134/3 134 | 4 | Échec |

Les deux correctifs sont non vides. Les deux échecs de kgateway restent dans la catégorie « autre ». Les douze échecs de FastAPI sont classés comme assertions. Les contrôles partiels ne donnent aucun crédit supplémentaire dans le verdict binaire. Les tableaux publics utilisés ici ne fournissent pas ces mêmes décomptes partiels pour les concurrents.

### Commandes locales de Bird

Les trois premières colonnes chiffrées donnent des **rangs d’appel au modèle**. Les suivantes sont des comptes. L’hôte détecte 18 commandes mentionnant `go test` sur kgateway et 18 commandes de type `python -m pytest` sur FastAPI. Au premier marqueur de test, Bird a déjà effectué 17 des 22 sauvegardes natives sur kgateway et 24 des 25 sur FastAPI.

| Tâche | 1er test | Dernier test | Dernier non-zéro | Barre verticale | Tail attesté | Nouvelles commandes | Zéro stable | Révision modifiée | Ouverts | Périmés |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | 73 | 117 | 73 | 18 | 2 | 17 | 16 | 1 | 15 | 10 |
| 15 | 202 | 254 | 253 | 18 | 10 | 18 | 5 | 11 | 13 | 13 |

- Une barre verticale peut appartenir à une expression régulière. Le contrôle `checked_tail` reconnaît un sous-ensemble de commandes avec un filtre final `tail`. Sur les deux tâches, respectivement 1/2 et 5/10 de ces pipelines ont un retour non nul. [Traitement du pipeline](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/standalone.py#L258-L305)
- « Nouvelles commandes » compte les couples exacts commande et répertoire rencontrés pour la première fois après une sauvegarde. Un changement de filtre suffit à créer un nouveau couple. « Zéro stable » indique un code de sortie nul, sans dépassement de délai ni changement de révision. Même avec ce code, une sortie filtrée ou tronquée peut laisser le contrôle ouvert. Les contrôles périmés font partie des ouverts et ne sont pas des échecs établis sur la dernière révision. [Règles de preuve](https://github.com/dubrouarthur/Bird-Harness/blob/ff18b053f7f710a65fbe0649e8a216ef13aef36f/birds/canvas/work_evidence.py#L976-L1045)
- Sur FastAPI, le compteur de l’hôte relève 11 commandes de test qui modifient la révision. Le registre de Bird en relève 8 sous ses propres conditions d’admission. Les deux compteurs ont des périmètres différents. À la fin, les 13 contrôles ouverts concernent tous des révisions antérieures.

### Retours de tests du Hub, trois essais cumulés par tâche

Les deux premières colonnes comptent les [marqueurs de tests et de filtres](../random20/events121.csv). Un filtre public exige une barre suivie d’un outil reconnu. Les colonnes suivantes reposent sur une [seconde détection](../random20/signals121.py) qui exige une seule sélection reconnue dans la commande et exclut les tours avec édition. Les marqueurs négatifs ont priorité sur les positifs. Les résultats sans texte associé restent hors des trois dernières colonnes.

| Tâche · référence | Tests | Filtrés | Sélection unique | Texte associé | Négatif | Positif | Ambigu |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 · mini | 26 | 8 | 0 | 0 | 0 | 0 | 0 |
| 14 · OpenHands | 58 | 58 | 48 | 48 | 21 | 25 | 2 |
| 15 · mini | 25 | 12 | 9 | 8 | 0 | 0 | 8 |
| 15 · OpenHands | 18 | 18 | 16 | 16 | 5 | 11 | 0 |

Sur kgateway, les 26 marqueurs de mini ne donnent aucune commande exploitable par la seconde détection. Sur FastAPI, les huit sorties associées à mini sont ambiguës. Ces lacunes ne permettent pas d’inférer ce que mini a appris de ses essais. Chez OpenHands, les 76 commandes repérées sur les deux tâches portent un marqueur de filtre. Quatre essais sur six réussissent. Sur kgateway, son deuxième essai échoue malgré un marqueur local positif final sans négatif, et le troisième réussit malgré un marqueur négatif final. Aucun de ces signaux locaux ne remplace le verdict.

## Reproduction hors ligne

Depuis `bench/campaign`, les commandes suivantes vérifient les [projections par catégorie](actions.json), les deux reçus figés et les douze essais du Hub, puis recalculent les tableaux. Elles ne lancent ni modèle ni correcteur.

```sh
PYTHONPATH=..:. python -BP -m ovh159.audit_calls
PYTHONPATH=..:. python -BP -m unittest ovh159.test_audit_calls
```

[Calcul](audit_calls.py) · [Tests](test_audit_calls.py) · [Décodage des requêtes](timing.py) · [Panel du Hub](public_replay.py) · [Signaux de sortie agrégés](../random20/signals121.csv)

Qwen4-35B-A3B, effort élevé. Bird a utilisé Pearl Research avec accès local uniquement. Le Hub indique une variante FP8 pour les deux références. Les manifestes [OpenHands](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/runs/20261204-064222-qwen4-35b-a3b-fp8-full-high-92b0/run.json) et [mini](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/runs/20261204-065530-qwen4-35b-a3b-fp8-full-high-5c80/run.json) des douze essais confirment la même révision DeepSWE hors Internet. L’identité des poids reste à confirmer. Ce sous-ensemble de deux tâches ne permet ni d’isoler l’effet du harnais, ni d’attribuer un gain causal, ni d’établir un classement officiel.

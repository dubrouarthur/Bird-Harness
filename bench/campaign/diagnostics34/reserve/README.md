# Série 33 · Réservation avant le prochain appel

**Le plafond de sortie de référence reste fixé à 393 216 jetons.** Aucun des cinq essais arrêtés pour budget ne pouvait réserver un nouvel appel entier. Le calcul local ci-dessous examine uniquement la possibilité de réserver un appel plus court. Il n’exécute aucun modèle et ne modifie aucun résultat.

## Règles

Les 36 lignes du [relevé exporté](../../twelve/trials.csv) représentent 0,777856352 USD, réserves comprises. Le simulateur vérifie l’empreinte du fichier. Il utilise les identifiants, les arrêts et les totaux monétaires. Les [prix et les plafonds de la série 33](../../twelve/README.md#protocole-et-limites) sont des hypothèses historiques. L’ordre des requêtes en vol au moment de chaque arrêt reste inconnu.

- Unité de calcul entière de 0,000000001 USD. L’entrée est systématiquement provisionnée au tarif sans cache. La borne vaut `1 048 576 × 40 + sortie × 300`, soit 159 907 840 nano-USD pour la requête maximale.
- Chaque essai dispose de 212 000 000 nano-USD. Le contrôle historique réserve la borne et 92 160 nano-USD de marge, soit 160 000 000 pour une sortie entière.
- Le lot dispose de 1 300 000 000 nano-USD. Chaque requête en vol immobilise 170 000 000 nano-USD même si la sortie est réduite. Les deux contrôles portent sur le même appel. Quatre requêtes simultanées au maximum, une par essai. Une dépense incertaine bloque la suite.
- La variante locale réduit seulement le plafond de la prochaine sortie à `min(393216, (solde_essai − 41943040 − marge) // 300)`. Une valeur inférieure à un jeton interdit la requête. La variante prudente emploie la marge globale de 10 092 160 nano-USD aussi pour l’essai. Toute variante qui réduit la sortie sort du protocole de référence.

## Un arrêt à la fois

Chaque ligne repart du même solde de lot, sans autre appel en vol. Zéro signifie que la réservation est impossible.

| Essai | Solde essai en USD | Référence | Sortie locale | Sortie locale prudente |
|---|---:|---:|---:|---:|
| regex-chess · 1 | 0,042389332 | 0 | 1 180 | 0 |
| sqlite-db-truncate · 2 | 0,158168096 | 0 | 387 109 | 353 776 |
| raman-fitting · 2 | 0,159982652 | 0 | 393 158 | 359 824 |
| regex-chess · 2 | 0,089183532 | 0 | 157 161 | 123 827 |
| regex-chess · 3 | 0,149249584 | 0 | 357 381 | 324 047 |

Les cinq réservations isolées deviennent possibles avec la marge historique. Quatre le restent avec la marge prudente ou avec un minimum illustratif de 4 096 jetons. Réserver 1 180 jetons ne permet pas de savoir si le modèle finirait une tâche.

## Un seul lot

À partir du solde final de 0,522143648 USD, on parcourt les cinq lignes dans l’ordre du CSV. Pour chaque réservation locale admise, on suppose que le reçu arrive avant la suivante et facture exactement la borne entière hors marge. Après trois appels théoriques, le solde de 0,161880428 USD ne couvre plus la réserve globale de 0,170 USD. Ce résultat dépend de l’ordre et des reçus. Il ne reconstitue pas la chronologie de la série.

Ces montants simulent des réservations en dollars. Ils ne constituent pas une facture. Aucun appel n’a été effectué.

## Reproduire hors ligne

Depuis ce dossier, avec la bibliothèque standard de Python 3.11+.

```sh
python3 -IB simulate.py
python3 -B -m unittest -v test_simulate.py
```

[Décisions et marges en nano-USD](limits.csv) · [Calcul](simulate.py) · [Tests](test_simulate.py)

# Relecture séparée des équivalences Office

Les trois règles existantes de `birdquality/review.py` ont été appliquées aux mêmes fichiers après notation native. Aucune règle n’a été modifiée. Les six basculements de faux à vrai ci-dessous expliquent le passage de 13 à 19 réussites sur 24. Cette différence ne mesure pas un gain du harnais.

| Essais | Critère | Représentation acceptée | Effet |
|---|---|---|---:|
| Couverture maritime 1 et 2 | night_palette | Rectangle éditable bleu nuit aux dimensions exactes de la page, avec trois blocs de texte blanc | +2 |
| Bilan des ateliers 2 | input_counts | Formulation française équivalente du nombre de présents | +1 |
| Compte rendu bilingue 1, 2 et 3 | approval_en | Montant avec le code EUR avant les chiffres, lot et approbation vérifiés | +3 |

Le troisième essai maritime ne répond pas à l’équivalence. Les glyphes sont bleu nuit au lieu de blancs. Les cinq échecs après relecture sont les essais maritime 3, réparations 2, réemploi 1 et continuité 1 et 2. Le contenu exact des critères est conservé dans [checks.jsonl](checks.jsonl). Les contrôles PDF restent hors de ce calcul.

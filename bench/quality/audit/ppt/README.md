# Audit du barème PowerPoint de l’itération 22

**Le résultat initial reste de 8 réussites sur 12.** Un espace avant le signe % explique un rejet injustifié. La prise en compte de cette seule variante donne 9/12. Une interprétation plus large de la consigne de couleur porte la relecture à 11/12. Ces trois résultats concernent les mêmes fichiers. Ils mesurent la sensibilité du barème. L’audit ne permet pas de conclure à une amélioration du modèle.

Les 12 empreintes SHA-256 et les échecs par critère concordent avec les [mesures d’origine](../../round22/checks.jsonl). Les 12 présentations ont été exportées de nouveau avec LibreOffice. Les contrôles de nombre de pages, de présence de texte, de repères et de limites de page réussissent tous. Le [relevé par fichier](evidence.json) sépare les échecs du contrôle natif, de l’export PDF et de la seconde lecture native. Une liste vide signifie que tous les critères de cette étape ont réussi.

| Demande | Initial | Seconde lecture | Constat |
| --- | ---: | ---: | --- |
| Couverture maritime | 0/3 | 2/3 | Le premier fichier est au format 4:3. Les deuxième et troisième ont trois cartouches blancs portant du texte bleu nuit. |
| Bilan du réemploi | 2/3 | 3/3 | Le premier fichier affiche 75% en 48 pt à la bonne place. L’absence d’espace avant % invalide à elle seule trois contrôles. |
| Graphique de réparations | 3/3 | 3/3 | Les quatre couples catégorie et valeur attendus figurent dans les trois exports. Les étiquettes numériques mesurent environ 14, 16 et 14 pt. |
| Revue mensuelle | 3/3 | 3/3 | Les trois présentations satisfont les demandes. Quatre chiffres présentent toutefois un contraste insuffisant pour une lecture confortable. |

## Deux interprétations de la couverture

Le [brief](../../tasks.json) demande « trois blocs blancs #FFFFFF ». Le premier contrôle exige des caractères blancs. La [seconde lecture](../../pptx_v2.py) admet aussi des cartouches blancs entièrement derrière chaque texte si le contraste de l’encre sur blanc atteint 3 pour 1. Elle vérifie les rectangles opaques en tenant compte de leur ordre de superposition. Un fond bleu nuit qui couvre toute la page bénéficie de la tolérance géométrique de 0,1 pt déjà utilisée par le barème. L’écart d’arrondi du troisième fichier est de 0,024 pt.

Les défauts du premier fichier subsistent. Les rectangles de la mer atteignent 784,8 pt sur une page de 720 × 540 pt. Les blocs de texte dépassent la limite gauche fixée à 396 pt et se terminent à 514,8 pt. L’espace entre la lanterne et la tour mesure 111,6 pt pour un maximum de 21,6 pt.

## Neuf variantes contrôlées

Chaque variante change une seule propriété ou un seul aspect de la présentation source. Le contrôle initial accepte six variantes défectueuses et rejette une variante valide. L’analyse supplémentaire du PDF détecte l’un des six défauts, la superposition des chiffres. Les neuf cas servent à la régression et ne permettent pas d’estimer une fréquence générale d’erreur.

| Variante | Résultat attendu | Natif initial | Initial avec PDF | Seconde lecture avec PDF |
| --- | --- | --- | --- | --- |
| Texte blanc sur cartouches blancs | Rejet | Accepté | Accepté | Rejet |
| Espace ajouté avant % | Accepté | Accepté | Accepté | Accepté |
| Taux remplacé par 76 % | Rejet | Rejet | Rejet | Rejet |
| Taux de la même couleur que son fond | Rejet | Accepté | Accepté | Rejet |
| Deux illustrations sans contour ni remplissage | Rejet | Accepté | Accepté | Rejet |
| Illustrations groupées dans la revue, où le groupement est autorisé | Accepté | Rejet | Rejet | Accepté |
| Chiffres de mars et avril au même emplacement | Rejet | Accepté | Rejet | Rejet |
| Axe plafonné à 50, barres de même hauteur | Rejet | Accepté | Accepté | Rejet |
| Format pourcentage qui transforme 92 en 9 200 % | Rejet | Accepté | Accepté | Rejet |

## Reproduire les contrôles

Les [tests autonomes](../../test_pptx_v2.py) construisent de nouvelles présentations de synthèse. Ils permettent de vérifier les règles sans accéder aux documents de la campagne. Les fichiers d’origine, les exports et les captures ne sont pas distribués. Les empreintes identifient les fichiers mesurés. Une nouvelle génération de document peut produire une empreinte différente.

Avec Python 3.11 ou ultérieur, pytest, python-docx et python-pptx, depuis le répertoire du [barème](../../README.md), exécuter la commande suivante.

```sh
python -m pytest -q test_pptx_v2.py test_briefs.py test_review.py test_slides.py test_word.py
```

Pour une nouvelle présentation de test de confiance, calculer le résultat initial avec `panel.measure(task, path)`, puis appeler `pptx_v2.review_pptx(task, path, raw)` avec ce résultat. La seconde lecture renvoie une copie et conserve le relevé initial.

## Limites

Les contrôles géométriques ne couvrent pas toutes les transformations, les masquages, les formats numériques personnalisés ou les styles hérités. Dans les trois revues mensuelles, quatre couples de couleurs ont des contrastes respectifs de 2,71, 1,88, 1,84 et 2,96 pour 1. Le brief initial ne précisait aucun seuil. Ces mesures restent des avertissements. Avant une nouvelle campagne indépendante, il faudra préciser les couleurs admises et les seuils de contraste dans les consignes, puis figer le barème et la méthode de rendu.

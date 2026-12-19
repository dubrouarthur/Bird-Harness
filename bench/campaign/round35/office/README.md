# Office · tests de non-régression de la série 35

Le modèle est remplacé par un scénario fixe. Après une lecture, il prétend à tort que le livrable est terminé. La boucle détecte le fichier manquant, demande la correction puis vérifie la création et la réouverture du fichier. Les trois traitements passent par le véritable exécuteur et un répertoire temporaire indépendant. Le contrôle final relit chaque fichier sans le modifier.

| Version | Word | PowerPoint | Excel | Somme après recalcul |
|---|---|---|---|---:|
| [Stable](reference-life.csv) | ✓ | ✓ | ✓ | 110 |
| [Candidate](frozen-life.csv) | ✓ | ✓ | ✓ | 110 |
| [Candidate, lecture bornée](frozen-bounded.csv) | ✓ | ✓ | ✓ | 110 |

Chaque essai compte cinq réponses simulées et trois actions effectuées. Word contient un tableau, la troisième diapositive un graphique natif avec trois valeurs, le classeur une formule et une série liée aux données. La ligne Excel est insérée **avant** de construire les formules. Ce scénario ne mesure donc pas le déplacement de formules déjà présentes. LibreOffice recalcule les trois montants 50, 30 et 30 puis le total 110. Après enregistrement, la plage et la formule sont vérifiées. Une conversion a dépassé le délai initial de 80 secondes et a été relancée avec 180 secondes. Les trois variantes ont été reproduites. Aucun gain de vitesse ne peut en être déduit.

## Contrôle des fichiers déjà créés

Les [résultats de la stable](reference-replay.csv) et [ceux de la candidate](frozen-replay.csv) sont identiques sur huit exports. Les 32 contrôles des PDF réussissent sur 14 pages et les 70 critères de la deuxième grille PowerPoint sont validés. La première grille donne 99/100. Elle ne reconnaît pas un titre de 40 points hérité du masque. Ces contrôles se recouvrent. On ne peut pas les additionner au taux de résolution des tâches de code ou en déduire une amélioration des illustrations.

## Reproduire le cycle de création

Dans un environnement Linux de test propre avec une copie de confiance de Bird, ses dépendances et LibreOffice, utiliser le Python de cet environnement et un dossier temporaire hors de la copie. Le scénario n’accepte aucun document utilisateur, ne fait pas d’appel réseau et ne nécessite aucune clé. Les commandes de création et de vérification de la recette sont écrites dans le fichier de test. Utiliser uniquement des sources de confiance dans un environnement isolé sans secrets.

```sh
python3 -IB lifecycle.py /path/to/bird-checkout default
```

Le mode `bounded` nécessite une version qui accepte `to_line`. L’option `--skip-calc` omet le contrôle LibreOffice. La révision exacte de chaque version est indiquée dans le [rapport du pilote](../report.md).

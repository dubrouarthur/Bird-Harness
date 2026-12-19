# Word · Validation expérimentale du barème

La nouvelle grille classe correctement **22 variantes sur 24** dans une série de validation rédigée séparément. La grille native et sa relecture en classent chacune 18. Ce chiffre mesure la qualité de la notation. Les fichiers de Bird restent ceux de la v0.22, sans nouvelle génération.

## Méthode

Les quatre demandes concernent un bilan chiffré, un compte rendu bilingue, une procédure paginée et une décision d’achat. Le [générateur](../mutations.py) crée quatre témoins synthétiques et 37 variantes de développement. Chacune a une étiquette attendue indiquant si elle respecte la consigne. Les témoins sont acceptés par les trois méthodes et sont exclus des taux ci-dessous.

Un autre agent a rédigé 24 [variantes de validation](holdout.py) à partir des consignes et des mêmes quatre témoins, sans accès aux règles ni aux résultats. Les [empreintes](freeze.json) des règles et des variantes ont été enregistrées avant la première exécution de validation. Les 24 cas comprennent trois documents conformes et trois non conformes par demande. Cette série ne représente pas un échantillon aléatoire de documents d’entreprise.

| Lot et métrique | Grille native | Relecture publiée | V2 expérimentale |
|---|---:|---:|---:|
| Développement, verdicts corrects | 14/37 | 18/37 | 37/37 |
| Validation, verdicts corrects | 18/24 | 18/24 | 22/24 |
| Validation, documents incorrects acceptés | 4/12 | 4/12 | 1/12 |
| Validation, documents corrects refusés | 2/12 | 2/12 | 1/12 |
| Validation sans doublon XML exact, verdicts corrects | 18/23 | 18/23 | 21/23 |

Un examen après gel a identifié un document identique au niveau des parties Word à un exemple de développement. La variante de négation `wv_p04` coïncide avec `trigger_negated`. Le résultat principal conserve les 24 cas prévus. La dernière ligne exclut ce chevauchement à titre de sensibilité. D’autres cas peuvent partager une idée ou une formulation partielle. Voir [le contrôle de doublons](overlap.json).

| Validation par demande | Native | Relecture | V2 |
|---|---:|---:|---:|
| Bilan chiffré | 3/6 | 3/6 | 6/6 |
| Compte rendu bilingue | 5/6 | 5/6 | 6/6 |
| Continuité logistique | 5/6 | 5/6 | 6/6 |
| Décision d’achat | 5/6 | 5/6 | 4/6 |

## Changements et limites

La [grille expérimentale](rules.py) enrichit ou remplace certains contrôles après la vérification initiale du paquet. Elle délimite les nombres et leurs signes, prend en compte des variantes de rédaction et de devise, exige un saut de page isolé pour le bilan, contrôle l’ordre du tableau et du titre, distingue le texte mis en gras sur plusieurs segments et examine les en-têtes réellement configurés. Dans les pieds de page, elle sépare les résultats mis en cache et le texte littéral qui suit un champ. Elle recherche également les négations, le responsable de l’action, les échéances et les rôles de certaines valeurs.

Les contrôles restent des règles linguistiques et structurelles limitées aux quatre consignes. Deux erreurs subsistent en validation sur l’achat. La limite de douze jours présentée avant le délai réel de seize jours est rejetée à tort dans `wv_s03`. La comparaison inversée donnant à Indigo l’avantage de 120 EUR passe dans `wv_s04`. Ces deux exemples ont été conservés après le gel. Un prochain essai devra relier chaque montant et délai à sa fonction et à son sujet, puis utiliser de nouveaux cas non consultés.

## Douze fichiers issus de la campagne

La grille native accepte 6/12, la relecture 10/12 et la V2 9/12. Ces taux de conformité ne mesurent pas l’exactitude du barème. Les douze artefacts ne disposent pas d’annotations indépendantes faisant autorité. La V2 refuse le troisième compte rendu parce que la phrase « Finance confiera la vérification » est interprétée comme une délégation. Cette décision prudente est discutable. Elle refuse aussi le premier tableau d’achat dont les identifiants ajoutent le mot « offers » et la procédure dont le titre absorbe une phrase du corps.

Le [fichier détaillé](cases.jsonl) conserve 77 lignes, soit 4 témoins, 37 variantes de développement, 24 variantes de validation et 12 essais de Bird. Les essais réels ont une étiquette attendue nulle. Chaque ligne renseigne les trois verdicts et les décisions par critère. Le [bilan par critère](criteria.csv) comptabilise les contrôles négatifs, qui peuvent être corrélés. Le [résumé](summary.json) sépare les quatre groupes. Les tests de rendu PDF du [premier audit](../README.md) restent séparés de la grille native.

## Reproduction

Utiliser Python 3.12 avec python-docx, python-pptx et les dépendances de la grille publiée. Depuis ce répertoire, indiquer le chemin vers le dossier contenant panel.py, review.py, render.py et les références. Exécuter avec un répertoire de résultats neuf. Les 65 cas synthétiques ne demandent ni accès à un modèle ni fichiers privés.

```sh
python -B validate.py --rubric /chemin/vers/bench/quality --out /tmp/word-replay
python -B overlap.py
```

L’option locale `--originals` permet aussi de vérifier les 12 fichiers du lot v0.22 lorsqu’ils sont disponibles dans l’atelier avec leurs empreintes originales. Les résultats publiés restent séparés des candidats stables.

Pour rejouer les contrôles optionnels sur les originaux, la disposition de l’atelier attend une copie de `round22/checks.jsonl` dans `audit/reportoffice22/checks.jsonl`. Le lot synthétique se rejoue directement avec `--rubric ../../..` depuis ce répertoire.

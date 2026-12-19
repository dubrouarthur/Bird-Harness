# Bird · évolution à tâches fixes

Sur les six tâches de code répétées, **la série 33 perd deux réussites sur 18** par rapport à la série 32. Le coût par réussite passe de 0,01392 à 0,01341 USD. Les deux réussites perdues concernent SQLite. Ces observations locales ne permettent ni d’attribuer l’écart à une modification précise ni d’établir un rang Harness Hub.

![Réussites par version en code, PowerPoint, Word, ensemble Office et rendu PDF](progress.svg)

Le [CSV des mesures](progress.csv) donne les effectifs, pourcentages, variations en points et coûts. Chaque courbe relie uniquement des essais du même panel et du même protocole déclaré. L’axe horizontal énumère les séries testées. Une version absente ne vaut jamais zéro.

## Code

- Les [séries 26 et 27](../repetitions.md) et les [séries 32](../six_tasks/README.md) et [33](../twelve/) ont quatre tâches en commun, avec trois essais par tâche. Les deux dernières séries reprennent aussi les deux tâches de journaux. Ces deux courbes partagent donc douze essais par version. Leurs effectifs et coûts ne s’additionnent pas.
- Les six ajouts de la série 33 restent dans le rapport de cette série. Ils n’ont aucun point de comparaison antérieur à protocole identique.
- Le modèle annoncé est Qwen4-35B-A3B chez Pearl Research, effort élevé. Le catalogue indiquait FP8 pour 32 et 33. La précision n’avait pas été relevée pour 26 et 27. La coupure du tracé marque cette incertitude. La charge, le cache et l’identité exacte des poids peuvent varier.
- Les coûts de code reprennent la colonne `usd_with_reserves`. Les échecs restent dans la dépense totale, divisée par le nombre de tentatives ou de réussites. Les chiffres indiquent les mesures locales, sans conversion aux prix du classement.

## Bureautique

Le graphique reprend la [série 2 de référence](../../quality/README.md), puis les séries [20](../../quality/round20/README.md), [21](../../quality/round21/README.md) et [22](../../quality/round22/README.md). Ce sont les quatre lots évalués ici sur les mêmes huit demandes avec trois essais chacune. Les vérifications ultérieures de fichiers préparés sans modèle ne prolongent pas ces courbes.

Les résultats PowerPoint et Word utilisent le barème natif initial. Le total Office regroupe ces deux ensembles. Le rendu PDF teste les mêmes productions converties par LibreOffice, avec quatre contrôles portant sur les pages non vides, le nombre de pages, les repères textuels et les limites de page. Les deux fichiers absents en série 21 comptent comme des échecs. Un rendu PDF conforme ne garantit ni l’éditabilité ni la qualité visuelle. Les coûts d’inférence Office proviennent de `cost_usd` et excluent la conversion. Les coûts absents du CSV restent vides.

## Contrôles de développement

![Paires de versions comparées pour les décisions d’édition, la lecture des suites, la livraison Git et les vérifications](controls.svg)

Les panels ciblent des erreurs connues. Chacun compare deux versions sur les mêmes cas. Les quatre sources détaillent [les éditions](../guards/README.md), [les sorties des suites de tests](../guards/runners.md), [la livraison Git](../delivery/README.md) et [la portée des vérifications](../scope/README.md). Ces résultats ne s’ajoutent pas aux essais avec modèle.

## Reproduction hors ligne

Depuis la racine du dépôt, avec Python 3.10 ou plus récent et sa bibliothèque standard, la première commande reconstruit les fichiers et la seconde vérifie leur contenu sans écrire.

```sh
python3 -B bench/campaign/trends/progress.py
python3 -B bench/campaign/trends/progress.py --check
```

Le script exige par défaut les 36 essais publiés de la série 33. L’option `--series33` accepte aussi un CSV du même format contenant exactement les 18 essais communs. Les deux entrées doivent produire les mêmes courbes. Une tâche remplacée, une répétition manquante ou une version de code inattendue arrête le calcul. La colonne `change_pp` reste vide au premier point de chaque protocole.

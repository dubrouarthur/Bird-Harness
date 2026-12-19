# Retour des lignes après édition

L’[extension Oppi](https://github.com/huggingface/oppy) renvoie les nouvelles lignes numérotées. Bird reprend ce principe. Les positions tiennent compte de tous les remplacements précédents du lot. Le terminal peut départager deux correspondances en indiquant le numéro de ligne dans le fichier original. Le retour produit par le terminal après une sauvegarde reprend uniquement les fragments écrits, avec un plafond de 800 caractères. Une suppression renvoie sa ligne d’origine. Un échec indique où relire, sans reproduire les lignes voisines.

| Mesure locale du terminal | [Avant](v024.json) | [Après](v026.json) |
|---|---:|---:|
| Fichier final correct, y compris les refus sans mutation | 6/6 | 6/6 |
| Présence des repères attendus ou de la troncature | 2/6 | 6/6 |
| Texte voisin reproduit lors des deux refus | 2/2 | 0/2 |
| Caractères du retour sur quatre succès | 113 | 472 |
| Caractères du retour sur les deux refus | 583 | 205 |

Le test cherche des marqueurs de présentation. Les quatre succès coûtent davantage de caractères. Les effets sur les relectures ultérieures, le coût d’une conversation entière et le score de résolution restent à mesurer. La sélection des six cas a guidé le développement. Ce tableau ne fait pas partie du classement.

Le site possédait déjà des extraits numérotés. La nouvelle logique de position est commune avec le terminal. Elle couvre aussi les suppressions, les extraits trop longs et les lots qui décalent les lignes. Le site préserve ses consignes de relecture et l’indentation visible. Le test web vérifie les versions conservées par le dépôt local de Bird.

### Reproduire sur les deux versions

Depuis une copie à jour du dépôt autonome, avec Python 3.11 ou ultérieur et les dépendances du projet installées, exécuter les commandes suivantes. Le script ne sollicite aucun modèle.

```sh
tmp=$(mktemp -d)
for rev in 4d6ab47 a22fd01
do
  mkdir "$tmp/$rev"
  git archive "$rev" birds | tar -xf - -C "$tmp/$rev"
  PYTHONPATH="$tmp/$rev" python -PB bench/campaign/edits/measure.py
done
python -B -m pytest -q tests/test_edit_feedback.py
```

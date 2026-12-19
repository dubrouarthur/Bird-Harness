# Couverture partielle avec pytest

**8/36 → 36/36 décisions correctes.** Nous avons testé les modules de verdict des versions [31](https://github.com/dubrouarthur/Bird-Harness/tree/ae94c04d7b5f1223185efaae44912eb58380fc3d) et 32p (révision locale) sur les mêmes sorties de pytest 9.2.0. Les deux modules reçoivent les résultats réels des commandes et une révision simulée. La boucle du modèle, la VM de production et le classement Harness Hub ne sont pas évalués ici.

| Décision attendue | [31](pytest31.csv) | [32p](pytest32.csv) |
|---|---:|---:|
| Garder la vérification ouverte après un avertissement, seul ou suivi d’un test ciblé ou d’un succès dans un autre dossier | 0/24 | 24/24 |
| Accepter le passage complet après correction du fichier en échec | 0/4 | 4/4 |
| Accepter le passage complet après suppression du fichier obsolète | 4/4 | 4/4 |
| Accepter une sélection sans historique d’échec | 4/4 | 4/4 |

## Méthode

Un premier échec alimente le cache de pytest avant le début des observations de Bird. Nous demandons ensuite une sélection qui exclut le fichier en échec, puis reproduisons le cas où ce fichier a disparu. Le code de sortie est zéro dans les deux cas. En mode normal, pytest signale que des échecs précédents restent hors sélection. Cet avertissement ne signifie pas que les tests exécutés viennent d’échouer.

Le [programme](probe.py) exécute 40 commandes dans des dossiers temporaires, dont huit initialisations de cache et quatre contrôles silencieux. Il combine ces sorties en neuf configurations pour chacun des quatre alias `--lf`, `--last-failed`, `--ff` et `--failed-first`. Les 36 configurations sont corrélées. Le passage entre deux commandes inclut une sérialisation JSON du registre. Les CSV agrègent les seuls indicateurs. `is_open` décrit une vérification encore à mener et `eligible` indique si le contrôle peut servir de preuve sur la révision courante. `ok` exige leur concordance avec le résultat attendu, un résumé cohérent et la conservation du vrai code de sortie.

**Limite.** Lors du premier lancement avec `-q` et un fichier sélectionné, pytest a masqué cet avertissement pour les quatre alias. Cette absence est vérifiée séparément et exclue du score. Les seules sorties visibles ne permettent pas de reconstituer tous les échecs historiques.

## Contrôle des fausses alertes

Le premier candidat 32 prenait une ligne reproduite dans le texte d’un test pour un avis de collecte. Sur cinq rapports pytest réels, deux déclenchaient ce problème avec `-rP` et `-s -q`. La révision **32p** exige que la ligne suive le comptage des tests collectés, ou qu’elle figure en tête d’un rapport tronqué avec une option explicite de cache. Dans les deux interfaces, les cinq rapports restent valides après correction. Les cas de texte imitant tout un bloc de collecte restent ambigus.

Le [contrôle de non-régression](parity.csv) rejoue 160 séquences de commandes sans les quatre options de cache. Les réponses du modèle et du terminal sont simulées. Les 160 résultats de la CLI restent identiques à ceux de la version 31, avec 551 tours et 297 commandes dans chaque version. Côté Atelier, 142 résultats sont identiques et 18 faux succès disparaissent. Ces 18 cas concernent des préfixes d’environnement suivis d’une suite sans tests, entièrement ignorée ou contradictoire. Le total reste à 297 commandes dans chaque version. Ces compteurs ne mesurent aucun coût d’inférence. Le correctif reste en évaluation.

Cette mesure cible 32p. Les [essais du modèle](../README.md) ont porté sur la révision expérimentale 32, avant la correction des sorties imprimées. La révision 32p n’a pas de score Qwen propre.

## Recalcul et limites de reproduction

Le module de la série 31 est publié. Le candidat expérimental 32p reste local sous `07ff4640af8cc8b0ca249dd8ce90aed7ccf5d1b2`. Les fichiers de résultats et le protocole sont disponibles pour audit. Le [script](probe.py) peut comparer deux copies locales de Bird en lui passant le chemin de chacune et un répertoire de résultats existant. L’exécution initiale utilisait Python 3.12 et pytest 9.2.0. Pour vérifier les décomptes publiés, lancer `python -B -m unittest -q test_six.PytestSelection` depuis `bench/campaign`.

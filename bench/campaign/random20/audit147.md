# H147 · Garder le fil entre deux corrections

[Code expérimental](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) · [Comparaison des six tâches](audit146.md) · [Comptages publics](flow147.csv) · [Protocole](study121.md)

Sur dix tâches DeepSWE 1.1 en commun, H139 en a résolu 3, H117 en a résolu 4 et OpenHands SDK en a résolu 9. Sur les six échecs propres à Bird, H139 a consommé 1 733 appels contre 814 chez OpenHands. Cet écart mesure une sélection de cas difficiles pour Bird. Les trajectoires historiques de Bird ne permettent pas d'attribuer ces 919 appels supplémentaires à un mécanisme unique.

## Que se passe-t-il juste après une édition ?

Les [18 tentatives publiques](batch146.csv) d'OpenHands couvrent ces six exercices à raison de trois essais chacun. Cinq exercices permettent de comparer, à tâche identique, la moyenne des deux succès à l'unique échec. Le sixième, réussi trois fois, ne participe pas à ce contraste. Les cinq exercices ont le même poids. Un tour regroupe tous les outils demandés ensemble. Les séries de lectures comptent les tours compris dans une série de trois lectures consécutives ou plus.

| Comportement d'OpenHands SDK | Succès | Échec |
|---|---:|---:|
| Édition suivie d'une autre édition au tour d'outil suivant | 57,5 % | 40,7 % |
| Tours de lecture entre les éditions | 37,6 % | 46,1 % |
| Tours dans des séries de lectures | 53,8 | 76,0 |
| Lectures en décomposant les commandes groupées, estimation | 120,0 | 151,8 |

Sur chacun des cinq exercices, la part des lectures pendant la phase d'édition est plus faible dans les essais réussis. L'écart reste entre 6,4 et 10,5 points quand on retire un exercice à la fois. La décomposition des commandes est heuristique. Une difficulté non résolue peut à elle seule provoquer davantage de lectures. Interdire ces lectures serait une conclusion injustifiée.

## Ce que Bird change

L'[éditeur d'OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/file_editor/editor.py#L262-L295) restitue des lignes numérotées après l'édition. H147 fournit un extrait issu de l'écriture confirmée dans les limites déjà consultées. Il ne donne aucun droit de modification supplémentaire. La continuité entre les éditions repose sur une vérification distincte.

* Une sauvegarde dans Git invalidait des lectures pourtant toujours exactes. Pour une substitution confirmée sur une seule ligne, le harnais peut conserver jusqu'à quatre pages déjà consultées. Il contrôle les limites et le contenu avant de réutiliser une sélection. Une lecture tronquée, une modification extérieure ou un changement de structure imposent une nouvelle vérification.
* Un changement de l'index Git et un changement de HEAD ont des effets différents. H147 distingue ces observations et les chemins visés pour éviter les refus de commandes utiles.
* Les modules Python distincts d'une même suite ne sont plus confondus en présence d'options finales. Un contrôle de douze modules indépendants en atteint douze contre neuf auparavant et expose l'échec du dernier. Les répétitions identiques restent surveillées.

## Contrôle local à décision identique

Le [rejeu](replay147.py) appelle la CLI dans des dépôts temporaires avec un modèle simulé. Il vérifie les octets du résultat. La stratégie séquentielle relit une page uniquement si la ligne nécessaire a disparu du contexte disponible. Le témoin regroupe les changements indépendants dès le départ.

| Cas | Actions H146 | Actions H147 | Relectures H146 → H147 |
|---|---:|---:|---:|
| Deux substitutions | 5 | 4 | 1 → 0 |
| Trois substitutions | 8 | 6 | 2 → 0 |
| Quatre substitutions | 11 | 8 | 3 → 0 |
| **Total séquentiel** | **24** | **18** | **6 → 0** |
| Témoin groupé, total | 12 | 12 | 0 → 0 |

Les sorties d'outils cumulées dans les contextes précédant ces actions passent de 11 120 à 7 343 caractères en séquentiel. Les [résultats H146](context146.csv) et [H147](context147.csv) mesurent un comportement mécanique. Il reste à mesurer les décisions de Qwen, les appels, les coûts et le taux de résolution. H117 reste la version stable.

## Reproduction et limites du classement

Depuis la racine du dépôt, avec les dépendances de Bird installées, exécuter le rejeu une fois par révision. La commande de comparaison des trajectoires lit uniquement les agrégats locaux.

```sh
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -m random20.flow147
python -m random20.contrast147
PYTHONPATH=/path/to/checkout python bench/campaign/random20/replay147.py
```

Le tirage gelé porte sur 20/195 tâches (10,26 %), dont 11 DeepSWE 1.1 hors Internet avec boucle locale et 9 Terminal-Bench 2.1 en ligne. Seules les premières tentatives à verdict indépendant sur les mêmes tâches entrent dans la comparaison. Les diagnostics et les frais des tentatives interrompues restent séparés. Le fournisseur d'inférence de Bird diffère de celui du Hub. Aucun rang officiel ne découle de ce rejeu.


## Campagne Qwen

[Révision et identifiants des trois lots](run147.json) · [Collecteur hors ligne](collect147.py)

Les trois lots ont été lancés le 21 décembre 2026 après 4 730 tests locaux réussis et quatre ignorés. Ils reprennent les mêmes créneaux, règles réseau, plafonds et profil de modèle que H139. Pour préserver les premiers compteurs dans les journaux limités en taille, le détail par outil reste en fin de tâche et ne se répète plus dans chaque relevé intermédiaire. Les plafonds cumulés du compteur d'inférence des trois lots sont de 4,40 USD, hors hébergement. Un plafond ne constitue pas un coût observé.

Pour consolider, utiliser les lignes du contrôleur par lot, vérifier le profil, la révision, le créneau et le verdict indépendant. Le collecteur refuse les doublons incohérents et vérifie que le détail des motifs de refus correspond bien au total. N'ajouter aux courbes que les tâches avec un verdict. Les résultats courants figurent dans le [tableau des essais](../../../README.md).

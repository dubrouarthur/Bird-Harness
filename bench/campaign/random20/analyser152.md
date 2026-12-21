# Du classement aux décisions du harnais

21 décembre 2026 · Qwen4-35B-A3B-FP8 · effort élevé

**Les 1 500 essais de référence du tirage sont inchangés.** Le croisement du [bucket](https://huggingface.co/buckets/harness-hub/harness-leaderboard) et du [Traj Analyser](https://huggingface.co/spaces/harness-hub/traj-analyser) met en évidence un problème de reproductibilité et une limite de la validation locale. Il ne fournit aucun nouvel essai Bird.

## Un tableau de résultats et un index de trajectoires

Nous avons comparé les archives datées du [18 décembre](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/index.json) et du [21 décembre](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261221T145718Z/index.json). Les fichiers courants sous `results/` ont changé, y compris entre deux publications numérotées 0.1.20. Le nouveau champ `cost_known` distingue les coûts inconnus. Sur les 14 625 essais notés Qwen4, un coût auparavant inscrit à zéro devient inconnu, hors tirage. Le compteur d'appels y est également absent. Une valeur manquante reste manquante.

| Source | Ensemble | Rôle |
|---|---:|---|
| Classement figé | 25 harnais × 195 tâches × 3 essais = 14 625 | Définit les essais et leur ordre |
| Vue `scored` du Space, phase complète | 14 713 lignes, 198 tâches distinctes | Englobe des tâches hors publication et omet les copies de trajectoires |
| Essais du classement retrouvés par identifiant | 14 515 directs + 110 repris d'un essai préliminaire | Même issue, même version du harnais et mêmes compteurs, valeur absente comprise |
| Tirage Bird | 1 464 directs + 36 repris = 1 500 | Mêmes verdicts, coûts et appels sur 20 tâches pour les 25 harnais publics |

La jointure utilise le harnais du classement, le banc, l'identifiant de la session publiée et celui de l'essai. On contrôle aussi la tâche, la version et la provenance physique de chaque reprise. Seul un essai présent dans l'archive compte. La requête élargie sur `trials` retrouve 284 lignes supplémentaires hors jointure, toutes exclues. Recompter les lignes du Space ou choisir la trajectoire la moins coûteuse changerait la comparaison.

[Le lecteur corrigé](frozen_hub.py) vérifie l'archive datée, reconstruit les 50 tableaux Qwen4 et contrôle chaque empreinte originale. La reconstruction du [tirage](controls79.csv) reproduit le fichier à l'octet près. Cela protège aussi les analyses des actions lors des changements de schéma du Hub.

## Pourquoi une suite verte peut laisser passer un défaut

Sur les 396 trajectoires DeepSWE de [l'étude d'actions](study121.md), nous cherchons trois indices après la dernière modification détectée. Un signal de réussite locale sans échec restant détecté, une inspection Git et une demande de commit. Leur ordre relatif n'est pas imposé. La détection est lexicale. Une tentative de commit ne prouve pas que le correctif a été livré.

| Sous-ensemble | Trois indices | Échecs indépendants parmi eux | Paires mixtes | Commandes de test, réussite / échec |
|---|---:|---:|---:|---:|
| [Six écarts H139](audit146.md) | 73 | 33 | 14 | 12,61 / 15,50 |
| Cinq autres tâches étudiées | 75 | 31 | 16 | 7,81 / 9,25 |
| Ensemble | 148 | **64** | 30 | 10,05 / 12,17 |

Les moyennes portent sur toutes les commandes de test repérées dans la trajectoire. Chaque couple tâche–harnais présentant les deux issues parmi les essais retenus pèse autant. Le choix des six tâches et le filtre de fin sont postérieurs aux résultats. Les cinq autres tâches ont déjà servi à l'analyse. Ces chiffres ne montrent pas que réduire les tests augmente la réussite.

Sur les six écarts H139, les premiers essais coûtent **1 733 appels pour Bird et 814 pour OpenHands**. Sur trois tentatives par tâche chez OpenHands, on relève 1 966 commandes avec sortie associée. Dix-huit répétitions de commandes sans édition intermédiaire détectée sont repérées, une seule avec la même empreinte de sortie. Les tours d'édition sont exclus de la recherche de doublons. Une sortie différente peut contenir un simple horodatage. Les [six rejets de correctifs H147](actions152.md) forment un autre groupe.

**Conséquence pour le contrôleur.** Après une modification, une commande identique peut découvrir moins de tests. Vérifier que le cas échoué a réellement été réexécuté avant d'effacer une alerte. Contrôler les deux sens sur un exemple local où le test disparaît et un autre où il est réparé. Le diagnostic ne permet pas d'attribuer les 64 échecs à ce mécanisme.

## Reproduction

Depuis la racine du dépôt, Python 3.11 ou plus récent. La première commande utilise les compteurs et empreintes locaux. Les deux suivantes relisent uniquement les métadonnées publiques, sans solution, message du modèle ni sortie de commande.

```sh
export PYTHONPATH=bench:bench/campaign
python -m random20.analyser152
python -m random20.analyser152 --refresh
python -m random20.controls79 | cmp - bench/campaign/random20/controls79.csv
```

Le [calcul](analyser152.py) refuse les doublons, identifiants absents et divergences de verdict. La vue en ligne peut évoluer. Aucun appel au modèle. [Mesures Bird et limites](method150.md) sur 18 premiers essais communs sur 195 pour H147, avec deux verdicts absents sur les 20 tâches tirées. La route d'inférence de Bird n'est pas confirmée identique au point de service du Hub. Aucun rang officiel.

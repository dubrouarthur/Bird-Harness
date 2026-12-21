# H155 · Éviter une réparation avant la première action utile

H155 est une expérience. [Le comparatif DeepSeek](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh154) porte sur dix exercices sans dépôt. Le banc Git ajoute une vérification distincte du commit et du comportement. Aucun de ces tests n’attribue un résultat Qwen4 ou un rang officiel.

## Trois changements indépendants

- L'API OVH a refusé `parallel_tool_calls=false` avec DeepSeek-V4.1-Flash-1017 lors d'une demande de correction après un lot invalide. Seule la combinaison exacte du modèle et du point d'accès HTTPS concerné omet cette option facultative. Le transport ne renvoie aucune requête refusée. Les validations locales de chaque outil et du lot complet restent actives.
- Dans les sessions Git isolées avec limites externes, la consigne rappelle au modèle quels groupes d'actions sont acceptables. Elle précise que l'état initial était propre quand le contrôle a réussi. Elle ne déduit aucune autorisation du nom de la branche et ne rejoue aucun fragment de commande.
- Dans la CLI locale sans demande de commit, une note par révision sauvegardée peut signaler qu'il existe déjà une preuve du test demandé. Le modèle peut encore vérifier d'autres comportements. Une sortie incomplète, une sauvegarde incertaine, un échec non résolu ou une preuve périmée empêchent cette note. La note n'est jamais un verdict.

## Validation hors ligne

Le 21 décembre, 5 138 tests de la CLI ont réussi lors du premier passage et 22 ont été ignorés. Le passage complémentaire avec Node 24 a couvert les 18 cas Node manquants. Au total 5 156 tests distincts réussissent et quatre demeurent ignorés, deux installations optionnelles et deux tests Harbor. Les scénarios [OVH](../../../tests/test_ovh155.py) et [tests de fin de tâche](../../../tests/test_closeout155.py) couvrent les 27 cas ajoutés.

Les comparaisons avec H154 mesurent un ensemble de changements. Sur le pilote, les adaptateurs OVH des versions antérieures appliquent la même compatibilité de transport pour comparer le comportement des contrôleurs. Les interruptions du profil initial restent hors score.

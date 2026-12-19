# Bird · Terminal-Bench 2.1 · essais 26 et 27

**Premier essai seulement.** Voir les [trois répétitions et le rectificatif sur la préparation du correcteur](repetitions.md). Le premier score de 1/4 pour la version 26 était erroné.

![Quatre tâches de terminal, deux réussites puis trois](classic.svg)

**Une réussite nette de plus sur quatre, avec deux gains et un recul.** La comparaison porte sur huit exécutions locales, une par tâche et par version. Le test exact de McNemar bilatéral donne p = 1,00. Ces observations ne suffisent pas à établir une supériorité générale de la nouvelle version. Aucun rang officiel de Bird.

| Tâche | Durée limite | [26](paired26.csv) | [27](paired27.csv) |
|---|---:|---|---|
| Annulation de tâches asynchrones | 900 s | Réussite | Échec |
| Planification sous contraintes | 1 200 s | Réussite | Réussite |
| Requête SPARQL | 900 s | Échec | Réussite |
| Récupération d’une base SQLite tronquée | 900 s | Échec | Réussite |

| Indicateur | 26 | 27 | Évolution |
|---|---:|---:|---:|
| Tâches réussies | 2/4 | 3/4 | +1 |
| Dépense totale observée, USD | 0,03129 | 0,03062 | −2,1 % |
| Coût par réussite, USD | 0,01564 | 0,01021 | −34,8 % |
| Temps moyen, s | 217,8 | 195,3 | −10,3 % |
| Appels moyens | 20 | 25 | +25,0 % |
| Jetons moyens en entrée et sortie | 197 358 | 227 464 | +15,3 % |

La baisse de dépense totale vient de la tâche asynchrone, qui réussit uniquement pour la version 26 au premier essai. Les trois autres tâches ont chacune coûté plus cher et pris plus de temps en 27. Le nombre d’appels et le trafic total augmentent. La comparaison avec deux répétitions supplémentaires figure dans le rapport consolidé.

### Changement testé

La version 26 renvoie des [fragments modifiés numérotés](edits/README.md). La version 27 ajoute la distinction entre **une action proposée** et **une observation obtenue**. Une nouvelle lecture dont le contenu a changé ou une nouvelle commande réellement terminée sur une révision peuvent indiquer une progression. Un refus ne réinitialise pas le compteur. Une écriture effectivement enregistrée peut réarmer l’avertissement deux fois. La limite de huit commandes consécutives sans écriture reste en place. Ce changement est actif seulement pour les sessions à supervision externe éligibles. Les tests de non-régression couvrent les confirmations, les résultats identiques et les boucles. Il n’y a pas d’exception par nom de tâche ou de fichier.

Les huit exécutions se sont terminées par une réponse avant l’échéance. Elles ne prouvent pas que le détecteur a provoqué les deux réussites. Les réponses varient entre appels au modèle. Aucune conclusion sur les documents ou DeepSWE ne peut être tirée de cette série.

### Conditions et vérification

Même modèle Qwen4‑35B‑A3B chez Pearl Research via Hugging Face, effort élevé, même limite déclarée de 393 216 jetons par génération, contexte de 1 048 576 jetons. Coût maximal réservé de 0,212 USD par tâche. Les quatre noms ont été fixés avant les essais 26 et 27, après exposition lors de séries antérieures. Les images Docker isolées ont été adaptées au fonctionnement hors ligne. Les deux variantes ont été lancées en parallèle. Le minuteur local démarre après l’initialisation de l’environnement. Les répertoires de sortie sont figés avant le contrôle par les tests publics épinglés. Tous les essais disposent d’un verdict.

La quantification du fournisseur, le matériel, le cache et le comptage ne sont pas certifiés identiques à Harness Hub. Un essai ne remplace pas les trois répétitions du classement. Le panel complet par modèle comprend 87 tâches Terminal-Bench et 108 tâches DeepSWE, soit 585 trajectoires. Cette série ne représente que 4 des 195 tâches. Les tentatives sur des versions différentes ne se cumulent pas.

* [Sources Terminal-Bench 2.1](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932/tasks)
* [Mesures des séries 22, 23 et 25 et limites de chronométrage](long-runs.md)
* [Références du classement](../ranking.md)
* [Empreintes du code](candidate-files.json)

Depuis ce répertoire, `python -B classic.py` recalcule les indicateurs et le graphique à partir des deux CSV. `python -B -m unittest -q` vérifie les calculs, la présence de toutes les tâches et le refus des données incompatibles.

# H153 · Le test en échec a disparu

Le [croisement des archives et du Traj Analyser](https://github.com/dubrouarthur/Bird-Harness/blob/5613876500d002bbaf301dcf38b9864b5135b9fc/bench/campaign/random20/analyser152.md) a motivé un test précis. Une commande identique exécutée après une modification vérifie-t-elle encore les mêmes comportements ?

Dans les deux exemples synthétiques, la première exécution lance deux tests, dont un échoue. Après une réécriture, le test en échec disparaît de la sélection. La même commande réussit en lançant un seul test. H152 valide alors la révision. H153 détecte la baisse, conserve la vérification en attente et donne au modèle l'effectif observé et le minimum antérieur. Quand le deuxième test est rétabli et les deux réussissent, l'alerte disparaît. La commande conserve son véritable code de sortie. Aucune relance automatique.

| Contrôle par le vrai exécutant | H152 | H153 |
|---|---|---|
| unittest, deux cas puis un seul réussi | Révision validée à tort | Couverture à vérifier |
| Node, deux cas puis un seul réussi | Révision validée à tort | Couverture à vérifier |
| Deux cas rétablis et réussis | Validation attendue | Validation confirmée |

Ce minimum porte sur une même commande et un même répertoire. Il utilise les rapports simples et complets de unittest et Node sans exclusions, dans une limite de 8 192 caractères. Un rapport ambigu ne crée pas de nouveau minimum. Le mécanisme conserve un minimum antérieur tant qu'un passage adéquat ne l'a pas atteint. Un nombre identique peut masquer le remplacement d'un test par un autre. Une réduction voulue de la suite peut nécessiter une revue. La méthode ne prouve pas que la demande est satisfaite.

[Implémentation](../../../birds/canvas/work_evidence.py) · [Scénarios](../../../tests/test_discovery153.py)

Pour reproduire, lancer `python -m pytest -q tests/test_discovery153.py` avec Node 24 dans le PATH. Avec le module H152, huit des 40 nouveaux cas échouent. Avec H153, les 40 réussissent. La suite de la CLI donne 5 118 réussites et quatre cas ignorés (deux vérifications d'installation en ligne et deux intégrations Harbor facultatives). Il s'agit d'un contrôle fonctionnel. Aucun résultat Qwen4 ni nouveau rang, aucune promotion de la version stable.

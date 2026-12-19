# Bird · des tests capables de départager deux correctifs

**Résultat du prototype.** Six variantes passent les exemples fournis. Trois échouent aux contrôles réservés. Avec deux nouvelles entrées sans étiquette, Bird sépare les trois paires de variantes de qualité différente dans un même scénario. Une divergence indique une question à résoudre. Elle ne désigne pas le bon correctif.

| Cas synthétique | Versions évaluées, base comprise | Conformes aux exemples | Conformes aussi aux contrôles réservés | Exemple discriminant retenu |
|---|---:|---:|---:|---|
| Bon de réduction | 4 | 3 | 1 | Un chiffre après une espace dans le code |
| Service de nuit | 8 | 2 | 1 | `98:40>09:10` |
| Capteur signé | 8 | 1 | 1 | Une seule variante candidate, aucune question |
| **Total** | **20** | **6** | **3** | **2 questions** |

## Du correctif à la contre-épreuve

1. **Conserver les versions.** La fonction de décision compare les observations sur la base, le brouillon et la version livrée. Une différence de périmètre, un test absent ou un échec technique empêchent la validation. Une régression dans un brouillon plus récent doit être examinée avant tout remplacement.
2. **Retirer un changement à la fois dans une copie.** Si toutes les assertions passent encore, ce changement reste sans preuve. Le harnais cherche le plus petit ensemble de tests qui distingue le correctif des variantes incomplètes. Il ne supprime rien. Une modification légitime peut très bien survivre à ce contrôle.
3. **Chercher un désaccord.** Lorsqu’il reste plusieurs correctifs satisfaisant les exemples, le générateur fait varier la casse, les chiffres, les espaces et la longueur des entrées. Le sélecteur retient d’abord l’entrée qui sépare le plus de paires encore indiscernables. Il n’observe ni les réponses attendues ni le nom de la tâche. Aucune majorité ne décide de la vérité.
4. **Réserver la décision.** Dans un agent, il faut confronter le désaccord au cahier des charges ou à un invariant fiable, puis revérifier le correctif livré. Ici, les contrôles réservés sont appliqués après la sélection uniquement pour auditer le résultat. Ils ne sont jamais renvoyés au sélecteur.

## Reproduire

Depuis ce dossier, avec Python 3.11 ou plus récent et sans dépendance supplémentaire, exécuter `python -B -m unittest -q` puis `python -B demo.py --check`. [Résultats calculés](results.json) · [Code de décision](contrast.py) · [Choix des questions](challenge.py) · [Cas construits](cases_extra.py).

La démo exécute uniquement ses fonctions synthétiques locales. Elle lance 20 processus pour les variantes, puis 6 pour la mesure séparée. Les entrées sont groupées par version. Aucun appel de modèle, dépôt utilisateur, réseau ou test du classement. Ne pas utiliser ce banc Python comme environnement d’exécution pour des sources externes.

## Limites de l’expérience

- La démonstration énumère toutes les combinaisons de deux ou trois changements. Un dépôt réel exigerait un choix borné de changements et des environnements indépendants avec les mêmes permissions et limites. Le sélecteur accepte au plus 24 candidats, 512 entrées et 8 questions. Il peut aussi s’abstenir.
- Les exemples synthétiques sont publics. Le protocole sépare les données dans le code, sans garantir un échantillon de test aveugle au niveau des auteurs. Les contrôles portent sur trois cas seulement. Aucun gain du modèle ou du classement ne peut être extrapolé.
- Une variante unique, deux implémentations qui partagent la même erreur ou des entrées mal choisies peuvent masquer une régression. Le test différentiel complète une suite de référence.
- L’expérience n’est pas branchée par défaut dans la CLI ou le chat. La prochaine mesure doit comparer, à modèle et tâches constants, le nombre de livraisons correctes, les régressions et le coût complet, en incluant les exécutions supplémentaires.

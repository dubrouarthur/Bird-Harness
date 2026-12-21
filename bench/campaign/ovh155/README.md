# Bird et mini-swe-agent sur des projets Git

**Avec 8 192 jetons de sortie, H156 et H117 réussissent les cinq mêmes exercices sur huit.** H156 utilise 108 appels au lieu de 164 et son coût estimé passe de 0,39994 à 0,33681 USD. Le contrôleur adapté de mini-swe-agent en résout sept en 75 appels. Bird reste derrière sur ces exercices. Cette étude de développement n'attribue aucun rang Harness Hub.

[Résultats par tâche et intersections](results.md) · [Compteurs des 118 nouveaux essais et sondes](trials.csv) · [Pilote Python initial](../ovh154/README.md)

![Taux de livraison, nombre d’appels et coût par groupe d’essais comparables](comparison.svg)

### Comment lire le graphique

- Chaque panneau garde uniquement les exercices où toutes les versions affichées ont un verdict indépendant. Le panneau Git à 8 192 jetons conserve six tâches communes aux cinq agents. La comparaison directe H117 et H156 dispose de huit tâches. Le [registre détaillé](results.md) montre les deux dénominateurs, les interruptions et les coûts associés. Un point d'interrogation reste sans note.
- H155 atteint 30/30 en 220 appels sur les dix exercices sans Git répétés trois fois. Le premier registre contient les 90 essais de comparaison. Les résultats Git portent sur [huit autres problèmes](fixtures.py), un essai par agent et par profil. Aucun chiffre de cette page ne mesure Qwen4, DeepSWE ou Terminal-Bench.
- H156 échoue sur `roster` et `transfers` après deux réponses coupées sans modification livrée. Sur `wallclock`, le commit est présent et le contrôle fonctionnel échoue. Aucune note du nouveau graphe n'a été détectée dans le dernier message des requêtes H156. La différence de coût avec H117 ne lui est donc pas attribuable. Le [réseau CPU](https://github.com/dubrouarthur/Bird-Harness/tree/7fd06938e80454a89316e301b84ecbabf17371df/bench/campaign/router156) a été entraîné séparément et ne participe pas aux décisions de ces essais.

### Conditions de livraison

Le dépôt initial propre contient `lib.py` et `test_lib.py`. Chaque agent reçoit le même problème et la même consigne de livraison sur la branche actuelle. Un environnement Linux isolé sans Internet exécute les outils. L'appel au modèle passe par un transport externe. L'évaluateur inspecte l'ascendance, la branche, le diff depuis le commit initial, la propreté de l'index et du répertoire, y compris les fichiers ignorés. Il vérifie la présence des deux fichiers attendus et l'égalité avec le contenu livré. Il lance les tests visibles et des assertions supplémentaires sur une copie du module extrait de HEAD. Une copie locale correcte sans livraison conforme ne vaut aucun point. Ces contrôles ne certifient ni toutes les entrées possibles ni l'exécution de chaque test par l'agent lui-même.

Le [code des problèmes](fixtures.py) et le [registre des essais](trials.csv) permettent de vérifier les empreintes. Les colonnes `workspace_ok` et `committed_ok` décrivent le module de travail et la version livrée. `expected_diff` exige que seul le chemin demandé diffère depuis l'origine. Un zéro dans cette colonne peut aussi signaler un diff hors périmètre. `repair_second` et `repair_total` décrivent l'intention locale de demander une action isolée, sans garantie sur la réponse du modèle. Les colonnes vides ne fournissent aucune mesure.

### Profils OVH distincts

Modèle `DeepSeek-V4.1-Flash-1017`, température 0, effort par défaut. Le [comparateur](../ovh154/README.md) repose sur DefaultAgent 2.4.6 avec adaptateurs locaux. Les versions de Bird utilisées sont [H117](https://github.com/dubrouarthur/Bird-Harness/tree/5613876500d002bbaf301dcf38b9864b5135b9fc/birds), [H154](https://github.com/dubrouarthur/Bird-Harness/tree/0c2f09606e45b54518cb19cc93c06fd6d658b182/birds), [H155](https://github.com/dubrouarthur/Bird-Harness/tree/b00528f95533b5a253660a78dcd1196099945d24/birds) et [H156](https://github.com/dubrouarthur/Bird-Harness/tree/7fd06938e80454a89316e301b84ecbabf17371df/birds).

| Profil | Sortie | Limites de requêtes | Observations |
|---|---:|---|---|
| probe | 4 096 | arrêt au transport | 16 démarrages sans verdict. Un diagnostic a reproduit un HTTP 400 sur l'option facultative `parallel_tool_calls`. |
| git4 | 4 096 | Bird 22, mini 20 | 9 interruptions Bird après 22 réponses mesurées. |
| git8 | 8 192 | 32 par agent | 2 interruptions après 32 réponses. |
| local | 4 096 | Bird 22 | H155 seul ajouté au premier pilote sans Git. |

Les adaptateurs des versions antérieures de Bird utilisent la même omission de l'option OVH que H155 lors des profils Git notés. H156 a été lancé après les autres, avec un indicateur supplémentaire pour le texte fixe du graphe. Le profil élargi change aussi le délai du transport par requête de 85 à 150 secondes et harmonise le temps global de transport à 540 secondes, contre 550 pour Bird et 540 pour mini dans le premier profil. Le contrôleur de Bird fonctionne avec limites externes pour Git. Aucune comparaison entre profils n'isole la taille de sortie. Les interruptions aux limites de requêtes ont empêché la vérification du dépôt. Le [correctif de collecte](budget.py) et ses [tests Git](test_budget.py) permettent de séparer à l'avenir une limite locale d'une panne du fournisseur. Ils ne changent aucun verdict passé.

### Coûts et reproduction

Les 118 lignes ajoutent 3,04284 USD de réponses mesurées, y compris les essais sans note, au tarif catalogue de 0,31 USD par million de jetons en entrée et 1,25 USD en sortie. Ce montant exclut l'hébergement, les requêtes non mesurées et les diagnostics hors registre. Les tableaux compétitifs ne comptent que l'inférence des essais comparables. Aucun nouveau test n'est lancé pour recalculer les tableaux.

```sh
cd bench/campaign
python -m ovh155.summary
python -m ovh155.ledger
```

Les 8 tâches Git réutilisées pour le développement restent internes. Un déploiement demanderait une confirmation sur les vraies tâches communes et le modèle cible.

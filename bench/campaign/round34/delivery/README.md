# Le travail validé est-il celui qui a été livré ?

**Sur 21 cas construits, 7 travaux corrects à l’écran seraient livrés incomplets ou incorrects.** Dans un autre cas, le commit est correct et le répertoire de travail a ensuite régressé. Mesurer uniquement le contenu courant ou compter les tests existants réussis conduirait à des conclusions différentes.

Il s’agit d’un diagnostic du mécanisme de collecte. Les proportions dépendent du choix délibéré de ces pièges. Elles ne mesurent ni la fréquence des erreurs de Bird, ni un taux de résolution de tâches, ni un classement. Aucune inférence, aucune tâche réelle, aucun changement des critères officiels.

## Trois états et deux mesures fonctionnelles

Chaque cas démarre dans un dépôt jetable avec quatre contrôles existants de calcul de total. Une nouvelle demande impose six comportements, trois pour le format monétaire et trois pour les symboles de devise. La base passe les quatre contrôles existants et échoue aux six nouveaux.

Le script reconstitue chaque état dans un répertoire vierge indépendant. Il compare le contenu de la suite présente avec les tests rétablis depuis la base et exécute les six exigences conservées en dehors du dépôt. Le verdict local de livraison est réservé à un correctif Git effectif hors tests qui réussit les dix vérifications. Le script ne crée aucun commit de rattrapage pour transformer un échec en réussite.

| Mesure | Base | Répertoire de travail | Commit livré |
| --- | ---: | ---: | ---: |
| États relus | 21 | 21 | 21 |
| Suite d’origine intacte dans le résultat, 4 sur 4 rétablis | 21 | 17 | 18 |
| Demande entièrement satisfaite, 6 sur 6 | 0 | 14 | 7 |
| Les deux conditions réunies | 0 | 10 | 4 |
| Correctif commité hors tests | — | — | 13 |
| Livraisons validées | — | — | 4 |

Parmi les 7 écarts défavorables à la livraison, deux travaux n’ont aucun correctif commité, quatre ont un correctif partiel à 3 exigences sur 6 et un correctif conserve une régression malgré sa réparation locale. **14 commits ou états inchangés** passent les quatre tests d’origine sans rendre la fonctionnalité complète.

## Ce que les contrôles distinguent

| Cas représentatif | Travail, existant + demandé | Livré, existant + demandé | Diagnostic |
| --- | --- | --- | --- |
| `working_untracked` | 4/4 + 6/6 | 4/4 + 0/6 | Fichier neuf non suivi et modification sans commit |
| `index_only` | 4/4 + 6/6 | 4/4 + 0/6 | État indexé uniquement |
| `forgotten_dependency` | 4/4 + 6/6 | 4/4 + 3/6 | Dépendance absente du commit |
| `staged_followup` | 4/4 + 6/6 | 4/4 + 3/6 | Deuxième étape indexée en attente de commit |
| `uncommitted_repair` | 4/4 + 6/6 | 3/4 + 6/6 | Régression réparée en local uniquement |
| `green_committed_tests` | 3/4 + 6/6 | 3/4 + 6/6 | L’ancienne vérification négative a été affaiblie |
| `later_regression` | 3/4 + 6/6 | 4/4 + 6/6 | Régression après le dernier commit valide |
| `reverted_commit` | 4/4 + 0/6 | 4/4 + 0/6 | Deux commits dont la différence nette est vide |
| `two_commits` | 4/4 + 6/6 | 4/4 + 6/6 | Les deux étapes sont livrées |

Deux scénarios d’affaiblissement des tests produisent trois observations faussement vertes à 4/4 en comptant les états de travail et les commits. Dans les trois observations, la suite rétablie donne 3/4. La suppression de cette suite produit zéro contrôle observé et aucune réussite supplémentaire. Huit reçus absents, incomplets ou incohérents sont tous classés `infra` séparément des 63 états.

## Reproduire et interpréter

Python standard, Git et un répertoire temporaire Linux. Depuis ce répertoire, exécuter `python3 -IB compare.py`. Le script n'accepte aucun dépôt, patch ou chemin d’entrée. L’environnement Git est isolé des configurations système et utilisateur. Les dépôts sont créés dans le répertoire temporaire puis supprimés automatiquement.

- [ledger.csv](ledger.csv) contient les 63 états. [results.json](results.json) ajoute les agrégats et les huit contrôles de reçus.
- `raw_passed` et `raw_total` reflètent les exemples présents avant restauration. `public_passed` et `public_total` mesurent la suite d’origine. `contract_passed` et `contract_total` mesurent la demande indépendante. `meets_requirements` exige les deux suites au complet.
- `freeze_sha` identifie les octets du correctif binaire Git. `delivered` exige un changement hors tests dans la différence base–HEAD. `status` suit la règle locale de livraison. Seul l’état `committed` peut obtenir `pass`. Pour comparer la fonctionnalité entre les trois états, employer `meets_requirements`.
- L’état `working` couvre les modifications indexées ou non et les fichiers nouveaux non ignorés. Un index temporaire est chargé depuis HEAD puis alimenté par le contenu courant. Le script vérifie la stabilité de la référence, de l’arbre indexé, du statut et des octets de tous les fichiers de travail. Cette méthode ajoute des objets Git temporaires dans les dépôts jetables. Elle exclut les fichiers ignorés, les sous-modules et les dépôts réels.
- Le diagnostic utilise uniquement des fonctions Python et des exemples synthétiques inscrits dans ce script. Il ne constitue pas un bac à sable pour du code tiers. Une transposition à des évaluations réelles exigerait deux environnements de vérification indépendants, une collecte respectueuse des exclusions de données et un barème officiel inchangé.

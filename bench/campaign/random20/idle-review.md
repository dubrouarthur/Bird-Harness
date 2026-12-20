# Quand une modification reste dans le répertoire de travail

[Résultats Qwen](scores.md) · [Décomposition de l’écart](delivery-comparison.md) · [24 exécutions locales](idle-review.csv) · [Coût en contexte](read-index.md)

Sur 31 essais DeepSWE notés de Bird 52, **19** cumulent éditions acceptées, dernier état Git modifié, arrêt pour inactivité, aucune mention de commit dans les commandes retournées et aucun diff transmis. Le prototype 71 explore ce signal. Sa capacité à améliorer la résolution réelle reste inconnue.

## Un rappel à la place de l’avertissement générique

Sur un dépôt supervisé propre au départ, l’utilisateur doit avoir demandé un commit et une nouvelle branche. Avant le rappel, le contrôleur examine en lecture seule la branche, la révision, les fichiers suivis modifiés et leur correspondance avec les éditions observées. Il exige une sélection non indexée, sans fichier étranger. La vérification s’applique à cet instant, elle ne garantit pas la suite de la session. Un seul rappel ciblé remplace l’avertissement habituel, sans ajouter de tour autorisé ou exécuter de commande du modèle.

| Situation simulée | Ce que précise la 71 |
|---|---|
| Un test a réussi | Revoir le diff exigence par exigence, compléter les vérifications et ne livrer que les fichiers concernés si tout est prêt. |
| Aucun test confirmé | Exécuter un test susceptible de réfuter la correction. |
| Résultat antérieur à l’édition | Rejouer les vérifications concernées sur les fichiers actuels. |
| Test en échec | Corriger la cause, préserver et rejouer le test. |
| Seul un test ciblé a réussi | Vérifier les autres cas du module si la demande le permet. |

## Ce que l’essai permet d’affirmer

Les deux versions utilisent les mêmes dépôts temporaires et les mêmes scénarios. L’exercice augmente une capacité de 10 à 12. Les opérations Git et les tests Python sont réels. Un transport simulé relit le même fichier jusqu’à l’avertissement. Dans les cinq cas coopératifs, il est **programmé pour reconnaître les nouveaux messages** et proposer la suite correspondante. Le résultat mesure donc le branchement du contrôleur, avec un avantage prévu pour la 71. Il ne mesure ni la probabilité que Qwen suive ce rappel ni un gain de qualité.

| Sur les cinq cas coopératifs | 70 | 71 |
|---|---:|---:|
| Rappels ciblés identifiant le bon cas | 0 | 5 |
| Demandes simulées au modèle | 64 | 69 |
| Lectures de l’état Git par l’hôte | 32 | 65 |
| Commandes shell exécutées | 9 | 28 |
| Tests complets réussis observés | 1 | 5 |
| Commits au contenu attendu, parent et périmètre contrôlés | 0 | 5 |

Dans le sixième cas, le transport ignore le rappel. Les deux versions s’arrêtent après 13 envois simulés sans commit. Sur les six autres témoins, la 71 n’envoie aucun rappel ciblé. Ces témoins couvrent une mauvaise base, un ajout extérieur, un dépôt modifié dès le départ, l’absence de demande de commit, l’absence de demande de branche séparée et un changement déjà livré. Le dernier préserve l’unique commit mais termine encore pour absence de progrès. Le rappel ne traite ni les réponses erronées qui semblent complètes ni les changements dont la portée n’a pas pu être établie.

Les données proviennent du prototype 71, empreinte `086443b7f396eb9b4f8023f227138e9eaf371a9a818b91b5587ef31c6cef9417`. Les 26 tests ciblés du rappel vérifient les conditions d’activation et le choix du message. Le modèle n’a reçu aucun appel. Ces mesures ne modifient ni la courbe de résolution ni le classement local ou officiel. La prochaine comparaison utile portera sur les mêmes tâches, avec vérificateur externe, trois répétitions et suivi des coûts. La suspension du fournisseur pour solde indisponible empêche cette comparaison pour le moment.

## Vérifications indépendantes du nouveau message

Des scripts fixes rejouent les mêmes propositions sur les trois paquets, sans exploiter la formulation du rappel. Le [tableau des contrôles](controls71.csv) conserve leurs empreintes. Les décisions et les contenus de sortie contrôlés de ces essais restent identiques entre les trois versions.

| Mesure hors ligne | 69 | 70 | 71 |
|---|---:|---:|---:|
| Décisions Git conformes au scénario | 32/32 | 32/32 | 32/32 |
| Dont livraisons attendues et confirmées | 12 | 12 | 12 |
| Suites de deux commits valides | 8/8 | 8/8 | 8/8 |
| Modifications valides conservées | 8/8 | 8/8 | 8/8 |
| Modifications avec échec explicite bloquées | 4/4 | 4/4 | 4/4 |
| Modifications valides dont les tests restent à compléter | 4/8 | 4/8 | 4/8 |
| Tests autonomes réussis | 1 912 | 1 950 | 1 976 |
| Tests réussis sur copie d’AskBird | 2 557 | 2 595 | 2 621 |

Les 32 décisions incluent des branches incorrectes ou déplacées pour lesquelles la livraison ne doit pas être attestée. Huit scénarios de guidage sont également inchangés. Chaque exécution autonome ignore 3 tests et chaque exécution intégrée en ignore 27. L’augmentation des effectifs provient de tests supplémentaires. Les 34 modules Python comparés concordent entre chaque export et sa source. Il s’agit de copies d’intégration locales. La fonctionnalité visant les dépôts supervisés n’est pas activée sur AskBird en production.

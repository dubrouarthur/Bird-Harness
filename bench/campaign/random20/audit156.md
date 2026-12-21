# H156 · Choisir une reprise après une réponse vide

Sur le pilote Git, des réponses arrêtées à la limite de sortie ont parfois suivi deux lectures, sans aucune modification livrée. Le [graphe](../../../birds/canvas/recovery_graph.py) choisit une indication pour l'unique reprise déjà autorisée dans certaines sessions Git isolées en anglais. Il ne déclenche aucun outil et ne modifie ni les budgets ni les autorisations.

```mermaid
flowchart TD
  A[Réponse vide à la limite de sortie] --> B{Contexte et contrôles fiables ?}
  B -->|Non| C[Conserver la reprise générique]
  B -->|Oui| D{Une modification est enregistrée ?}
  D -->|Non, inspection reconnue| E[Proposer une reproduction courte]
  D -->|Oui| F{Test demandé sur cette révision ?}
  F -->|Aucune preuve récente| G[Proposer une vérification ciblée]
  F -->|Succès confirmé| H[Revoir comportement et livraison]
  F -->|Doute ou échec| C
```

**Limite observée.** Sur les huit essais réels à 8 192 jetons, le détecteur de messages n'a retrouvé aucun des trois conseils dans le dernier message envoyé. La présence de la logique ne garantit donc pas qu'elle a servi. La simulation confirme le chemin avec une inspection Git simple et deux lectures. Une commande composée ou une inspection non reconnue peut conduire à l'abstention. Les journaux ne contiennent pas les commandes réelles. On ne peut pas en déduire le motif exact.

H117 et H156 ont obtenu 5/8 sur les huit mêmes exercices et utilisé respectivement 164 et 108 appels. H155 et H156 font 4/7 chacun sur leur intersection avec 67 et 92 appels. Les différences ne prouvent aucun effet causal. Le [réseau CPU](../router156/README.md) est une expérience séparée, sans rôle dans ces notes. Aucun résultat Qwen4 ou DeepSWE n'est attribué à H156.

Le 21 décembre, les trois groupes disjoints de tests de la CLI ont donné 1 814, 1 685 et 1 679 réussites, soit 5 178 au total. Quatre tests restent ignorés, deux installations avec téléchargement public et deux contrôles Harbor. Les [22 tests de reprise](../../../tests/test_recovery156.py) vérifient notamment l'abstention et l'absence de nouvelle action. Les sept tests de l'étude CPU couvrent les partitions, les prédictions et le chargement des poids.

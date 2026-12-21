# Détail des tâches

Le symbole ✓ désigne une livraison validée, × un échec vérifié. Chaque cellule donne aussi le nombre d’appels, coupures comprises. Les colonnes reprennent les mêmes premiers essais.

| Projet | H117 | H156 | H157 | H158 | mini adapté |
|---|---:|---:|---:|---:|---:|
| savepoints | ✓ 26 | ✓ 16 | ✓ 13 | ✓ 27 | ✓ 6 |
| transfers | × 8 | × 4 | × 6 | × 6 | × 5 |
| wallclock | × 27 | × 18 | × 9 | × 10 | ✓ 13 |
| ruleset | ✓ 28 | ✓ 17 | ✓ 15 | ✓ 20 | ✓ 12 |
| bridges | ✓ 24 | ✓ 10 | ✓ 11 | ✓ 12 | ✓ 7 |
| fare | ✓ 29 | ✓ 23 | × 4 | ✓ 12 | ✓ 12 |
| roster | × 5 | × 4 | × 6 | × 4 | ✓ 13 |
| alarms | ✓ 17 | ✓ 16 | ✓ 17 | ✓ 10 | ✓ 7 |

## Que voit le prédicteur avant la première modification ?

Le prédicteur reçoit une suite de groupes d’actions. Chaque groupe correspond à un appel. Le code x indique une commande terminée avec un code de sortie nul, rr deux lectures groupées et f une demande rejetée ou en erreur. La colonne des issues donne le verdict final de chaque session.

| Historique transmis | Sessions | Réussites | Échecs |
|---|---:|---:|---:|
| f → x → rr | 3 | 3 | 0 |
| x → rr | 13 | 6 | 7 |

Sur 16 essais, le système prédit 16 éditions et change 0 choix de la table. La réponse immédiate contient 10 écritures complètes de fichier et 6 coupures. Sur les 6 conseils de reprise, 4 sont suivis d’une commande et 1 d’une réussite finale.

5 essais se terminent sans édition par les outils d’écriture. Dans 2 essais, Bird ne signale plus de vérification manquante alors que le contrôle indépendant échoue. Dans 1 essai, la livraison réussit malgré une réserve interne.

Une session sans réserve ne prouve pas qu’un correctif fonctionne. Un appel tronqué ne prouve pas que le modèle a essayé d’écrire. Les deux versions réutilisent les mêmes projets, les observations ne sont donc pas indépendantes.

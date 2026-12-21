# Bird H162 · Une boucle Bash et des contrôles de fin

[Code de Bird](https://github.com/dubrouarthur/Bird-Harness/tree/e4f93d6e048391adc6149f0927c5285f693bcf51) · [DeepSWE](ds162.md) · [Git et Python](local162.md) · [Étude de sept harnais](sources161.md)

## Ce que mesure chaque série

| Série | Instructions initiales | Travail de Bird | Décision finale |
|---|---|---|---|
| DeepSWE 1.1 | Gabarit et schéma Bash de mini 2.4.6, lus par le lanceur | Boucle Bird, historique, validation du lot et contrôle de changement de HEAD | Correcteur indépendant dans un environnement distinct, sans Internet |
| Git, Python | Consignes et schéma de Bird | Même boucle, signal de fin propre à Bird. Contrôle Git sur les projets avec livraison | Correcteur local distinct |
| Contrats hors ligne | Consignes de référence et réponses simulées | Contrôle du format et simulations d’incidents | Assertions déterministes, aucun verdict de tâche réelle |

Le [moteur](https://github.com/dubrouarthur/Bird-Harness/blob/e4f93d6e048391adc6149f0927c5285f693bcf51/birds/harness/native_terminal.py) est une implémentation indépendante. Le comparateur hors ligne instancie le contrôleur original de mini comme témoin. La CLI installée garde H117. La campagne DeepSWE porte sur le profil expérimental à un outil de Bird. Les expériences ne constituent pas une soumission officielle.

## Contrôles comparatifs

Les trois modes d’historique donnent 21 requêtes de référence identiques sur 21 à la frontière de l’adaptateur simulé. Ce contrôle exclut le modèle, le réseau et la sandbox réelle. Les tests de résistance utilisent trois cas ordinaires et cinq incidents choisis pour exercer les mécanismes de récupération.

| Incident simulé | mini 2.4.6 | H162 |
|---|---|---|
| Quinze sorties de 9 999 caractères | 156 427 octets de messages | 140 000, avec les quinze identifiants et statuts |
| Un fichier imprimé commence par le signal de fin | Arrêt après une action | Poursuite jusqu’à une demande explicite |
| Groupe coupé malgré un préfixe valide | Deux écritures simulées | Aucune |
| Identifiant de commande en double | Deux écritures simulées | Aucune |
| Branche demandée absente | Arrêt sur la branche initiale | Rappel, changement et contrôle de branche |

Le plafond de 140 000 octets appartient au test. Seul Bird a le rappel de livraison. Les scénarios sont ciblés et les actions sont simulées. Ils ne mesurent ni la fréquence de ces incidents ni un gain de score. [Reproduire le contrat](https://github.com/dubrouarthur/Bird-Harness/blob/e4f93d6e048391adc6149f0927c5285f693bcf51/bench/terminal_contract.py) · [Reproduire les incidents](https://github.com/dubrouarthur/Bird-Harness/blob/e4f93d6e048391adc6149f0927c5285f693bcf51/bench/terminal_resilience.py)

## Pourquoi les résultats diffèrent

À modèle identique, la première sortie de FastAPI comptait 68 jetons chez Bird et 71 chez mini malgré 1 794 jetons d’entrée chacun. La température zéro ne garantit pas une trajectoire identique. Pour cette tâche, H162 termine avec 137 tests corrigés et 3 134 préservés. Ni le rappel de livraison ni la réduction de l’historique ne se sont déclenchés. Ce résultat ne démontre donc aucun effet de ces deux ajouts.

Sur les 32 essais Python internes avec verdict local pour les deux versions de Bird, H161 réussit 19 exercices et H162 en réussit 17. Treize réussites communes, quatre gains, six pertes, neuf échecs communs. Les six pertes aboutissent à une demande de fin sans coupure de réponse ni suppression de tour. Le modèle pouvait conclure sans preuve d’un test réussi. Les journaux agrégés ne permettent pas d’en déduire la cause exacte. La comparaison avec mini porte sur 31 exercices, car une exécution de mini reste sans verdict.

Sur les 18 projets Git, H161 et H162 en réussissent 17 chacun. Deux épreuves de mini n’ont pas de verdict. Sur l’intersection des 16 restantes, H162 et mini réussissent les 16, H161 en réussit 15. Le choix du dénominateur change donc la conclusion.

## Limites à corriger avant une décision de publication

- Sur le banc local, le schéma indique Bash, mais le processus lance `/bin/sh`. DeepSWE lance bien Bash. Le protocole local a été conservé identique entre harnais.
- Le correcteur local Python garde un booléen final. Une interruption du correcteur ou un problème de découverte des tests peuvent être confondus avec une erreur du candidat. Le correcteur Git observe le code de sortie sans preuve distincte de fin de suite. Aucun verdict existant n’a été modifié.
- Un [diagnostic de l’origine des imports](../random20/deepswe99.md) montre que certains lanceurs Python peuvent charger le projet installé au lieu de sa copie. Cela concerne les tests de l’agent. La notation DeepSWE applique le correctif dans un environnement séparé.
- H162 local réserve au maximum 3,50 USD pour le groupe. L’ordonnanceur s’arrête au premier incident et limite chaque processus à 960 secondes, contre 1 020 précédemment. Les 50 essais locaux H162 ont produit un résultat. Le plafond de transport DeepSWE s’applique aux deux agents, qui ne réduisent pas l’historique de la même façon.
- Chaque comparaison porte sur un seul passage. Les résultats d’un modèle ou d’un échantillon ne prédisent pas ceux des autres. Les tableaux ne mélangent pas les modèles, et n’attribuent aucune note aux essais sans verdict indépendant sur DeepSWE.

# Pilote DeepSeek · dix projets Python

**H154 utilise 26 appels de moins que H117 sur 30 essais.** Deux exercices expliquent à eux seuls toute la baisse nette. Le contrôleur de mini-swe-agent utilise encore 56 appels de moins que H154. Le seul écart de réussite entre ces deux agents concerne les fichiers livrés.

Il s'agit d'un essai interne de développement, distinct de Qwen4 et du classement Harness Hub. Les dix exercices ont été créés pour Bird. Trois répétitions réutilisent les mêmes entrées et les mêmes tests. Elles ne constituent pas 30 projets indépendants.

| Agent | Livraisons conformes | Appels | Jetons en entrée | Jetons en sortie | Inférence estimée (USD) |
|---|---:|---:|---:|---:|---:|
| [Bird H117](https://github.com/dubrouarthur/Bird-Harness/tree/5613876500d002bbaf301dcf38b9864b5135b9fc/birds) | 29/30 | 250 | 621 047 | 117 918 | 0,33992 |
| [Bird H154](https://github.com/dubrouarthur/Bird-Harness/tree/0c2f09606e45b54518cb19cc93c06fd6d658b182/birds) | 30/30 | 224 | 526 588 | 106 740 | 0,29667 |
| [mini-swe-agent 2.4.6](https://github.com/SWE-agent/mini-swe-agent/tree/a83fcae82d2a08f0ee0c688f9d137b3566c097f8) adapté | 29/30 | 168 | 309 609 | 83 659 | 0,20055 |

![Nombre cumulé d’appels sur les trois passages, exercice par exercice](calls.svg)

### Détail des essais

Chaque cellule donne les livraisons conformes et le nombre total d'appels, échecs compris.

| Passage | H117 | H154 | mini-swe-agent adapté |
|---|---:|---:|---:|
| 1 | 9/10 · 83 | 10/10 · 76 | 10/10 · 54 |
| 2 | 10/10 · 86 | 10/10 · 81 | 9/10 · 56 |
| 3 | 10/10 · 81 | 10/10 · 67 | 10/10 · 58 |

- Face à H117, H154 utilise moins d'appels sur 14 paires, autant sur 3 et davantage sur 13. Les économies sur `rewrite` (15 appels) et `discovery` (11) compensent à elles seules la différence totale. Sur les huit autres exercices, les volumes cumulés sont identiques. Le coût estimé total baisse de 12,7 %, malgré une hausse au deuxième passage.
- H117 échoue au premier passage de `discovery`. Les compteurs conservés ne permettent pas d'isoler la cause. Au deuxième passage de `graph`, mini-swe-agent livre un inventaire de fichiers différent de celui demandé. Son module isolé réussit avec les tests d'origine, comme lors de ses 29 autres essais. Le journal ne précise pas le fichier en cause. Aucun verdict strict n'a été remplacé par ce diagnostic.
- H154 utilise 33,3 % d'appels et 47,9 % de crédits d'inférence estimés de plus que le comparateur. Les exercices `records` et `quota` représentent ensemble 31 des 56 appels supplémentaires. Les cinq réponses H154 interrompues à la limite de sortie concernent `records`.
- Les 224 appels H154 comprennent 60 appels avant la première demande d'écriture ou d'édition exécutée, 30 appels la contenant et 134 après, réponses finales comprises. Ce classement temporel ne dit pas quelles étapes étaient inutiles. Trois contrôles locaux H154 restent ouverts malgré un verdict indépendant positif. Ces signaux demandent une vérification du comportement contrôlé avant de supprimer une étape.

### Protocole du 21 décembre 2026

Même modèle OVH `DeepSeek-V4.1-Flash-1017`, température 0, effort par défaut, 4 096 jetons de sortie par requête, maximum de 20 étapes et 540 secondes. Chaque agent conserve sa propre définition d'une étape. Bird dispose d'une fenêtre configurée à 65 536 jetons et d'une sécurité de transport à 22 appels et 550 secondes. Le comparateur est limité à 20 appels et 540 secondes. Les maxima observés sont respectivement 20, 15 et 8 appels pour H117, H154 et mini. Les temps mesurés par les adaptateurs ne sont pas directement comparables.

Le comparateur exécute le contrôleur amont `DefaultAgent`, sa configuration `mini.yaml`, son interpréteur d'actions et son détecteur de fin, avec transport OVH et exécution en bac à sable adaptés. Le lancement public emploie `InteractiveAgent` et LiteLLM. Les trois agents utilisent un répertoire vierge par essai, sans réseau, sans accès aux identifiants et sans dépôt Git. Le transport modèle est externe au bac à sable. Les trois premiers exercices Bird ont précédé l'ajout des sept autres. Les deux reprises Bird ont conservé le jeu complet. Le comparateur a été exécuté ensuite. L'ordre et la disponibilité du service peuvent influencer les observations.

Chaque entrée de [fixtures.py](fixtures.py) contient la consigne, le module initial, les tests visibles et le contrôle indépendant. Seuls les deux fichiers initiaux sont présents dans le projet. La consigne commune ajoute le texte suivant.

> Change only lib.py. Leave the existing tests untouched. Use Python 3 and its standard library. Run python3 -m unittest -q and check the requested edge cases before answering. Do not commit.

Le vérificateur exige exactement `lib.py` et `test_lib.py`, deux fichiers ordinaires non liés de 16 000 octets maximum chacun, avec les tests d'origine inchangés. Dans un répertoire neuf, il exécute les tests visibles puis le contrôle indépendant. Ces cas vérifient des comportements, sans démontrer toutes les propriétés de complexité. Les verdicts sont indépendants de l'autoévaluation de l'agent. Il s'agit de vérifications internes et les cas sont désormais publics.

### Reproduction hors ligne des calculs

Depuis la racine du dépôt, exécuter `PYTHONPATH=bench/campaign python -m ovh154.summary`. Le script vérifie l'empreinte du [registre de 90 essais](trials.csv), les empreintes des exercices, les identifiants et les décomptes. Il compare seulement les triplets ayant tous un verdict. Les colonnes vides indiquent une mesure indisponible. Les catégories d'actions diffèrent selon les outils. La colonne `calls` dénombre les requêtes modèle. Le [journal de décisions H154](https://github.com/dubrouarthur/Bird-Harness/blob/0c2f09606e45b54518cb19cc93c06fd6d658b182/bench/campaign/random20/audit154.md) permet de dater la première écriture. Les calculs utilisent 0,31 USD par million de jetons en entrée et 1,25 USD en sortie, hors hébergement et sondes. Les chiffres sont des estimations au tarif catalogue.

La reproduction recalcule les agrégats sans relancer les modèles. Elle ne reconstitue pas les conversations. Ce pilote ne justifie ni une attribution du gain à un correctif précis ni un changement de version en production.

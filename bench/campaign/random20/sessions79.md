# Bird 79 · Conserver les lignes utiles quand l’agent relit le code

[Position de Bird](scores.md) · [Difficulté de DeepSWE](../rotation/difficulty.md) · [Comparaison de huit harnais](sessions76.md) · [Version précédente](sessions78.md) · [CLI 79](https://github.com/dubrouarthur/Bird-Harness/tree/fa3a400a324286d59678741eac8d86bc4fe69eb2) · [BirdS 79](https://github.com/dubrouarthur/BirdS/tree/002c73f9f0db779f0a866a21648670ff36314806)

**Le gain mesuré concerne le volume du contexte.** Sur 12 parcours synthétiques identiques, les jetons d’entrée estimés baissent de 27,26 %. La série 79 attend une évaluation indépendante de la résolution avec Qwen. La dernière comparaison commune sur 16 tâches reste à 19,05 % pour Bird 52, 26e sur 26 localement. Le premier, DeepSeek Harness, obtient 67,99 % sur ce sous-ensemble.

![Jetons d’entrée estimés sur les mêmes parcours](tokens79.svg)

## Quand faut-il réorienter l’agent ?

Sur [165 trajectoires publiques](action-profile.csv), cinq harnais utilisent Qwen4‑35B‑A3B avec effort élevé sur les mêmes 11 tâches DeepSWE, trois fois chacune. Un tour regroupe les actions de la même étape ATIF. Les étiquettes d’édition, de test et de commit reposent sur les noms et arguments des outils. Un signal de ce type ne prouve ni le succès de la commande ni la validité du correctif.

| Tours avant la première édition ou suite détectée | Médiane | 95e centile | Maximum | Au moins 44 tours |
|---|---:|---:|---:|---:|
| 96 réussites | 21 | 43 | 72 | 4 |
| 69 échecs | 22 | 42 | 77 | 3 |

Les distributions se recouvrent. Fermer automatiquement la session à 44 tours aurait exposé quatre résolutions à une interruption. Sur les 86 réussites où le classificateur repère un commit, la médiane avant le premier commit atteint 93 tours. Dix autres réussites n’ont aucun commit identifié par ce classificateur. [Calcul des intervalles](phase_stats.py) · [Quantiles](phases79.csv)

La 79 compte les tours consécutifs de consultation de sources reconnus sur une même révision. Elle récapitule la situation après 44 et 80 tours, puis à intervalles croissants. Une lecture groupée compte pour un tour. Le rappel indique les changements enregistrés, les bilans de tests valides et les vérifications à reprendre. Le modèle garde le choix de la prochaine action. Aucun crédit de progression, aucune écriture et aucune validation Git ne découlent du compteur. Cette mesure en cours de tâche diffère du délai initial du tableau. Les seuils restent des hypothèses à éprouver sur les autres groupes.

Sur les 1 500 premières actions du pilote 72, une relecture exploratoire a repéré 1 217 observations compatibles et une suite maximale de 110. Elle aurait affiché neuf rappels **si les décisions étaient restées les mêmes**. Cette approximation utilise les sorties observées et les intentions d’édition comme frontières de révision. Les journaux n’attestent pas toutes les conditions de la boucle réelle. Aucun résultat de résolution ne peut en être déduit.

## Ce que Bird adapte

- [Pi, choix de la frontière de compactage](https://github.com/earendil-works/pi/blob/71023aec1546d6d677a65669c5665c0927ce0dd0/packages/coding-agent/src/core/compaction/compaction.ts#L430-L449) conserve les appels et leurs résultats ensemble. Bird conserve les paires et le résultat le plus récent en entier. Une plage commune ne peut être retirée d’une réponse antérieure que si la suivante la restitue à l’identique. La comparaison porte sur les lignes entières, dans le même fichier et à la même révision. Le journal d’origine reste intact.
- [OpenCode, protection des résultats récents](https://github.com/anomalyco/opencode/blob/e3c4eb242585dcd77be1a867391b7c25fd47ce52/packages/opencode/src/session/compaction.ts#L271-L311) et [détection des appels répétés](https://github.com/anomalyco/opencode/blob/e3c4eb242585dcd77be1a867391b7c25fd47ce52/packages/opencode/src/session/processor.ts#L353-L376) traitent séparément le volume du contexte et le comportement de l’agent. Bird distingue la déduplication exacte des lignes et le rappel de vérification. La pagination, les erreurs, les changements de révision et les messages intercalés restent des frontières.
- Le premier prototype inscrivait chaque rappel dans l’historique. Dans un des témoins, cela avançait le nettoyage et réduisait le nombre de lignes repères visibles de 252 à 90. Le rappel retenu ne dure qu’une requête. Dans les 12 paires, les ensembles de marqueurs visibles concordent à **chacune des 684 requêtes** par version. Cela reste une mesure de présence du texte, sans garantie que le modèle saura l’utiliser.
- En complément du [contrôle de fin d’OpenHands étudié en 72](method72.md), la 79 reconnaît des obligations Git explicites telles que « You must commit your changes » ou « Vous devez créer un commit ». La reconnaissance active la vérification de livraison. Le suivi reste volontairement limité à des formulations complètes. Les permissions ne changent pas. Les conditions, citations et formulations ambiguës font partie des tests négatifs.

## Résultats locaux, prompts et actions imposés

| Contrôle | Bird 78 | Bird 79 | Évolution |
|---|---:|---:|---:|
| Jetons estimés, 6 parcours de lecture native | 2 903 335 | 1 850 867 | −36,25 % |
| Jetons estimés, 6 parcours avec commandes de lecture | 2 212 238 | 1 870 143 | −15,46 % |
| Total des 12 parcours | 5 115 573 | 3 721 010 | −27,26 % |
| Dont 4 parcours sans chevauchement | 1 708 913 | 1 709 289 | +0,02 % |
| Appels simulés, dont 660 lectures | 684 | 684 | 0 |
| Consignes Git, y compris les refus et fausses déclarations de livraison | 41/56 | 56/56 | +15 |
| Deux séquences de 86 lectures puis correction, Git et pytest réels | 2/2 | 2/2 | Identique |
| Quatre séquences de 100 fichiers avec plusieurs tailles de contexte | 4/4 | 4/4 | Identique |

Les parcours de lecture concentrent volontairement les recouvrements. Chaque version reçoit six scénarios avec lecture native et six avec commandes simulées, de 20 ou 90 lectures. Ces sessions se terminent avec une obligation de livraison ouverte. Le harnais la signale dans les douze cas. Le gain de volume ne fournit aucune estimation de réduction de facture réelle, qui dépend entre autres du cache. [Mesures](series79.csv) · [Scénarios](series79.py) · [Comptage local](token_count79.py)

Un [test complémentaire](varied79.py) de la 79 fait varier la taille et la direction des lectures sur 500 séries déterministes. Sur 6 227 lectures, il retire 44 824 occurrences redondantes. Les 62 727 lignes distinctes cumulées par série restent présentes. Ce contrôle isole la présentation des lectures au modèle. Il n’exécute pas la boucle entière.

Dans les [deux séquences Git](git79.csv), un fournisseur simulé émet 93 actions en 95 requêtes. Le test échoue avant la correction et passe ensuite. Une seule modification est livrée par commit local, les tests restent inchangés et l’arbre est propre. Les [scénarios de contexte](pressure79.csv) utilisent des fenêtres de 12 288 à 65 536 jetons et une sortie maximale de 2 048 pour provoquer le compactage. Chaque version conserve l’instruction initiale dans les 447 requêtes, avec 15 passages de relais et aucun résultat d’outil orphelin. Les résumés sont scriptés. Un cinquième cas qui dépasse la fenêtre de 8 192 s’arrête sans appel et sans commit. Il compte séparément.

## Vérifications d’intégration

Sur les branches expérimentales, la suite autonome compte 2 675 tests réussis et 4 ignorés. La sélection côté BirdS compte 3 485 réussites, 28 tests ignorés et deux avertissements. Ces suites se recouvrent. Les 34 modules vérifiés après extraction concordent et les neuf contrôles de démarrage passent. L’exécution groupée initiale avait renvoyé un statut global non nul malgré les bilans positifs. Les trois relances avec statuts indépendants, y compris les comparaisons Git, ont toutes renvoyé zéro. Aucun changement de production.

## Reproduire les mesures

Avec Python 3.12, Git, pytest, Jinja2 et tokenizers, placer les sources autonomes de la version évaluée en tête de PYTHONPATH. Depuis ce dossier, définir BIRD_TOKENIZER_DIR vers les deux fichiers tokenizer.json et chat_template.jinja de la [révision Qwen de référence](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/7e689cc8aa1658cac9c3186dacd502852f312385). Le compteur valide leurs identifiants. Exécuter chaque version dans un environnement de test sans identifiants. Les commandes Git utilisent des dépôts temporaires.

```bash
python phase_stats.py action-profile.csv
python series79.py
python real79.py
python pressure79.py "$PYTHONPATH"
python plot79.py
# Sur la 79 uniquement
python varied79.py
```

PYTHONPATH désigne ici un seul répertoire source. Les durées et identifiants locaux peuvent modifier le comptage. En rejouant les cinq scénarios de contexte, l’écart maximal constaté a été de deux jetons par scénario, sans autre écart dans les rapports. Le [jeu de vérifications hors ligne](test_sessions79.py) contrôle les paires, les totaux, le graphe et les états de livraison publiés.

La décision de promotion exige encore un essai du candidat avec de vraies réponses, les mêmes tâches que la référence, les vérificateurs externes et une comparaison des coûts, délais et régressions. La [rotation élargie](../rotation/) reste à exécuter. Ne pas attribuer à la 79 le résultat de la 72.

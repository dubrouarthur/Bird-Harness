# DeepSWE 1.1 · Du premier outil à la demande de commit

**216 trajectoires publiques sur les 108 mêmes tâches.** Premier essai noté de chaque harnais, Qwen4-35B-A3B-FP8, effort élevé, endpoint du Hub. OpenHands SDK 1.62.0 et mini-swe-agent 2.4.6.

Les deux harnais réussissent sur 38 tâches. OpenHands seul en réussit 23, mini seul 17. Les deux échouent sur 30.

## Quand les agents passent à l’édition

Le premier indice d’édition arrive plus tard chez OpenHands sur 80 tâches, plus tôt sur 22 et au même tour sur 6. Un tour correspond à une étape ATIF avec au moins un appel d’outil. Les rangs commencent à 1. Les appels du modèle et les tours avec outil sont comptés séparément.

| Mesure | OpenHands SDK | mini-swe-agent |
|---|---:|---:|
| Réussites sur 108 | 61 | 55 |
| Appels du modèle | 13 050 | 9 371 |
| Tours avec outil | 12 899 | 9 369 |
| Actions demandées | 14 187 | 10 552 |
| Rang médian de la première édition | 23,5 | 18 |
| Rang médian de la première suite repérée | 39 (101 essais) | 33 (101 essais) |
| Rang médian de la première demande de commit | 101 (101 essais) | 71 (107 essais) |
| Tours avant la première édition, médiane | 22,5 | 17 |
| Tours de la première à la dernière édition incluses, médiane | 67,5 | 48,5 |
| Tours après la dernière édition, médiane | 7 | 7 |

Les phases comprennent toutes les actions de leur intervalle. Les médianes de phase ne s’additionnent pas. Les rangs manquants sont exclus des médianes.

## Groupes d’actions et vérification

| Mesure | OpenHands SDK | mini-swe-agent |
|---|---:|---:|
| Tours avec plusieurs actions | 1 095 | 1 178 |
| Dont groupes avec uniquement des indices de lecture | 475 | 886 |
| Dont groupes avec une édition possible | 373 | 50 |
| Tours groupés dans les 20 premiers tours de chaque essai | 548 | 896 |
| Essais avec édition dans les 20 premiers tours | 47 | 64 |
| Essais avec suite dans les 20 premiers tours | 19 | 21 |
| Essais avec une suite avant la première édition | 21 | 12 |
| Essais avec une suite entre deux éditions | 100 | 98 |
| Essais avec une suite après la dernière édition | 74 | 74 |
| Essais avec diff ou statut Git après la dernière édition | 92 | 105 |
| Tours avec une suite repérée | 1 068 | 784 |
| Dont tours avec filtre dans une commande de test | 1 052 | 767 |

La détection de suite retient une seule invocation reconnue par action et exclut tout tour contenant aussi une édition possible. Elle peut manquer des scripts ou des commandes enveloppées. Un filtre indique une sortie potentiellement partielle. Aucun résultat de test n’est déduit. Un groupe décrit des appels dans la même réponse, sans présumer une exécution simultanée.

## Les agents demandent-ils un commit dans le terminal ?

| Mesure | OpenHands SDK | mini-swe-agent |
|---|---:|---:|
| Essais avec demande de commit, détection simple | 71 | 83 |
| Essais avec demande de commit, détection élargie | 101 | 107 |
| Parmi les réussites | 61/61 | 55/55 |
| Parmi les échecs | 40/47 | 52/53 |
| Essais avec demande de commit après la dernière édition | 89 | 103 |
| Essais avec dernière édition, puis suite, puis commit sur trois tours distincts | 59 | 58 |
| Actions de terminal avec demande de commit | 123 | 205 |
| Dont actions contenant aussi git add | 58 | 109 |
| Dont actions contenant aussi un changement de répertoire | 123 | 199 |
| Dont actions contenant git -c ou git config | 68 | 115 |

Une demande de commit figure dans toutes les réussites et dans la plupart des échecs. Le marqueur simple recherche git commit avec un éventuel changement de répertoire via -C. La version élargie reconnaît aussi des options globales, dont -c, et des préfixes d’environnement. Les trois dernières catégories peuvent se recouper. Une commande composée peut s’arrêter avant le commit. Seuls des contrôles Git indépendants pourraient confirmer le changement de HEAD.

## Sources et reproduction

L’[archive du Hub](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/trials.csv.gz) fixe les verdicts, versions et chemins. Une tentative d’infrastructure sans note est exclue. Les numéros de paire suivent l’ordre des identifiants de tâche triés. Ils sont indépendants du tirage historique de Bird.

Le [relevé](peer_phases.csv) conserve les empreintes SHA-256 des trajectoires et les compteurs. Le [calcul](peer_phases.py) utilise les catégories publiques de [events121](../random20/events121.py) et le détecteur de suite de [signals121](../random20/signals121.py). Une édition repérée peut avoir échoué. Une commande citée dans un script peut être comptée et un alias peut être ignoré. Les comparaisons restent descriptives. Elles ne mesurent aucun effet causal sur Bird.

Depuis la racine du dépôt, remplacer le chemin du script si nécessaire. La première commande recalcule le rapport hors ligne. La seconde compare les données publiques aux 216 empreintes et compteurs. Aucune commande issue des trajectoires n’est exécutée.

```sh
export PYTHONPATH=bench:bench/campaign
python -BP bench/campaign/ovh159/peer_phases.py
python -BP bench/campaign/ovh159/peer_phases.py --refresh
```

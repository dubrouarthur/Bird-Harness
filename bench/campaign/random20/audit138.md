# H138 · Le test sélectionné a-t-il vraiment tourné ?

21 décembre 2026 · [Code expérimental](https://github.com/dubrouarthur/Bird-Harness/tree/2fe32e14d6d75e9596ad4a4e52c314dd4f7d233c) · [Résultats par version](../../../docs/fr.md) · [Étude précédente](audit137.md)

**H138 corrige deux cas de validation prématurée.** Sur 42 contrôles locaux conçus pour ces défauts et leurs cas voisins, H137 en réussit 12 et H138 en réussit 42. H138 n’a pas été évalué avec Qwen. Ces contrôles ne mesurent donc aucun gain DeepSWE. H117 reste la référence stable.

**Validation locale.** [42 contrôles ciblés](https://github.com/dubrouarthur/Bird-Harness/blob/2fe32e14d6d75e9596ad4a4e52c314dd4f7d233c/tests/test_case_selection138.py) sur les deux révisions, puis 3 937 tests réussis et 4 ignorés sur la suite complète de H138. La campagne de validation des rapports compte 315 tests réussis. Les 16 verdicts H124 et H126 des huit lots concordent avec les journaux et les reçus déjà publiés.

## Où Bird perd des tâches

![Sur les onze premiers essais DeepSWE communs, OpenHands en réussit dix en 1 336 appels, Bird H119 quatre en 3 288 appels.](draw138-fr.svg)

[Version anglaise du graphique](draw138-en.svg) · [Correspondance entre les numéros et les tâches](schedule.csv) · [Calcul](map138.py)

Le graphique conserve les versions de la série H114–H126 avec onze premiers essais notés. Chaque version affronte séparément les mêmes 25 témoins. La barre compte les appels au modèle, indépendamment de la longueur des échanges. Le nombre d’appels ne mesure donc pas directement le prix.

* H119 a demandé plus d’appels que chacun des 25 témoins. Les quatre tâches résolues par H119 ont toutes été résolues par OpenHands SDK. Parmi les sept échecs de H119, 19 témoins sur 25 ont résolu la tâche 18 et 4 sur 25 ont résolu la tâche 7. Le tirage contient donc aussi des tâches souvent réussies par d’autres.
* La référence stable H117 a dix verdicts DeepSWE. Sur ces seules tâches, H117 obtient 4/10 en 2 689 appels, OpenHands SDK 9/10 en 1 154 et DeepSeek Harness 8/10 en 1 249. Le onzième résultat de H117 reste inconnu.
* Dans les [reçus de Bird](receipts89.json), un repère hôte `last_direct_green` strictement postérieur à `last_write_ok` apparaît sur 5 essais H117, 6 essais H119 et 5 essais H120. Parmi ces essais, respectivement 3, 2 et 4 ont échoué au verdict indépendant. L’absence du champ ne renseigne pas sur l’exécution. Même présent, ce repère n’atteste ni la portée exacte du contrôle ni la conformité du livrable. Les reçus ne permettent pas de relier ces échecs aux bogues reproduits ci-dessous.

## Deux reproductions avec de vrais processus

| Situation | Avant | H138 |
|---|---|---|
| Node 24.22.3, filtre de nom sans correspondance, sorties spec et TAP | Le lanceur sort avec le code 0 et attribue un succès au fichier chargé. Bird pouvait valider le contrôle. | Si seuls les fichiers apparaissent sous un filtre, la sélection reste à confirmer. Un vrai test nommé peut confirmer une exécution. Une sortie réduite aux totaux reste indéterminée. |
| pytest 9.2.0, une assertion échoue, puis le projet active `--collect-only` dans `pytest.ini` | Relancer la même commande effaçait l’échec. Une vérification différente limitée au cas facile suffisait ensuite pour valider la révision. | La collecte reste ouverte même après un succès sur une autre sélection. Une simple liste de compteurs en mode très silencieux reste ambiguë. Le contrôle peut se fermer après le retour d’un bilan positif pour la même commande et le même dossier. |

Le [registre de vérification](https://github.com/dubrouarthur/Bird-Harness/blob/2fe32e14d6d75e9596ad4a4e52c314dd4f7d233c/birds/canvas/work_evidence.py) garde un indicateur par commande et dossier, sans stocker les noms de tests ni leurs sorties. Il conserve la demande de confirmation à travers une coupure puis une reprise. Il n’autorise aucune nouvelle commande automatique. Le rappel d’état distingue désormais le code de sortie, le délai dépassé, le rapport incomplet et l’absence de statut.

**Limites.** Une assertion au niveau d’un module JavaScript ou un test nommé comme un chemin peuvent conduire à une demande de vérification supplémentaire. Un rapport mixte peut attester la présence d’un test nommé sans démontrer que tous les cas attendus ont tourné. Le contrôle de sortie porte sur des formats reconnus et une fenêtre bornée. Un script arbitraire et du texte imprimé ne fournissent aucune garantie générale.

## Ce que montrent les actions publiques

L’[analyse](analysis138.py) joint deux relevés publics par empreinte SHA-256 et vérifie la tâche, le harnais, l’essai, le verdict, les tours et la dernière édition. Elle compte cinq harnais, onze tâches DeepSWE, trois essais chacun. Aucun contenu de solution n’est nécessaire.

Sur 165 trajectoires, après le dernier tour avec une action classée comme édition, 109 contiennent à la fois une mention textuelle de test et une forme de commande reconnue, 21 une mention seule, 12 une forme de commande seule et 23 aucune des deux. Une édition tentée peut avoir échoué. Le tour même de l’édition est exclu. [Détecteurs](markers136.py) · [Mesures](markers136.csv)

| Harnais | Trajectoires | Au moins une sortie filtrée favorable sans signal négatif dans la fenêtre | Dont échec indépendant |
|---|---:|---:|---:|
| OpenHands SDK | 33 | 20 | 7 |
| DeepSeek Harness | 33 | 23 | 5 |
| Claude Code | 33 | 17 | 6 |
| Codex | 33 | 4 | 2 |
| mini-swe-agent | 33 | 1 | 0 |
| **Total** | **165** | **65** | **20** |

Le [second relevé](verification125.py) retient les appels avec une seule suite identifiable. Une sortie favorable doit être associée à cet appel, contenir un marqueur positif et provenir d’une commande suivie d’un filtre tel que `tail` ou `grep`. La colonne centrale exclut les trajectoires avec un marqueur d’échec dans les observations des appels retenus après la dernière édition. Ces indicateurs textuels diffèrent de la télémétrie hôte de Bird. Ils ne garantissent ni un statut de processus connu ni une couverture complète. Ils ne montrent pas que filtrer une sortie cause les échecs.

[OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/terminal/terminal/terminal_session.py#L253-L300) distingue le statut manquant par une valeur spéciale. [DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/shell/tool-bash/src/index.ts#L154-L176) transmet séparément code de sortie, signal, expiration, interruption et troncature. Ces versions publiques illustrent un principe repris dans Bird. Elles ne prouvent pas quelle option était active lors de chaque essai.

## Coût de l’inférence hors hébergement

| Six lots de reprise et de répétition | Créneaux | Réussites | Appels | USD |
|---|---:|---:|---:|---:|
| Premiers essais rétablis | 4 | 1 | 894 | 0,328026032 |
| Répétitions kgateway, créneaux 34 et 54 | 6 | 2 | 752 | 0,255693472 |
| H118, créneau 4, interrompu | 1 | inconnu | ≥ 480 | ≥ 0,229256332 |

Les dix verdicts sont déjà inclus dans les reçus. Le [nouveau compteur partiel](interruption138.csv) est celui du job `6b2863c81ba84414f2881179`. Il ne reçoit aucun verdict. Le [rapprochement](ledger138.py) exclut le premier essai kgateway du tableau des répétitions. Les six lots représentent au moins 0,812975836 USD.

En ajoutant les [huit lots distincts H124 et H126](audit137.md), le total observé pour ces quatorze lots atteint **au moins 1,955533260 USD**. Les 26 essais notés, répétitions comprises, représentent 3 587 appels et 1,485254812 USD. Les huit essais interrompus avec compteur représentent au moins 1 157 appels et 0,470278448 USD. Dix-sept créneaux restent sans compteur exploitable ni verdict. Les derniers compteurs cumulatifs remplacent les relevés antérieurs. Ce minimum exclut les machines et ne prétend pas reconstituer la facture du compte.

## Critère de publication

Le [classement](https://huggingface.co/spaces/harness-hub/harness-leaderboard) ne contient pas Bird. Lors du contrôle du 21 décembre, l’[index courant](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/results/index.json) correspondait à l’[archive v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json). Sur Qwen4-35B-A3B-FP8, effort élevé, Claude Code obtient 61,86 %, OpenHands SDK 61,54 % et DeepSeek Harness 60,09 %. Ces moyennes portent sur l’ensemble du protocole. L’ordre numérique ne prouve pas une différence statistique. Le contrôle de l’archive a vérifié 14 625 essais Qwen et 1 500 entrées de comparaison du tirage.

La prochaine mesure doit conserver le tirage gelé de 20/195 tâches, dont 11/108 DeepSWE 1.1 hors Internet avec boucle locale et 9/87 Terminal-Bench 2.1 en ligne. Conserver les répétitions séparées, comparer sur les mêmes essais notés et contrôler si les rappels supplémentaires consomment plus d’appels. L’itinéraire d’inférence de Bird via Pearl Research ne certifie pas l’identité des poids avec le serveur FP8 du Hub. Aucun nouveau point sur la courbe de réussite sans verdict.

## Reproduction

Depuis la racine du dépôt, avec Python 3.12, pytest et Node 24. Les deux révisions doivent être disponibles localement.

```sh
export PYTHONPATH=bench:bench/campaign
python -B -m random20.analysis138
python -B -m random20.ledger138
python -B -m unittest -q random20.test_analysis138 random20.test_map138 random20.test_ledger138
python -B bench/campaign/release_check.py
unset PYTHONPATH
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h137" 367714755ba55750e150d2f15a1831126afd0c9a
git worktree add --detach "$tmp/h138" 2fe32e14d6d75e9596ad4a4e52c314dd4f7d233c
cp "$tmp/h138/tests/test_case_selection138.py" "$tmp/"
for version in 137 138
do
  (cd "$tmp/h$version" && python -B -m pytest -q -p no:cacheprovider ../test_case_selection138.py)
done
(cd "$tmp/h138" && python -B -m pytest -q -p no:cacheprovider tests)
git worktree remove "$tmp/h137"
git worktree remove "$tmp/h138"
```

# Bird H137 · Corriger la bonne ligne et mesurer les tests

**21 décembre 2026.** [Expérience H137](https://github.com/dubrouarthur/Bird-Harness/tree/367714755ba55750e150d2f15a1831126afd0c9a) · [Tableaux des essais notés](../../../README.md#each-candidate-vs-stable-h117) · [Analyse précédente](audit135.md)

**Aucune nouvelle note Qwen.** Sur les 52 mêmes contrôles d’édition ciblés, H135 en réussit 16, H136 en réussit 38 et H137 en réussit 52. La sélection reproduit des défauts observés sur des exemples construits. On ignore combien d’échecs DeepSWE les impliquent. La référence stable reste H117.

## Pourquoi une écriture pouvait réussir sur la mauvaise ligne

Dans un fichier de trois lignes identiques, un bloc de deux lignes peut commencer à la première ou à la deuxième ligne. Le comptage précédent sautait directement après la première occurrence. Une demande visant la troisième ligne pouvait donc modifier les deux premières.

| Situation reproduite | Réponse de H137 |
|---|---|
| Deux occurrences qui se chevauchent | Reconnaître les deux. Si la ligne choisie appartient aux deux, refuser le lot entier et demander une citation plus précise. |
| Blocs affichés à l’identique avec des fins de ligne Windows et Unix | Chercher les deux dans la vue numérotée et ramener les positions aux octets originaux avant sauvegarde. |
| Deux occurrences sur une ligne et une troisième différente par ses espaces | Empêcher le rapprochement approximatif de déplacer la modification vers une ligne sans occurrence exacte. Ce cas échappait à H136. |
| Un outil ou un autre processus décale le texte après lecture | Refuser une sélection par ligne devenue obsolète et demander une nouvelle lecture. Un refus répété ne rafraîchit jamais la vue. |
| Une simple lecture révèle une nouvelle révision | Invalider l’état antérieur sans attribuer l’écriture à Bird ni prolonger les commandes autorisées. |

Le [contrôle de version de DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/fs/fs-observation-policy/src/index.ts#L60-L102) associe une version observée à une cible et à un acteur quand cette politique est activée. Bird contrôlait déjà le contenu entre sa lecture interne et la sauvegarde atomique. Ce contrôle ne couvrait pas le délai entre l’affichage numéroté et le début de l’édition. Dans H137, le processus local mémorise dans la session une empreinte de la cible résolue et du contenu de la dernière lecture numérotée. Elles ne sont pas ajoutées au texte remis au modèle.

Cette protection concerne les sélections par numéro après une lecture explicite du fichier dans la même session. Elle ne garantit pas qu’une ligne particulière ait été vue. Une lecture partielle renouvelle l’observation du fichier entier. Les éditions sans sélecteur et les écritures par le terminal conservent leur contrat. Un changement légitime peut exiger une nouvelle lecture.

**Validation.** [Sélection et délimitation](https://github.com/dubrouarthur/Bird-Harness/blob/367714755ba55750e150d2f15a1831126afd0c9a/tests/test_edit_coordinates136.py) · [Révision et sélection](https://github.com/dubrouarthur/Bird-Harness/blob/367714755ba55750e150d2f15a1831126afd0c9a/tests/test_view_guard137.py). Un contrôle supplémentaire croise les 64 combinaisons de fins de ligne d’un fichier de six lignes avec 512 sélections et 64 refus attendus. Il utilise une nouvelle interface interne et reste hors des 52 cas communs. Une première passe complète de H137 a détecté que la lecture qui révélait un changement externe laissait passer 12 commandes au lieu de 8 dans le scénario d’inactivité. Le garde-fou distingue maintenant cette révision d’une écriture de Bird. Suite complète finale de H137, 3 895 tests réussis, 4 ignorés. H136 reste un état intermédiaire.

## Quand le premier « test » est une recherche

L’ancien compteur `first_test_like` repérait une mention, y compris dans `rg pytest`. À l’inverse, `node --test` pouvait lui échapper. Nous avons appliqué ce même compteur et le [détecteur de commandes](signals121.py) aux [165 trajectoires publiques vérifiées](markers136.csv) de cinq harnais, onze tâches DeepSWE et trois essais par tâche. Le second cherche une forme de commande, y compris certains préfixes. Il peut encore manquer un script, interpréter du texte cité ou repérer un programme qui ne démarre pas. Aucun des deux ne donne un verdict.

| Harnais | Traces | Premier repère différent | Dernier repère différent | Avant première édition, mention / commande | Après dernière édition, mention / commande |
|---|---:|---:|---:|---:|---:|
| OpenHands SDK | 33 | 7 | 4 | 12 / 10 | 25 / 27 |
| DeepSeek Harness | 33 | 9 | 4 | 18 / 15 | 28 / 29 |
| Claude Code | 33 | 11 | 7 | 15 / 10 | 27 / 28 |
| Codex | 33 | 11 | 9 | 8 / 3 | 24 / 21 |
| mini-swe-agent | 33 | 9 | 20 | 11 / 7 | 26 / 16 |
| **Total** | **165** | **47** | **44** | **64 / 45** | **130 / 121** |

Le changement de repère inclut les passages de présence à absence. Les tours à plusieurs outils n’imposent aucun ordre interne. Sur 2 644 actions comportant une mention, 695 n’ont pas la forme de commande reconnue. À l’inverse, 133 des 2 082 actions ayant cette forme ne contiennent aucune des mentions historiques. Ces écarts mesurent la sensibilité de l’indicateur. Ils ne sont pas des taux d’erreur certifiés.

**FastAPI, première tentative.** Les cinq témoins ont réussi. Chez DeepSeek, le premier repère passe du 3ᵉ au 62ᵉ tour avec outil. Avec le second détecteur, le premier repère apparaît au tour 57 pour OpenHands, 65 pour Claude Code, 35 pour Codex et 29 pour mini-swe-agent. Ces positions ne se comparent pas directement aux appels du fournisseur.

Pour [Bird H126 sur FastAPI](https://huggingface.co/jobs/adubrou/6b2869d3b24e6835cb5cb33d), deux groupes mixtes sont refusés aux réponses 1 et 9. La première demande d’écriture apparaît à l’appel 33. Le dernier relevé cumulé fait état de 42 sauvegardes réussies et de six erreurs d’édition. Le seul repère historique est à l’appel 244. Après la dernière sauvegarde à l’appel 249, aucune nouvelle mention n’est comptée jusqu’à l’action 259. Le relevé de l’appel 260 précède la remise de cette réponse au harnais. Les données agrégées ne permettent ni de reclasser les commandes antérieures ni de conclure que Bird n’a exécuté aucun test. **Cet essai n’a pas de verdict.**

Le [nouvel observateur](markers136.py) peut compter les deux repères à la fermeture sur les tours avec outils de Bird. Il ne conserve ni instruction, ni argument, ni résultat brut. Le calcul s’abstient en cas de trace indisponible ou incohérente. Cinq lanceurs H117 et H126 ont été compilés avec et sans transmission de compteurs au contrôleur. Aucun job n’a été lancé. Le prochain essai doit vérifier les résultats sur la révision finale et comparer les mêmes conditions dans les deux groupes.

## Coût des huit lots H124 et H126

| Périmètre du tirage initial | Créneaux | Appels relevés | Inférence USD hors hébergement |
|---|---:|---:|---:|
| H124, DeepSWE, 1 réussite | 7 | 1 302 | 0,690420276 |
| H124, Terminal-Bench, 3 réussites | 7 | 522 | 0,171644924 |
| H126, Terminal-Bench, 2 réussites | 2 | 117 | 0,039470108 |
| **Verdicts uniques** | **16** | **1 941** | **0,901535308** |
| [Interrompus avec compteur partiel](interruptions136.csv) | 7 | ≥ 677 | ≥ 0,241022116 |
| Sans verdict ni compteur exploitable | 17 | inconnu | inconnu |

Le total observable sur ces huit lots atteint au moins 1,142557424 USD hors hébergement. Les journaux sont cumulatifs. Nous retenons le dernier compteur disponible par essai interrompu et ne l’ajoutons pas à un verdict du même créneau. La date du CSV est celle de création du job. Les champs vides restent inconnus. Les montants viennent des compteurs d’inférence et ne constituent pas une facture. Les deux succès H126 donnent une égalité locale au premier rang sur deux exercices Terminal-Bench. Ils ne donnent aucun score DeepSWE ou classement général.

Les huit lots ont été vérifiés sans relance. Le [tirage initial](schedule.csv) comprend 11/108 tâches DeepSWE 1.1 hors Internet avec boucle locale et 9/87 tâches Terminal-Bench 2.1 en ligne. Le [tirage élargi](../random40/README.md) reste fixé. Les tableaux et courbes de score conservent les seuls verdicts indépendants. L’[index en ligne](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/results/index.json) du [classement](https://huggingface.co/spaces/harness-hub/harness-leaderboard) avait le 21 décembre à 03 h 24 UTC la même empreinte SHA-256 que l’[archive](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.20/20261220T075659Z/index.json). Bird est absent des 392 cellules. Claude Code obtient la meilleure moyenne numérique Qwen4 en effort élevé, 61,86 %, suivi d’OpenHands SDK à 61,54 % et de DeepSeek Harness à 60,09 %. Ces écarts ne démontrent pas de différence statistiquement significative. Le contrôle de l’archive v0.1.20 a vérifié 14 625 essais Qwen4-35B-A3B-FP8 en effort élevé et les 1 500 entrées des 25 témoins du tirage. La route Pearl Research de Bird n’atteste pas l’identité des poids ni des conditions de service du Hub.

## Reproduire

Depuis la branche principale, sans clé ni inférence. Les deux premières commandes Python sont locales. Les deux suivantes lisent le Hub public et vérifient les empreintes.

```sh
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -B -m random20.analysis136
python -B -m unittest random20.test_analysis136
python -B -m random20.markers136 | diff -u bench/campaign/random20/markers136.csv -
(cd bench/campaign/random20 && python -B feedback84/check_hub.py)
```

Pour les contrôles d’édition, utiliser un clone avec la branche expérimentale et les dépendances de test. Les échecs des deux anciennes versions sont attendus. Le contrôle des 64 combinaisons se lance uniquement sur H137.

```sh
unset PYTHONPATH
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h135" a2de0c9131c4c9e342d2d75fc29486c0da6fa046
git worktree add --detach "$tmp/h136" 4593fbce4467ecd2299a41d8301a48175ffaf091
git worktree add --detach "$tmp/h137" 367714755ba55750e150d2f15a1831126afd0c9a
mkdir "$tmp/common"
cp "$tmp/h137/tests/test_edit_coordinates136.py" "$tmp/h137/tests/test_view_guard137.py" "$tmp/common/"
for version in 135 136 137
do
  (cd "$tmp/h$version" && python -B -m pytest -q -p no:cacheprovider -k 'not every_combination' ../common/)
done
(cd "$tmp/h137" && python -B -m pytest -q -p no:cacheprovider tests)
for version in 135 136 137
do
  git worktree remove "$tmp/h$version"
done
```

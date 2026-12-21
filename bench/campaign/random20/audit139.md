# H139 · Pourquoi Bird relit-il les mêmes fichiers ?

21 décembre 2026 · [Code expérimental](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) · [Comparaison des premiers essais](../../../docs/fr.md) · [Étude précédente](audit138.md)

**Une boucle de relecture a été reproduite et corrigée.** À partir de sept extraits d’un même fichier, le compactage pouvait supprimer des lignes encore nécessaires. Bird les redemandait et perdait entre-temps d’autres extraits. Dans douze sessions synthétiques, H139 termine les douze en 102 requêtes, contre cinq en 155 requêtes pour H138. Le modèle est simulé. Les [verdicts Qwen4-35B-A3B en effort élevé](audit141.md) sont suivis séparément.

## Le signal observé dans les essais réels

Sur les [onze premiers essais communs](draw138-fr.svg) de DeepSWE 1.1, **H119 se classe 23ᵉ sur 26** avec 4 réussites en 3 288 appels. OpenHands SDK en obtient 10 en 1 336 appels. H120 se classe 25ᵉ ex æquo avec une réussite en 3 117 appels. Chaque version est comparée aux mêmes 25 témoins. Le classement local couvre 11 des 108 tâches du banc.

| Résultat de H119 à H120 | Tâches | Appels H119 | Appels H120 | Lignes déjà observées H119 | Lignes déjà observées H120 |
|---|---:|---:|---:|---:|---:|
| Réussite puis échec | 4 | 1 309 | 1 459 | 3 734 / 12 131 | 5 255 / 11 755 |
| Deux échecs | 6 | 1 757 | 1 425 | 5 232 / 11 313 | 1 265 / 4 426 |
| Échec puis réussite | 1 | 222 | 233 | 60 / 1 661 | 75 / 1 194 |
| **Ensemble** | **11** | **3 288** | **3 117** | **9 026 / 25 105** | **6 595 / 17 375** |

Les 171 appels économisés viennent des six échecs communs, où Bird économise 332 appels. Sur les quatre tâches perdues, il en dépense 150 de plus. L’inférence passe de 1,629629 à 1,350198 USD sur les onze essais, hors hébergement. Sur les quatre tâches perdues, elle augmente de 0,706166 à 0,721215 USD.

La fraction de lignes déjà observées augmente sur **10 des 11 tâches**. La variation médiane par paire est de +6,26 points. Les compteurs historiques couvrent les lignes reconnues dans les sorties du terminal (`source_rows − new_rows`). Ils ne donnent pas la couverture des 596 puis 653 appels au lecteur natif. H139 ajoute des compteurs distincts pour le lecteur et les changements de canal. Une même empreinte peut réapparaître après une modification ou un compactage. Ces chiffres ne permettent ni de compter les appels évitables ni d’attribuer les échecs historiques au compactage.

[Calcul par paire](overlap139.py) · [Reçus](receipts89.json) · [Tirage](schedule.csv)

## Ce que les autres harnais montrent

L’analyse porte sur **165 trajectoires publiques** de Qwen, soit cinq harnais, onze tâches et trois essais. Les [mesures](shapes139.csv) utilisent uniquement des empreintes et des décomptes. L’[extracteur](shapes139.py) vérifie chaque empreinte avant de mesurer les appels d’outils.

| Harnais | Traces | Commandes commençant par grep, rg ou git grep | Avec filtre head ou tail | Outil nommé grep |
|---|---:|---:|---:|---:|
| OpenHands SDK | 33 | 146 | 128 | 0 |
| DeepSeek Harness | 33 | 218 | 190 | 35 |
| Claude Code | 33 | 652 | 557 | 0 |
| Codex | 33 | 242 | 144 | 0 |
| mini-swe-agent | 33 | 147 | 127 | 0 |
| **Total** | **165** | **1 405** | **1 146** | **35** |

Un filtre de longueur est détecté dans 81,6 % des commandes reconnues. C’est une approximation lexicale après retrait des chaînes entre guillemets. Sur 1 405 commandes, 1 258 ont une sortie textuelle associée sans ambiguïté et trois de ces sorties dépassent 12 000 caractères. Les 147 autres restent sans mesure de taille. Le filtre de navigation de H138 accepterait 43 formes de commande, celui de H139 en accepte cinq supplémentaires. On ignore combien de ces commandes auraient déclenché la pagination chez Bird.

Deux implémentations publiques suggèrent des façons de préserver la localisation des résultats.

- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/fs/tool-fs-search/src/grep.ts#L105-L120) passe les motifs et les chemins comme arguments séparés à ripgrep. Le [résultat structuré](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/fs/tool-fs-search/src/grep.ts#L334-L355) associe chemin, numéro et ligne.
- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/63e73d8d4e7512a898eae1ade6e19fb66251e717/openhands-tools/openhands/tools/grep/impl.py#L183-L206) déduplique les chemins résolus avant de les ordonner et signale les listes tronquées.

Ces révisions publiques illustrent les mécanismes. Leur identité avec les binaires utilisés par le classement n’est pas établie. Bird conserve son lecteur et le résultat original de la commande. Quand une ligne de recherche chevauche deux pages, la première peut désormais montrer jusqu’à 256 caractères supplémentaires pour préserver son chemin et son numéro. La page suivante garde son décalage. Aucune commande supplémentaire ne s’exécute.

## Essais locaux sur deux révisions

| Scénario | H138 terminés | H139 terminés | Requêtes H138 | Requêtes H139 |
|---|---:|---:|---:|---:|
| Travail sur dépôt, fichier unique | 1/3 | 3/3 | 41 | 27 |
| Travail sur dépôt, fichiers séparés | 2/3 | 3/3 | 34 | 27 |
| Lecture seule, fichier unique | 1/3 | 3/3 | 40 | 24 |
| Lecture seule, fichiers séparés | 1/3 | 3/3 | 40 | 24 |
| **Total** | **5/12** | **12/12** | **155** | **102** |

Le [simulateur](https://github.com/dubrouarthur/Bird-Harness/blob/66055fb660dad1cf83d36e94d4e1349ce421bc76/tests/test_read_continuity139.py) utilise la session et le lecteur réels, des fichiers temporaires, un reçu Git simulé et un transport déterministe. Chaque ligne du tableau regroupe six, sept puis huit plages de 120 lignes dans une fenêtre de 65 536 jetons. Après le premier passage, le transport redemande le premier extrait dont le repère central a disparu. Le test exige à la fois un arrêt normal et les repères visibles dans le dernier envoi. Il ne valide ni un correctif Git ni une réponse de modèle.

La somme des caractères des champs `content` des messages transmis passe de 4 034 273 à 2 344 550. Elle exclut les autres champs, le coût des jetons et les effets de cache. [Sessions H138](session138.csv) · [Sessions H139](session139.csv)

**Protection contre les régressions.** H139 vérifie la révision, le chemin, les lignes, l’intégrité de l’extrait et la continuité des lectures avant de conserver des pages disjointes. Le passage préventif peut garder jusqu’à quatre anciennes pages en mutualisant l’espace inutilisé. Si elles déclenchent un dépassement, Bird revient au passage préventif précédent avant toute suppression plus sévère. Ce repli protège notamment un fichier distinct lu avant six ou sept plages d’un autre fichier. Les limites du modèle restent inchangées.

| Contrôles locaux ciblés | H138 | H139 |
|---|---:|---:|
| Rappels émis exactement aux tours attendus | 15/23 | 23/23 |
| Rappels manquants | 10 | 0 |
| Rappels injustifiés | 12 | 0 |
| Pagination des recherches | 28/49 | 49/49 |

Le [banc de lecture](views139.py) couvre les changements de fichier, les plages qui rétrécissent, les alias de chemin et les passages entre terminal et lecteur. Il contrôle les tours de rappel selon les règles de Bird. Les scénarios ont été conçus pour les défauts étudiés. [H138](views138.csv) · [H139](views139.csv) · [Pagination](https://github.com/dubrouarthur/Bird-Harness/blob/66055fb660dad1cf83d36e94d4e1349ce421bc76/tests/test_search_pages139.py)

**Validation de la révision** · 4 013 tests réussis et 4 ignorés sur H139. Pour les rapports, 322 tests et 119 sous-tests réussis. Les quatre documents historiques reproduits restent identiques. Les 21 tests de pagination qui échouent sur H138 sont attendus lors de la comparaison.

## Conditions pour une mise en production

H117 reste stable. Le [classement officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard) ne comporte aucun score Bird dans l’index contrôlé. La [vérification](feedback84/check_hub.py) couvre 14 625 essais notés et contrôle les 1 500 résultats du tirage chez les 25 témoins. La moyenne des deux bancs sur Qwen4-35B-A3B-FP8 en effort élevé place Claude Code à 61,86 %, OpenHands SDK à 61,54 % et DeepSeek Harness à 60,09 %. Aucun score synthétique n’entre dans les courbes des verdicts. Les [lots interrompus](audit126.md#interruption-du-fournisseur) restent hors classement et leurs [coûts observés](audit138.md) restent séparés.

La prochaine comparaison indépendante devra garder les vingt tâches du tirage (10,26 % des 195), DeepSWE 1.1 hors Internet avec boucle locale et Terminal-Bench 2.1 en ligne. Les résultats se compareront uniquement sur des premiers essais communs avec verdict. Les répétitions et tout changement de transport resteront distincts.

## Reproduction

Depuis la racine du dépôt, avec les dépendances de test installées. Les calculs suivants utilisent les données locales. L’option facultative `python -B -m random20.shapes139 --refresh` relit les traces publiques et écrit les agrégats sur la sortie standard.

```bash
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
python -B -m random20.overlap139
python -B -m random20.shapes139
python -B -m unittest -q random20.test_shapes139 random20.test_overlap139
python -B bench/campaign/release_check.py
unset PYTHONPATH
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h138" 2fe32e14d6d75e9596ad4a4e52c314dd4f7d233c
git worktree add --detach "$tmp/h139" 66055fb660dad1cf83d36e94d4e1349ce421bc76
d="$PWD/bench/campaign/random20"
cp "$tmp/h139/tests/test_search_pages139.py" "$tmp/"
for version in 138 139
do
  tree="$tmp/h$version"
  PYTHONPATH="$tree" python -B "$tmp/h139/tests/test_read_continuity139.py" > "$tmp/session$version.csv"
  PYTHONPATH="$tree" python -B "$d/views139.py" > "$tmp/views$version.csv"
  diff -u "$d/session$version.csv" "$tmp/session$version.csv"
  diff -u "$d/views$version.csv" "$tmp/views$version.csv"
  (cd "$tree" && python -B -m pytest -q -p no:cacheprovider ../test_search_pages139.py)
done
(cd "$tmp/h139" && python -B -m pytest -q -p no:cacheprovider tests)
git worktree remove "$tmp/h138"
git worktree remove "$tmp/h139"
```

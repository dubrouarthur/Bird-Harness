# Où Bird perd du temps entre deux corrections

[Résultats de Bird et rangs locaux](../../../README.md#each-candidate-vs-stable-h117) · [66 mesures par tâche](phase134.csv) · [33 trajectoires publiques](read134.csv) · [Suite des contrôles](audit133.md)

**21 décembre 2026.** Sur les sept échecs de Bird H119, 1 537 des 1 979 appels se situent entre la première demande d’écriture de fichier et la dernière sauvegarde, soit 77,7 %. Sur ces mêmes tâches, OpenHands et DeepSeek résolvent chacun six cas. La priorité est de comprendre ce qui se répète pendant les modifications. Raccourcir la dernière vérification risque de laisser passer davantage de régressions.

H134 et H135 sont des expériences. Aucune nouvelle note Qwen sur les deux bancs. La dernière vérification de disponibilité de la route Pearl Research a renvoyé HTTP 402 sur les crédits. Aucun achat ni changement de fournisseur. AskBird reste en H117. Bird ne figure pas au classement officiel du [Hub](https://huggingface.co/spaces/harness-hub/harness-leaderboard).

## Les mêmes onze tâches de DeepSWE 1.1

Qwen4-35B-A3B en effort élevé, premiers essais du [tirage fixe](schedule.csv), 11/108 tâches et 11/324 essais. Le rang de Bird H119 sur le taux de résolution est 23ᵉ sur 26 parmi les 25 témoins et Bird. Les cinq témoins ci-dessous illustrent des stratégies différentes. Les conditions d’hébergement, la précision des poids, la mesure du temps et, pour certains résultats historiques, le réseau peuvent différer.

| Harnais | Résolues | Appels modèle | Avant | Pendant | Après | Non attribués |
|---|---:|---:|---:|---:|---:|---:|
| Bird H119 | 4/11 | 3 288 | 746 | 2 244 | 298 | 0 |
| OpenHands SDK | 10/11 | 1 336 | 325 | 896 | 102 | 13 |
| DeepSeek Harness | 9/11 | 1 412 | 265 | 1 027 | 99 | 21 |
| Claude Code | 5/11 | 1 223 | 318 | 779 | 108 | 18 |
| Codex | 6/11 | 1 172 | 254 | 844 | 63 | 11 |
| mini-swe-agent | 5/11 | 999 | 213 | 664 | 122 | 0 |

**Lire les colonnes.** Les trois phases comptent les appels ayant reçu une réponse chez Bird, et les tours avec outil visibles dans les journaux publics chez les témoins. Les tours publics sans correspondance exacte restent non attribués. La première et la dernière action d’écriture sont incluses dans « Pendant ». Un appel peut aussi comprendre des lectures, des calculs et des tests. La mesure ne donne ni la durée consacrée au code ni le nombre de modifications réussies.

Pour Bird, les quatre lanceurs H119 référencés dans les [reçus](receipts89.json) comptent les requêtes à la remise d’une réponse mesurée. Les 3 288 appels correspondent à 3 288 relevés d’usage sur les onze tâches. Les 552 041 jetons de réflexion sont déjà compris dans les sorties. Le premier marqueur est la tentative de `project_write`, y compris quand elle provient de l’éditeur. Le dernier est une écriture sans erreur. Les modifications faites directement par shell ne sont pas toutes repérées. Pour les témoins, [la classification](events121.py) recherche les appels d’édition et certaines commandes d’écriture. Elle peut manquer des scripts ou compter des tentatives infructueuses. Les écarts ne peuvent donc pas être attribués au seul harnais.

### Les tâches que Bird manque

| Harnais | Résolues | Appels modèle | Avant | Pendant | Après | Non attribués |
|---|---:|---:|---:|---:|---:|---:|
| Bird H119 | 0/7 | 1 979 | 243 | 1 537 | 199 | 0 |
| OpenHands SDK | 6/7 | 764 | 151 | 543 | 64 | 6 |
| DeepSeek Harness | 6/7 | 858 | 156 | 622 | 66 | 14 |

Cette sélection est conditionnée aux échecs de Bird. Elle sert au diagnostic. La [liste des exigences manquantes et des 36 régressions](audit126.md) explique pourquoi un commit non vide ou un test vert ne suffit pas. Sur ofetch, la phase centrale de Bird s’étend sur 372 appels. Sur python-statemachine elle atteint 336 appels. Sur Clack, 81 appels tombent encore après la dernière sauvegarde et 26 anciens contrôles échouent. Un diagnostic utile doit localiser les corrections et les tests associés à la même révision.

**Deux explications insuffisantes**

* **Quelques valeurs extrêmes.** Sur 10 des 11 tâches Bird effectue plus d’appels qu’OpenHands. Le rapport médian par tâche est de 2,43. Même en retirant après coup Boa et ofetch, qui concentrent 852 des 1 952 appels d’écart, Bird utilise 2 186 appels contre 1 086. Les résultats publiés conservent les deux tâches.
* **Le regroupement des outils.** Le [code d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/agent/response_dispatch.py#L154-L199) prépare plusieurs actions par réponse. Bird [restreint les groupes mixtes](https://github.com/dubrouarthur/Bird-Harness/blob/afb246f8f5c07801cd3d7697d2a7079b1fe1395e/birds/standalone.py#L1403-L1435). À actions constantes, séparer toutes les actions supplémentaires d’OpenHands ajouterait 182 tours, soit 9,3 % de l’écart. Chez DeepSeek, 255 tours représenteraient 13,6 % de l’écart. Cette identité comptable ne prédit pas comment le modèle s’adapterait. Elle ne motive pas d’exécuter des écritures simultanées sans contrôle.

## H134 réduit le nombre de pages à demander

DeepSeek fixe une [limite de 2 000 lignes](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/fs/tool-fs/src/read.ts#L14-L15) et un [plafond de 50 Kio avec troncature des lignes longues](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/fs/tool-fs/src/read-render.ts#L11-L15). Dans 33 trajectoires publiques vérifiées par empreinte, 124 des 441 lectures présentent plus de 199 lignes numérotées consécutives et complètes. Parmi elles, 108 n’ont pas de limite explicite, 84 s’arrêtent exactement à 8 192 caractères dans le journal et seulement 20 présentent la balise de fermeture. Les 124 lectures forment un minimum visible. Il serait injustifié d’en déduire 124 appels évitables pour Bird.

Le [lecteur H134](https://github.com/dubrouarthur/Bird-Harness/blob/655aa8a2b3a195720f7d6111783172e29d586da6/birds/standalone.py#L582-L609) peut finir une plage de 200 à 383 lignes si elle tient entièrement dans 12 000 caractères numérotés. La place d’une indication de pagination reste disponible dans le compteur de progression. Dans les autres cas il garde l’ancienne pagination et son plafond de 13 600 caractères. Une lecture bornée ne dépasse jamais sa borne. La [projection envoyée au modèle](https://github.com/dubrouarthur/Bird-Harness/blob/655aa8a2b3a195720f7d6111783172e29d586da6/birds/canvas/work_focus.py#L120-L158) reconnaît enfin les pages complètes de 199 lignes. Elle conserve les reçus originaux.

**Défaut décelé avant publication.** Sur un fichier de 360 lignes suivi de six autres lectures, la première variante H134 perdait la ligne 360 après compactage. Le transport programmé redemandait les lignes 350 à 360 une à une. À 357, huit relectures jugées redondantes entraînaient un arrêt pour inactivité. Le [correctif](https://github.com/dubrouarthur/Bird-Harness/blob/655aa8a2b3a195720f7d6111783172e29d586da6/birds/canvas/work_evidence.py#L2106-L2240) conserve, si possible, la portion qui aurait constitué la deuxième page avec une mention explicite des lignes omises. Le stockage reste dans le message d’outil, sous le plafond total de 12 288 caractères. Les groupes restent indivisibles. Un compactage imposé par la fenêtre peut toujours supprimer cette portion.

| Rejeu local | H133 requêtes | H134 requêtes | H133 entrée | H134 entrée |
|---|---:|---:|---:|---:|
| 300 lignes, cible en fin de fichier | 3 | 2 | 11 177 | 6 844 |
| 300 lignes, cible ligne 15 | 2 | 2 | 5 138 | 6 844 |
| 600 lignes, cible en fin de fichier | 5 | 4 | 35 347 | 24 078 |
| 360 lignes, puis cinq autres lectures | 9 | 8 | 69 298 | 70 437 |
| 360 lignes, puis six autres lectures | 10 | 9 | 78 204 | 72 734 |
| **Tous les 17 cas** | **58** | **51** | **289 641** | **261 496** |

[Avant](scan133.csv) · [Après](scan134.csv) · [Transport déterministe](scan134.py) · [Tests de non-régression](https://github.com/dubrouarthur/Bird-Harness/blob/655aa8a2b3a195720f7d6111783172e29d586da6/tests/test_dense_read134.py)

Le lecteur Python est réel et les fichiers sont synthétiques. Le transport programmé suit le pied de page jusqu’à la cible. Dans les deux cas de pression mémoire la réponse Git est simulée et la fenêtre vaut 65 536 jetons. Les autres cas utilisent 1 048 576 jetons. Les requêtes incluent la clôture. Les jetons d’entrée cumulés sont estimés avec le [gabarit de compatibilité Qwen](token_count79.py) hors ligne. Les 17 scénarios ciblent spécifiquement les limites de pagination. Sept économisent une requête et dix restent inchangés. Six diminuent les entrées, quatre les augmentent et sept restent inchangés. Le gain agrégé de 9,7 % ne prédit ni le coût sur le Hub ni le taux de résolution. H135 restitue les mêmes mesures.

## H135 corrige une modification silencieuse de la mauvaise ligne

Sur un fichier contenant un saut de page dans un commentaire et deux lignes identiques, `project_read` affichait la première occurrence à la ligne 3. L’éditeur modifiait la seconde. La lecture utilisait `str.splitlines()`, qui interprète le saut de page comme une nouvelle ligne. [L’éditeur](https://github.com/dubrouarthur/Bird-Harness/blob/655aa8a2b3a195720f7d6111783172e29d586da6/birds/canvas/exactedit.py#L289-L315) compte les sauts LF. L’écriture pouvait donc réussir sur une ligne différente sans erreur remontée.

[H135](https://github.com/dubrouarthur/Bird-Harness/blob/a2de0c9131c4c9e342d2d75fc29486c0da6fa046/birds/standalone.py#L575-L617) utilise les mêmes limites de ligne pour la lecture et l’édition. Les séparateurs atypiques sont affichés sous forme échappée et signalés dans la vue. La lecture complète interne conserve les octets d’origine. Un fichier à retours CR seuls s’affiche comme une seule ligne physique, conformément à l’éditeur.

| Fichiers construits | H117 stable du dépôt, H133 et H134 | H135 |
|---|---:|---:|
| Neuf séparateurs atypiques, fins LF et CRLF | 0/18 | 18/18 |
| Espace ou tabulation, fins LF et CRLF | 4/4 | 4/4 |

[Répéter le test](line135.py) · [Avant](line134.csv) · [Après](line135.csv) · [Tests H135](https://github.com/dubrouarthur/Bird-Harness/blob/a2de0c9131c4c9e342d2d75fc29486c0da6fa046/tests/test_physical_lines135.py)

Les essais H117 utilisent le lecteur autonome de la branche principale au commit `fe33dcf`. Chaque scénario lit un fichier temporaire, utilise le numéro affiché de la première occurrence pour modifier le fichier puis compare tous les octets. Les contrôles sont délibérément difficiles. Les fréquences de ces séparateurs dans les échecs DeepSWE sont inconnues. Rien ne permet d’attribuer un ancien échec à ce défaut. Les suites complètes donnent 3 819 tests réussis pour H134 et 3 842 pour H135, avec quatre tests ignorés dans chaque suite.

## Mesurer la prochaine itération

Le [nouveau relevé](phase_trace134.py) compte les mêmes tours avec outils dans le journal ATIF de Bird. Il sépare lectures, nouvelles pages, demandes d’édition, commandes et erreurs. Il permet de mesurer le coût des relectures entre deux corrections sans exporter commandes, arguments ou contenu. Il marque les traces indisponibles ou sans édition. L’analyse publique et l’observation des commandes shell gardent leurs propres limites. Ne pas déduire d’un appel d’outil qu’une modification est réussie.

Pour le prochain essai, appliquer `phase_trace134.instrument(transport132.instrument(transport132.install(source, counters=True)))` aux deux bras. Les cinq lanceurs historiques H117 et H126 compilent avec et sans transmission des compteurs. Cela ne lance aucun calcul. Vérifier séparément les révisions et la même limite de temps. Comparer H133 et H135 sur les mêmes créneaux, puis à la stable H117. Maintenir DeepSWE hors Internet et Terminal-Bench en ligne. Conserver les incidents à part. Seul le vérificateur indépendant donne la note. [Calendrier gelé des 40 tâches](../random40/README.md).

### Recalcul

Depuis la racine du dépôt principal. Les commandes de mesure sont locales, sauf la relecture des 33 trajectoires publiques. Pour les deux scripts de simulation, utiliser un environnement Python 3.11 ou supérieur avec les dépendances du projet, Jinja2 et tokenizers. Définir `BIRD_TOKENIZER_DIR` sur le répertoire `tokenizer-compat` de [Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/96ea0a8503cae69ab63ba4710bce595e50d2998e/tokenizer-compat). Les empreintes sont contrôlées avant le comptage. Les commits d’expérience doivent être disponibles localement.

```sh
export PYTHONPATH="$PWD/bench:$PWD/bench/campaign"
base="$PYTHONPATH"
python -B -m unittest random20.test_read134
python -B -m random20.phase134
python -B -m random20.phase134 --csv | diff -u bench/campaign/random20/phase134.csv -
python -B -m random20.read134 | diff -u bench/campaign/random20/read134.csv -
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h133" 280c5c63e2ea48079975bfd2fd32dc4c03a80472
git worktree add --detach "$tmp/h134" 655aa8a2b3a195720f7d6111783172e29d586da6
git worktree add --detach "$tmp/h135" a2de0c9131c4c9e342d2d75fc29486c0da6fa046
for v in 133 134 135
do
  export PYTHONPATH="$tmp/h$v:$base"
  python -PB -m random20.scan134 > "$tmp/scan$v.csv"
  python -PB -m random20.line135 > "$tmp/line$v.csv"
  git worktree remove "$tmp/h$v"
done
diff -u bench/campaign/random20/scan133.csv "$tmp/scan133.csv"
diff -u bench/campaign/random20/scan134.csv "$tmp/scan134.csv"
diff -u "$tmp/scan134.csv" "$tmp/scan135.csv"
diff -u "$tmp/line133.csv" "$tmp/line134.csv"
diff -u bench/campaign/random20/line134.csv "$tmp/line134.csv"
diff -u bench/campaign/random20/line135.csv "$tmp/line135.csv"
export PYTHONPATH="$base"
```

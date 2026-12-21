# H145 · Quand un test vert masque une livraison incomplète

[Expérience H145](https://github.com/dubrouarthur/Bird-Harness/tree/ad59eb6375528e74463d9ee01bf866b400bd7329) · [Comparaison et courbes](../../../docs/fr.md) · [Calcul hors ligne](delivery145.py) · [Verdicts](receipts89.json)

**Décision du 21 décembre 2026.** H117 reste stable. H145 corrige des défauts reproduits localement et ne dispose d’aucun verdict Qwen. Aucune nouvelle inférence payante.

## Où Bird perd des tâches

Sur les dix tâches DeepSWE communes, H139 réussit 453/541 nouveaux contrôles contre 435/541 pour H117. Pourtant, le nombre de tâches résolues descend de quatre à trois. Une tâche exige que tous ses contrôles obligatoires réussissent. Sur le créneau 18, par exemple, H139 perd cinq nouveaux contrôles et un contrôle existant. [Détail de la séquence](audit144.md).

Parmi les sept échecs de H139, six comportent une commande de revue Git après la dernière écriture enregistrée, un répertoire de travail propre et au moins une erreur d’assertion du vérificateur. Sur deux de ces six, Bird avait même observé un test direct positif après l’écriture.

| Créneaux DeepSWE H139 en échec | Revue après écriture et répertoire propre | Test direct positif après écriture | Erreur d’assertion signalée |
|---|---|---|---|
| 9 et 18 | Oui | Oui | Oui |
| 7, 10, 14 et 17 | Oui | Non observé | Oui |
| 4 | Non | Non observé | Non signalée |

Ces indicateurs proviennent des compteurs d’actions et des catégories du vérificateur indépendant. Une commande composée peut échapper à la détection. La télémétrie ne permet pas d’attribuer ces échecs aux défauts reproduits ci-dessous. Les contrôles locaux peuvent alerter sur une couverture réduite ou une livraison douteuse. Ils ne peuvent pas certifier que le comportement demandé est complet.

## Ce que montrent les autres harnais

À partir de [720 trajectoires publiques agrégées](study121.md), on retient 396 trajectoires DeepSWE de 12 harnais sur 11 tâches, trois tentatives par couple. Sur les 391 avec édition, 323 comportent une revue et une demande de commit après la dernière édition observée. Parmi elles, 190 réussissent et 133 échouent. Les marqueurs décrivent une action demandée. Ils ne prouvent ni la création du commit ni la qualité de la revue.

| Marqueur observé | Couples tâche et harnais avec succès et échec | Dans les succès | Dans les échecs | Écart en points et intervalle à 95 % |
|---|---:|---:|---:|---:|
| Revue et demande de commit après la dernière édition | 80 | 90,0 % | 75,6 % | +14,4 [+6,5 à +21,3] |
| Parmi les trajectoires avec ces deux actions, revue dans un tour ultérieur au commit demandé | 66 | 37,9 % | 37,1 % | +0,8 [−15,9 à +18,5] |

Chaque couple a le même poids. Les intervalles rééchantillonnent les 11 tâches en conservant les essais ensemble, 4 000 tirages, graine 121. Sur 323 trajectoires, la dernière revue apparaît dans un tour ultérieur dans 134 cas, dans le même tour dans 174 cas et avant la demande dans 15 cas. L’ordre au sein d’un tour est inconnu. L’association observée peut refléter le temps disponible ou la difficulté. Elle ne démontre aucun effet causal. H145 effectue la vérification côté hôte sans imposer de tour de modèle supplémentaire.

### Trois lectures de code

- [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/63e73d8d4e7512a898eae1ade6e19fb66251e717/openhands-sdk/openhands/sdk/git/git_changes.py#L105-L175) compare à une référence précise et inventorie séparément les nouveaux fichiers non suivis avec des noms délimités par un octet nul.
- [DeepSeek Harness, interface Forge expérimentale](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/experimental/client-ui-forge/src/local-diff.ts#L346-L379) distingue plage de commits, arbre de travail et index. [L’inventaire des nouveaux fichiers](https://github.com/deepseek-ai/deepseek-harness/blob/9e7a0955611d0ce6ad198b8b750cbb90ee1d120b/packages/experimental/client-ui-forge/src/local-diff.ts#L583-L607) est distinct.
- [Codex](https://github.com/openai/codex/blob/e22a98b11ee838bdd41c04d6ac397336e9df9f69/codex-rs/git-utils/src/info.rs#L691-L756) combine une comparaison à une révision et un traitement séparé des nouveaux fichiers non ignorés.

Ces révisions illustrent les mécanismes étudiés. On ne sait pas si ces chemins exacts ont servi aux essais du classement. Bird ajoute un contrôle ciblé sur les sources qu’il vient lui-même de créer et que Git ignore.

## Vérifications locales sur H144 et H145

| Cas reproduit | Échecs H144 sur les cas ajoutés | Échecs H145 | Changement |
|---|---:|---:|---|
| Retrait de l’index sans modification du fichier | 6/9 | 0/9 | Une commande réussie qui modifie réellement l’index autorise une nouvelle lecture de l’état Git. Une commande sans effet ou en échec garde la protection contre les répétitions. |
| Dépendance créée par l’éditeur, absente du commit demandé | 1/8 | 0/8 | Le fichier ignoré fonctionne en local. Lors d’une demande de commit global, Bird avertit si le dépôt propre masque une source absente. Il ne force aucun ajout. |
| Sauvegarde sans changement | 6/9 | 0/9 | Éviter le remplacement du fichier préserve la révision et ses tests, sans donner de crédit d’édition. Deux cas portent sur le nouveau format de confirmation. |
| Relance avec portée réduite | 19/19 | 0/19 | Après un échec pytest, conserver le nombre minimal exécuté et les exclusions observées. Reconnaître aussi les alias de filtres Node avec tirets bas. |

Les 45 cas visent les changements introduits. Ils incluent des variantes paramétrées et des contrôles négatifs. Leur taux de réussite ne mesure pas l’efficacité de l’agent sur les tâches du classement. Les sessions locales utilisent un transport de modèle simulé avec des commandes Git, pytest et Node réelles. Suite H145 complète, 4 512 tests réussis et 4 ignorés. Mesure et publication, 517 tests et 151 sous-tests réussis.

**Limites.** Des tests remplacés à effectif égal peuvent échapper au contrôle pytest. Les comptages exigent une synthèse reconnue. Le contrôle Git des fichiers ignorés est limité aux demandes globales reconnues et aux chemins de sources ordinaires créées par l’éditeur, hors caches et répertoires de construction. Il ne parcourt pas tous les fichiers ignorés et ne couvre pas les créations par le shell. Un fichier ignoré peut être volontaire. L’utilisateur garde la décision. La comparaison des réécritures identiques est bornée à 1 000 000 octets sur un fichier lisible.

## Périmètre du score et reproduction

Le [tirage](schedule.csv) couvre 20/195 tâches (10,26 %). DeepSWE 1.1 dispose de la boucle locale et reste hors Internet. Terminal-Bench 2.1 est en ligne. Le créneau 3 reste sans verdict pour H117 et H139. Pour chaque version comparée et chaque témoin, le calcul retient les mêmes 19 premiers essais notés (9,74 % du total). Les répétitions restent séparées. H139 gagne les créneaux 13 et 16 et perd les 2, 8, 11 et 18 face à H117. Le coût comparé ne comprend que l’inférence des essais notés. Les [330 appels de l’interruption H139](audit144.md) restent hors score et comptabilisés séparément.

[Harness Hub v0.1.20](https://huggingface.co/spaces/harness-hub/harness-leaderboard) fournit 14 625 essais notés pour Qwen4-35B-A3B-FP8 en effort élevé, 25 harnais et trois tentatives. Le premier score macro observé sur les 195 tâches est de 61,86 % pour Claude Code. Bird n’a aucun rang officiel. La première place locale d’OpenHands SDK sur les 19 premiers essais partagés ne prédit pas le classement complet.

Depuis la racine de la branche principale, hors ligne avec les données publiées

```sh
export PYTHONPATH=bench:bench/campaign
python -m random20.delivery145
python -m unittest random20.test_delivery145 random20.test_study121
python bench/campaign/release_check.py
```

Sur la branche expérimentale H145, avec Git, pytest et Node 24

```sh
python -m pytest -q tests/test_filter145.py tests/test_git_ignored145.py tests/test_git_review145.py tests/test_same_bytes145.py
```

Avant promotion, il reste à mesurer les gains et les pertes sur les mêmes tâches et à confirmer le résultat sur des tâches indépendantes du diagnostic.

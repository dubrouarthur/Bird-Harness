# Bird 80 · préserver les lectures et la preuve de livraison

[Verdicts réels de Bird 79](progress79.md) · [Analyse de DeepSeek, OpenHands et Qwen Code](competitors80.md) · [Analyse de Pi, Oppi et mini-swe-agent](interface80.md)

**Bird 80 est une branche expérimentale.** Aucun verdict du Hub ou de la campagne 79 ne lui est attribué. [Code et tests](https://github.com/dubrouarthur/Bird-Harness/tree/45cbcb954e0aecdd992dcfb7a190d548f9aa7d2b). Le générateur a reproduit à l’identique les 34 modules Python de l’agent intégré exportés vers le standalone. Le programme qui fournit les outils, l’horloge et les autorisations peut différer selon l’interface.

## Lecture des sources et décisions

Les 25 harnais ont chacun 585 verdicts Qwen4‑35B‑A3B FP8, effort élevé, sur le [panel public v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z). DeepSeek Harness a le meilleur taux brut sur DeepSWE (197/324). Codex a le meilleur sur Terminal-Bench (180/261). **Bird est hors classement sur les 195 tâches**. Le [tableau apparié](progress79.md) montre sa position limitée aux essais comparables.

- Dans Codex 0.162.1, [le routeur consulte les capacités du type d’outil](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/core/src/tools/router.rs#L235-L237). Les appels admis au parallélisme prennent [un verrou partagé et les autres un verrou exclusif](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/core/src/tools/parallel.rs#L205-L216). [La vérification du patch](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/core/src/tools/handlers/apply_patch.rs#L322-L372) rend le motif d’erreur au modèle. Cela donne deux contrôles à garder indépendants dans Bird, la validation de chaque opération puis la conservation du lot et de ses résultats. Grouper les demandes n’autorise aucune écriture concurrente.
- Pi conserve les couples appel-résultat au compactage. Le filtre de Bird protégeait les lectures isolées mais perdait les repères plus anciens dès que deux résultats voisins appartenaient à une demande groupée. La 80 reconnaît seulement les groupes intacts de deux ou trois lectures, avec association ordonnée, sans modification intermédiaire. Les lectures absentes, ambiguës ou mélangées ne donnent aucun nouveau droit.
- L’agent de Qwen Code demande un contrôle du dépôt après le commit. Dans Bird, un plafond de consultations pouvait refuser cette commande tout en la recommandant de nouveau. La 80 maintient le refus et peut fournir une seule confirmation issue de l’hôte si le commit demandé, les fichiers testés, la révision et le statut propre du dépôt concordent.
- Les stratégies de fin d’Oppi et d’OpenHands ont motivé un essai d’avertissement avant l’échéance. Dans un pilote qui fournit explicitement l’échéance monotone de l’hôte, deux rappels au plus peuvent accompagner des requêtes déjà prévues. Ils ne créent ni appel, ni délai, ni commit automatique. Le lanceur de la 79 n’envoie pas cette échéance. L’intégration du lanceur reste à vérifier en situation réelle.

## Mesures appariées, réponses scriptées

| Scénario | Bird 79 | Bird 80 |
|---|---:|---:|
| Repères conservés, 24 fichiers de 49 lignes, lots de trois | 5 | 12 |
| Caractères JSON sur ces 10 requêtes | 259 109 | 312 469 |
| Repères conservés, 18 fichiers de 70 lignes, lots de trois | 5 | 6 |
| Caractères JSON sur ces 8 requêtes | 220 004 | 235 296 |
| Incitations à répéter une commande refusée, six sessions Git | 6 | 0 |
| Statuts admissibles confirmés après le commit | 0/3 | 3/3 |
| Commandes bloquées par la politique | 6 | 6 |
| Appels du modèle simulé, six sessions Git | 95 | 95 |
| Commits locaux effectués | 6 | 6 |

La conservation supplémentaire représente **+20,59 % de caractères JSON** sur le premier cas. Le coût en jetons facturés dépend du contexte et du cache. Sur cinq cas de lecture unitaire, aucun changement des repères, tailles ou nombres de requêtes. Les chiffres Git correspondent à de vrais dépôts temporaires avec pytest. Quatre lectures internes supplémentaires sont nécessaires après commit. Aucun statut propre n’est confirmé sur dépôt modifié ou demande composée.

[Lectures 79](anchors79.csv) · [Lectures 80](anchors80.csv) · [Git 79](receipts79.csv) · [Git 80](receipts80.csv)

Pour reproduire, depuis la racine d’une copie du dépôt de mesure, avec Git et les dépendances de test, changer le chemin de PYTHONPATH pour chaque version. Les deux programmes utilisent uniquement des données fictives.

```sh
export PYTHONPATH=/path/to/candidate
python -B bench/campaign/random20/grouped80.py
python -B bench/campaign/random20/status80.py
```

## Horloge simulée

Les 471 requêtes, commandes et états de fin par version restent identiques après retrait des messages temporaires. Sur dix profils, 13 rappels et 13 contrôles Git additionnels. Les estimations de jetons portent uniquement sur ces profils. Elles ne s’ajoutent pas aux volumes JSON du tableau précédent.

| Profil | Appels | Rappels éphémères à t (s) | Reçus Git ajoutés | Jetons av. | Δ jetons |
| --- | ---: | --- | ---: | ---: | ---: |
| read-20 | 25 | [] | 0 | 54,985 | 0 |
| read-70 | 75 | [7280, 9800] | 2 | 312,722 | 120 |
| read-100 | 105 | [7242, 9792] | 2 | 557,838 | 120 |
| read-185 | 190 | [7224, 9744] | 2 | 1,625,525 | 120 |
| slow | 7 | [7900, 10100] | 2 | 10,613 | 143 |
| red | 7 | [7600, 8300] | 1 | 10,555 | 116 |
| jump | 7 | [9840] | 1 | 10,485 | 59 |
| clean | 7 | [] | 2 | 10,601 | 0 |
| mixed | 29 | [7200, 8640] | 1 | 71,623 | 144 |
| unrequested | 19 | [] | 0 | 27,489 | 0 |
| Ensemble | 471 | 13 | 13 | 2,692,436 | 822 (+0.0305 %) |

## Vérification de l’intégration

Sur la copie finale, 2 755 tests CLI réussis et 4 ignorés, 3 565 tests d’intégration réussis, 28 ignorés et deux avertissements, 9 contrôles de démarrage réussis. Les deux suites comportent des recouvrements. Les séries de 45 parcours de consignes, 12 réparations, 32 décisions sur la base Git et 8 secondes livraisons restent identiques sur les mesures communes. Quatre changements acceptés conservaient une obligation ouverte dans le contrôle de réparation des deux versions.

Une amélioration en simulation justifie une nouvelle mesure à modèle constant. Il reste à établir le taux de résolution, les pertes de tâches précédemment réussies, les appels, le temps et le coût complet en situation réelle.

La commande `python -B controls79.py > panel.csv` depuis ce dossier reconstruit les 1 500 lignes de référence à partir des 50 tableaux publics et contrôle les empreintes des fichiers. Les essais Bird proviennent du relevé de chaque vérificateur.

## Comparaison des premières traces de la 79

Sur la première tentative de `sqlite-utils-safe-import-checkpoints`, la [52](checks52.csv) s’est arrêtée sans correctif livré. La [79](checks79.csv) a transmis 56 407 octets dont le vérificateur indépendant a confirmé l’intégrité. Elle passe 59 des 60 contrôles de correction et les 1 038 contrôles de non-régression. Les deux essais comptent comme des échecs. Sur `adaptive-rejection-sampler`, les résultats vont dans l’autre sens, de 9/9 à 7/9. La [comparaison](progress79.md) reste provisoire.

| Harnais sur sqlite-utils, essai 1 | Appels | Première suite repérée | Verdict |
|---|---:|---:|---|
| Bird 79 | 351 | 147 | Échec |
| Claude Code | 120 | 10 | Réussite |
| OpenHands SDK | 131 | 44 | Réussite |
| mini-swe-agent | 96 | 11 | Réussite |
| DeepSeek Harness | 125 | 27 | Échec |
| Oppi | 85 | 38 | Échec |

[Profils publics](action-profile.csv) et [relevés Bird](checks79.csv). La première suite correspond à une proposition détectée, au numéro de génération pour Bird et au tour d’outil des traces publiques pour les autres. Une commande indirecte peut échapper au filtre. Les données ne permettent pas d’identifier la cause du dernier contrôle manqué. Elles justifient un test indépendant sur la rapidité du premier retour des tests du projet. Les tests cachés restent séparés de l’agent.

La 52 a obtenu 57 verdicts sur 60, pour 20 tâches distinctes, dont 17 entièrement répétées sur 195 (8,72 %). Les 11 tâches DeepSWE fixes ont un taux moyen public de 52,97 % contre 51,99 % sur les 108. Voir [l’analyse de difficulté](../rotation/difficulty.md). Les rangs partiels changent avec les essais disponibles. Les tâches courtes peuvent être surreprésentées au début.

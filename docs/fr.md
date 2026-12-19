![Bird Harness. Exécuter le code en environnement isolé et examiner chaque modification.](banner.svg)

<!-- bird-progress -->
## Terminal-Bench 2.1 · Six tâches en local · #27 → #32

Sur quatre tâches communes avec Qwen4-35B-A3B en effort élevé, Bird passe de 10/12 à 11/12. Le coût augmente de 0.10283 à 0.21588 USD. Deux tâches plus faciles ajoutent 6/6, soit 17/18 au total. Indice local 70/30 de 93,64 à 84,29. Candidat gardé en évaluation. Aucun rang officiel.

[Coûts et méthode](../bench/campaign/six_tasks/README.md) · [CSV 32](../bench/campaign/six_tasks/trials.csv) · [Avertissements de sélection dans pytest, 8/36 → 36/36](../bench/campaign/six_tasks/selection/README.md) · [6 → 12 → 195](../bench/campaign/doubling.md)

![Six tâches en local · Qwen4-35B-A3B](../bench/campaign/six_tasks/progress.svg)

### Terminal-Bench 2.1 · comparaison locale · #26 → #27

Qwen4-35B-A3B · 4 tâches × 3 tentatives par version. 9/12 → 10/12 après correction du vérificateur. Coût total 0.14005 → 0.10283 USD. Aucun rang officiel.

[Coûts et méthode](../bench/campaign/repetitions.md) · [CSV 26](../bench/campaign/three26.csv) · [CSV 27](../bench/campaign/three27.csv) · [Essais longs](../bench/campaign/long-runs.md)

### Vérification de la version livrée · #30 → #31

21/66 → 66/66 sur 22 scénarios avec pytest, unittest et Node.js. Les cas non résolus passés sous silence passent de 30 à 0. Les deux versions acceptent les 21 résultats valides. Le nombre de tests lancés passe de 117 à 96. Les lectures finales portent les appels à la sandbox de 237 à 240. Réponses prédéfinies, sans inférence ni dépense HF supplémentaire.

[Protocole, données et limites](../bench/campaign/scope/README.md)

![Vérification de la version livrée · 21/66 → 66/66](../bench/campaign/scope/scope.svg)

### Livraison des modifications Git · #29 → #30

Bird passe de 8/34 à 34/34 sur des scénarios prédéfinis avec Git et Python réels. Les commits demandés passent de 4/24 à 24/24. Aucune des deux versions ne fait de commit dans les huit cas interdits. Le nombre de tours simulés passe de 236 à 260. Les 66 contrôles précédents restent au vert. Aucun nouvel essai du modèle ni coût HF.

[Scénarios, données et reproduction](../bench/campaign/delivery/README.md)

![Livraison des modifications Git · 8/34 → 34/34](../bench/campaign/delivery/delivery.svg)

### Verdicts sur les tests · #28 → #29

Sur les 66 mêmes contrôles de développement, Bird passe de 56 à 66 décisions correctes. Les 18 ajouts couvrent huit exécutions enregistrées de Jest et Vitest et dix exemples construits. Aucune nouvelle mesure Qwen ni dépense HF.

[Bilans enregistrés, cas et limites](../bench/campaign/guards/runners.md)

![Verdicts sur les tests · 8/18 → 18/18](../bench/campaign/guards/runners.svg)

### Contrôles ciblés · #27 → #28

Le ciblage des lignes passe de 12/30 à 30/30 et les décisions sur les tests de 9/18 à 18/18. Ces cas synthétiques reproduisent deux défauts connus. Aucun nouvel essai de modèle ni coût HF.

[Méthode, données et limites](../bench/campaign/guards/README.md)

![Contrôles ciblés · 21/48 → 48/48](../bench/campaign/guards/comparison.svg)

### Résultats locaux · Qwen4-35B-A3B · #22

![Périmètres fixes · Code #20 8/18 · Office #22 14/24](../bench/campaign/progress.svg)

Le panel de code #21 couvre 34/195 tâches. Un tiret indique une mesure non comparable ou en attente. Le graphique conserve les 18 mêmes tâches de terminal et les 8 mêmes demandes Office, avec respectivement un et trois essais par demande. Les deux références proviennent de séries distinctes. Aucun rang officiel sur Harness Hub.

[Essais, coûts et évolution](../bench/campaign/README.md) · [Code CSV](../bench/campaign/round21.csv) · [Office](../bench/campaign/../quality/round22/README.md)

[Audit du barème documentaire](../bench/campaign/../quality/audit/README.md)

[Itération 26 · retour des lignes modifiées](../bench/campaign/edits/README.md)
<!-- /bird-progress -->

**[English](../README.md) · [Guide du terminal et de VS Code](terminal.md) · [Résultats du pilote](../bench/pilot.md)**
[Résultats en français · code et documents](../bench/resultats.md)

**Bird Harness** est un agent de programmation en ligne de commande. Vous lui confiez une tâche et choisissez les fichiers à partager. Il travaille sur des copies dans un conteneur Docker temporaire, exécute des vérifications et dépose le résultat dans un nouveau dossier. Vous pouvez examiner chaque modification avant de la reprendre dans votre projet.

Si un test échoue, Bird conserve cette information même après le compactage de la conversation. Le succès d’une autre commande, par exemple `pwd`, ne suffit pas à valider ce test. Après une modification, Bird peut identifier les contrôles qui portent sur une ancienne version.

## Installer la commande

Prévoyez [uv](https://docs.astral.sh/uv/), Git et Python 3.11 ou plus récent. Sous Windows, utilisez WSL pour les pièces jointes et la comparaison de fichiers.

```bash
uv tool install git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.2
bird --version
bird --help
```

| Besoin | Commande | Accès nécessaire |
|---|---|---|
| Diagnostiquer la configuration | `bird doctor --json` | Paramètres locaux et Docker |
| Confier une tâche à l’agent | `bird start` | Docker et un fournisseur de modèles |
| Voir les fichiers modifiés | `bird diff bird-output-example` | Fichiers locaux |
| Examiner les lignes modifiées | `bird diff bird-output-example --patch` | Fichiers locaux et Git |
| Vérifier un classeur | `bird check ventes.xlsx --sheet Ventes --charts 1` | Fichier local |

## Préparer une première tâche

Dans VS Code, ouvrez **Terminal → Nouveau terminal** et vérifiez le dossier courant avec `pwd`. Lancez Docker en mode conteneurs Linux. Dans Bash, saisissez à l’invite masquée un jeton Hugging Face autorisé à utiliser les fournisseurs d’inférence. Si `HF_TOKEN` est déjà défini, passez directement au diagnostic après avoir téléchargé l’image.

```bash
docker pull python:3.12-slim
read -rsp 'Jeton Hugging Face > ' HF_TOKEN && export HF_TOKEN
printf '\n'
bird doctor
```

Le diagnostic vérifie la présence d’une clé, l’accès à Docker et la disponibilité locale de l’image. Il ne contacte aucun modèle. Avec `--json`, consultez `checks.credential`, `checks.docker` et `checks.image`. Un résultat positif ne garantit ni les droits d’accès au modèle ni le solde de crédits.

**Les appels au modèle peuvent être facturés.** L’ordinateur hôte envoie au fournisseur la demande, les noms des fichiers joints et les résultats des outils. Ces résultats peuvent contenir le texte des fichiers.

```bash
bird start "Crée un validateur CSV avec la bibliothèque standard de Python. Teste les virgules entre guillemets et les en-têtes manquants avec unittest. Exécute les tests et donne leurs résultats."
```

Avec `bird start` seul, appuyez sur Entrée pour utiliser `Qwen/Qwen4-35B-A3B:pearl-research`, ou saisissez un autre identifiant de modèle. Vous pouvez aussi choisir le modèle avec `--model`. Une demande vide dans l’invite interactive annule le lancement.

## Travailler sur un projet existant

Placez-vous à la racine du projet. Remplacez les chemins de cet exemple par ceux des fichiers que vous souhaitez partager.

```bash
bird start --attach parser.py --attach test_parser.py \
  "Reproduis le problème, corrige le parseur, ajoute un test de régression et relance les tests."
```

Chaque option `--attach` désigne un fichier texte UTF-8. Bird accepte **16 fichiers et 512 Kio au total**. Les chemins doivent être relatifs au dossier courant. Bird ouvre les originaux en lecture seule et conserve l’arborescence dans la sandbox. Une pièce jointe refusée annule tout le transfert avant le lancement de l’agent.

Bird refuse certains noms sensibles, les fichiers cachés, les liens, les fichiers spéciaux et plusieurs motifs de secrets. Ce filtre reste imparfait. Vérifiez le contenu avant de le partager. L’option `--task-file demande.txt` envoie tout le texte du fichier comme consigne.

Les outils fonctionnent dans un conteneur sans réseau externe, sans montage du dossier de travail, avec un utilisateur sans privilèges et 512 Mio de mémoire. À la fin de la tâche, Bird peut exporter jusqu’à **128 fichiers et 8 Mio au total**. Une interruption ou un échec peut empêcher l’export.

## Examiner les changements

Depuis le dossier où vous avez lancé Bird, utilisez le nom exact du dossier d’export affiché.

```bash
bird diff bird-output-example
bird diff bird-output-example --patch
```

Le résumé distingue les fichiers ajoutés, modifiés et identiques. La comparaison porte uniquement sur les fichiers exportés. L’absence d’un fichier n’entraîne aucune suppression. L’option `--patch` utilise Git sur des copies temporaires, sans modifier l’index. Le détail peut contenir du code confidentiel.

| Code de sortie de `bird diff` | Signification |
|---|---|
| `0` | Tous les fichiers comparés sont identiques |
| `1` | Bird a trouvé au moins un ajout ou une modification |
| `2` | Comparaison impossible ou refusée |

Dans l’explorateur de VS Code, faites un clic droit sur l’original, choisissez **Sélectionner pour comparer**, puis faites un clic droit sur la copie exportée et choisissez **Comparer avec la sélection**. Relisez le code avant de l’exécuter.

## Vérifier un document Office sans envoyer le fichier

```bash
bird check ventes.xlsx --sheet Synthèse --sheet Détail --charts 2
bird check présentation.pptx
bird check rapport.docx
```

La commande `bird-check` donne le même résultat. Le contrôle local ouvre les documents jusqu’à 20 Mio et renvoie du JSON. Pour Excel, vous pouvez exiger plusieurs feuilles et un nombre minimal de graphiques natifs contenant des séries. Le code de sortie vaut `0` si le contrôle réussit, `1` s’il échoue et `2` si la demande est invalide.

Il reste à examiner la mise en page, l’exactitude des chiffres et le sens du document. La présence d’une série dans un graphique ne prouve pas qu’elle représente la bonne mesure.

## Qwen4 35B · code et documents

[![Neuf tâches de code, trois essais chacune. Bird réussit dix essais sur vingt-sept.](../bench/qwen.svg)](../bench/qwen.md)

**10 essais de code sur 27 réussis.** Bird réussit deux tâches à chacune des trois tentatives. Les trois premiers harnais du classement global sur ce modèle ont réussi 14, 16 et 18 essais sur cette sélection. La sandbox de Bird diffère de la leur. Le pilote précède les derniers contrôles de pagination et de livraison.

[Comparaison et coûts](../bench/qwen.md) · [Contrôles des documents et méthode de notation](../bench/documents/README.md)

## Résultats du pilote

Sur quatre tâches de Terminal-Bench 2.1, Bird a réussi **une tâche sur quatre avec chacun des trois modèles**, soit trois réussites en douze tentatives. Chaque modèle a eu un essai par tâche avec Bird. Les harnais de référence en avaient trois. Les environnements d’exécution diffèrent aussi. Ce petit échantillon ne permet pas de classer Bird, qui ne figure pas dans la version 0.1.19 du classement officiel.

[![Pilote sur quatre tâches. Bird a obtenu une réussite sur quatre avec Qwen4 35B A3B, GLM-5.3-Flash et Inkling 2 Mini.](../bench/pilot.svg)](../bench/pilot.md)

[Résultats détaillés et coûts](../bench/pilot.md) · [Classement de référence](../bench/ranking.md) · [Protocole](../bench/README.md) · [Méthode et travaux antérieurs](prior-art.md)

[Licence Apache 2.0](../LICENSE)

## Vérifier un livrable avec la version de développement

Depuis les sources de la branche principale, deux commandes permettent de tester la structure des fichiers natifs.

```sh
bird check bilan.pptx --slides 7 --charts 1
bird check rapport.docx --tables 2
```

La première commande attend sept diapositives et au moins un graphique natif avec des données numériques. Une image seule ne suffit pas. La seconde attend deux tableaux natifs avec du texte dans le corps du document. La qualité graphique et l’exactitude du contenu restent à contrôler.

[Résultats Qwen4 et bureautique](../bench/resultats.md) · [Grille PowerPoint et Word](../bench/quality/README.md)

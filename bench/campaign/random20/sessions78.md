# Reconnaître une relecture malgré une commande différente

[Comparaison locale](scores.md) · [Difficulté des tâches](../rotation/difficulty.md) · [Comparaison de huit harnais](sessions76.md) · [CLI 78](https://github.com/dubrouarthur/Bird-Harness/tree/60cb31286cdb507cdf57a3e0d7e76fd0851a2e7d) · [BirdS 78](https://github.com/dubrouarthur/BirdS/tree/2bd419febd5438d34aa486e6dded4bf861bfe5c0)

**Résultat hors ligne.** Une séquence de recherches répétitives qui consommait 123 requêtes simulées en consomme 10 si le modèle ignore le rappel. Elle se termine alors sans correction. Une réponse scriptée qui suit le rappel aboutit à un commit en 12 requêtes. Le gain en résolution avec Qwen reste inconnu.

## Du symptôme à la reproduction

Dans le pilote réel 72, le premier ticket a franchi 1 100 appels fournisseur distincts. Le compteur ne double pas les réservations et les règlements. Les instantanés ATIF permettent de compter les outils terminés pendant que le vérificateur attend la fin de la session.

Sur le préfixe de 1 124 actions du premier essai, 1 003 commandes mentionnaient une lecture de type sed, awk, grep, cat, nl, head ou tail. Parmi ces lectures, 754 avec des lignes exploitables n’apportaient aucune ligne nouvelle selon une première mesure de contenu. Elle normalise les espaces, retire les préfixes de ligne et ignore les lignes de moins de huit caractères. Elle confond parfois des fichiers, des emplacements ou des révisions. Ce comptage exploratoire peut surestimer les répétitions. Les commandes et les résultats du ticket ne sont pas publiés.

La comparaison plus stricte du prototype reconnaît 930 lectures et signale 354 recouvrements sur ce même préfixe, avec des révisions approximées par les actions d’édition, sans rejouer les commandes. Ce signal n’est ni une mesure du temps gagné ni une estimation du nombre de requêtes que Qwen aurait évitées. Une réponse différente de l’agent modifie les tours suivants.

## Ce que change la 78

- Le [détecteur de Qwen Code](https://github.com/QwenLM/qwen-code/blob/v0.25.2/packages/core/src/services/loopDetectionService.ts#L145-L172) traite séparément exploration, répétitions et alternances. Le [détecteur d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L412-L450) tient aussi compte des observations. Sur nos 264 journaux publics, les groupes strictement identiques sont rares.
- Bird compare les numéros et le contenu des lignes quand la provenance est précise. Il traite les plages AWK et les recherches numérotées avec contexte. Un résultat déjà vu n’accorde plus une progression supplémentaire par simple changement de syntaxe.
- Quand les filtres déplacent la numérotation, une deuxième comparaison suit les ensembles de fichiers sur la même révision. Elle conserve les chiffres et les espaces significatifs, limite la taille de l’index et utilise des empreintes. Trois recouvrements dans les douze dernières observations filtrées déclenchent un premier signal. Cette comparaison ne donne jamais de droit supplémentaire.
- Les avertissements désignent l’étape utile selon l’état des modifications et des tests. Aucune commande, correction ou validation Git n’est générée à la place du modèle. La 78 utilise le suivi de progression du mode de validation Git supervisé. Le chat en production n’a pas été basculé sur cette politique.

## Mesures appariées

Les fichiers sont synthétiques. Le premier banc utilise les sorties de vrais processus locaux et un client simulé. Chaque boucle stérile commence par la lecture des 150 lignes. Les scénarios utiles omettent cette première lecture et avancent de ligne en ligne.

| Situation | 77 | 78 | Mesure |
|---|---:|---:|---|
| Alternance de recherches sur des lignes déjà lues | 123 | 10 | Requêtes simulées |
| Plages imbriquées déjà couvertes | 123 | 10 | Requêtes simulées |
| Recherche numérotée glissante | 9/120 | 120/120 | Lectures effectuées |
| Recherche avec contexte glissant | 9/120 | 120/120 | Lectures effectuées |
| AWK glissant | 9/120 | 120/120 | Lectures effectuées |
| Familles de recherches alternées, glissantes | 120/120 | 120/120 | Lectures effectuées |

[Données](replay78.csv) · [Script](replay78.py). Une lecture effectuée ne signifie pas que le modèle l’a comprise. Chaque scénario a été exécuté une fois par version.

Le second banc utilise le vrai processus Bird, un dépôt Git local, les outils et pytest. Le modèle reste simulé. La branche réactive du script attend explicitement le message de relecture, reproduit une assertion en échec, corrige une fonction et rejoue le test. Elle mesure le câblage du rappel. Elle ne prédit pas la probabilité qu’un modèle y obéisse.

| Réaction prévue | Requêtes 77 → 78 | Commit 77 → 78 | État final 78 |
|---|---:|---:|---|
| Ignore le rappel | 123 → 10 | 0 → 0 | Absence de progrès |
| Suit le rappel | 123 → 12 | 0 → 1 | Assertion rouge puis verte, test inchangé et dépôt propre |

[Mesures Git](real78.csv) · [Script](real78.py). Pour reproduire, utiliser le même dossier de scripts pour les deux versions, et pour chacune un processus Python neuf avec le paquet correspondant dans PYTHONPATH. Depuis un répertoire temporaire, exécuter les deux scripts séparément avec Git, les utilitaires POSIX et pytest installés.

## Conditions d’un résultat exploitable

La référence du [Hub v0.1.20](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/2058142a15d32288d112851f443a672ad5816bd3/hlb/data/models.json#L2211-L2306) est Qwen4‑35B‑A3B FP8, révision 7e689cc8, effort élevé, SGLang et [traitement spécifique des appels mal formés](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/2058142a15d32288d112851f443a672ad5816bd3/hlb/data/qwen4_tool_text.py#L1-L11). Le pilote Bird demande le même effort, la fenêtre de 1 048 576 jetons et un maximum de sortie de 393 216 jetons sur Pearl Research. Les 4 096 du test de charge ne constituent pas une limite de génération du benchmark. L’équivalence des serveurs reste à établir.

La limite agent DeepSWE est de 10 800 secondes sur les cas examinés. La vérification s’effectue séparément sur le diff binaire du commit de base à HEAD. Des fichiers locaux modifiés et non commités peuvent donc correspondre à un livrable vide. Le vérificateur exige la réussite des nouveaux comportements et la préservation des anciens. Les incidents d’infrastructure restent séparés.

À la prochaine mesure, garder les versions et fournisseurs figés, comparer les mêmes tentatives, publier les diffs non vides, les verdicts, la stabilité et les coûts. Contrôler que la réduction des reprises stériles ne bloque pas une recherche utile ni une correction après échec. Utiliser les [groupes tournants](../rotation/) pour vérifier la généralisation. Les résultats d’un pilote, d’une version antérieure ou de contrôles simulés ne doivent pas être reportés comme résultat du candidat.

# Bird et les tests de dépôt

[Classement local](scores.md) · [Méthode](method72.md) · [Code de la 72](https://github.com/dubrouarthur/Bird-Harness/tree/de316ec5557bf71aa2219e07d6271bf889f4bc68) · [Code de la 73](https://github.com/dubrouarthur/Bird-Harness/tree/4843e169d41eb330a10e22cd63162a99e767b036)

**Bird reste 26e sur 26 sur les 16 tâches complètes communes aux séries 35 et 52.** Ce rang local appartient à la série 52. Les essais suivants servent à localiser les erreurs et ne confèrent aucun rang à la 72 ou à la 73.

## Coût des échanges avec le modèle

Sur les trois mêmes premiers essais disponibles pour Bird 52 et 57, la 57 fait **6,60 fois** autant d’appels au modèle que la moyenne des cinq références. Le protocole du [pilote 72](experiments.md#série-72--protocole-fixé-avant-inférence) reprend ces trois tâches. Un nombre d’appels bas ne garantit pas une bonne solution. La 52 en fait moins que les références et ne résout aucun des trois tickets.

| Harnais sur Qwen4‑35B‑A3B | Résolus sur 3 | Appels par essai | Temps agent Hub en s | Temps local Bird en s |
|---|---:|---:|---:|---:|
| OpenHands SDK | 3 | 102,7 | 1 470 | — |
| Oppi | 2 | 81,0 | 906 | — |
| mini-swe-agent | 2 | 82,0 | 871 | — |
| DeepSeek Harness | 2 | 94,3 | 1 739 | — |
| Claude Code | 2 | 108,7 | 1 883 | — |
| Bird 52 | 0 | 40,0 | — | 175 |
| Bird 57 | 0 | 618,7 | — | 1 783 |

[Essais appariés](deep-swe-matched.csv) · [Périmètres complets et incidents](deep-swe-scopes.csv) · [Extraction reproductible](deep_swe_usage.py)

Ce sous-ensemble dépend de la disponibilité des verdicts de la 57, qui a aussi eu trois incidents. La comparaison porte sur SQLite, Eicrud et ofetch, tentative 1. Les cinq références ont chacune 324 verdicts DeepSWE sur le Hub v0.1.19. Leur résultat sur trois tentatives n’établit aucun classement général. Les fournisseurs, la mesure du temps et les tarifs diffèrent. Aucune trajectoire ni solution n’est requise pour reproduire cette table. Depuis la racine du dépôt, choisir un dossier de sortie neuf et exécuter la commande suivante.

```sh
PYTHONPATH=bench python -B bench/campaign/random20/deep_swe_usage.py --output comparison
```

## Les contrôles Git mesurent la livraison

Les trois contrôles indépendants sur de petits dépôts de test avec le vrai Qwen réussissent en 67 et 72. [Les mesures brutes](qa-comparison.csv) permettent de suivre les contreparties.

| Contrôles | Réussis | Appels | Durée cumulée | Inférence hors machines |
|---|---:|---:|---:|---:|
| 67 | 3/3 | 47 | 102,5 s | 0,005711 USD |
| 72 | 3/3 | 42 | 140,2 s | 0,005153 USD |

Un passage par tâche. Les cinq appels économisés s’accompagnent de 37,7 secondes supplémentaires. Aucun de ces contrôles n’est une résolution DeepSWE.

## La 73 répare le passage entre l’outil et le vérificateur

Le terminal place un avertissement devant les sorties du projet. Les tests isolés appelaient directement les analyseurs de rapports. Dans une session réelle, certains analyseurs stricts recevaient aussi l’avertissement et rejetaient des rapports complets. La 73 analyse le rapport expurgé derrière l’enveloppe de sécurité. Le modèle reçoit toujours l’avertissement. Un résultat suspect ou incomplet reste non vérifié. Deux lanceurs supplémentaires sont couverts, npm avec Node et pytest avec le chemin du projet.

| Mesure locale à propositions fixées | 72 | 73 |
|---|---:|---:|
| Rapports positifs reconnus dans la boucle, reçus simulés | 0/5 | 5/5 |
| Échecs et collectes incomplètes acceptés à tort | 0/10 | 0/10 |
| Succès reconnus avec les vrais processus Python et Node | 0/2 | 2/2 |
| Échecs acceptés à tort avec ces processus | 0/2 | 0/2 |
| Test proposé après édition et 11 relectures effectivement lancé | 0/1 | 1/1 |

[Mesures des 20 paires](sessions73.csv) · [Contrôles de cohérence](test_sessions73.py) · [Tests de session](https://github.com/dubrouarthur/Bird-Harness/blob/4843e169d41eb330a10e22cd63162a99e767b036/tests/test_runner_boundary.py) · [Processus réels](https://github.com/dubrouarthur/Bird-Harness/blob/4843e169d41eb330a10e22cd63162a99e767b036/tests/test_worker_launchers.py)

La colonne `observed` indique si le contrôle est déclaré satisfait, sauf pour la ligne de relecture où elle indique si le test a démarré. Les cinq rapports simulés couvrent Jest, Vitest, Cargo, npm et pytest. Les quatre processus réels se limitent à npm et pytest. Le modèle est simulé dans les deux exercices. Les noms de tests Go masqués par le filtre de confidentialité empêchent encore la confirmation de certains rapports.

Le [détecteur d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L109-L150) examine l’action et l’observation associée. Bird suit aussi les extraits retirés du contexte après une édition. Une relecture à l’identique peut compter une fois comme récupération, dans la limite de 16 extraits par session. L’ancien contenu ne revient jamais automatiquement dans le contexte. Les lectures qui se recouvrent via `sed` et `tail -n +N` partagent le même suivi de lignes lorsque la position est certaine.

Les 60 scénarios Git conservent leurs décisions, y compris quatre réserves sur des réparations valides. 2 223 tests autonomes réussissent et 3 sont ignorés. Sur la copie d’intégration AskBird, 2 868 réussissent et 27 sont ignorés. Les 34 modules communs concordent. Les branches d’expérience restent distinctes de la version stable et de la production.

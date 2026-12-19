# Vérifier une reprise asynchrone par ses effets

**Après une interruption, deux appels peuvent renvoyer le même accusé de réception et produire des effets différents.** Ce contrôle local compare six stratégies de test cumulatives sur trois petits systèmes métier. Il mesure le pouvoir de détection des tests écrits pour cette expérience. Aucune inférence ni mesure de classement.

| À chaque ligne, le contrôle indiqué s’ajoute aux précédents | Mutants détectés | Taux | Faux positifs |
|---|---:|---:|---:|
| Valeur renvoyée sur le chemin nominal | 1/16 | 6,25 % | 0/6 |
| État et effets à la fin du chemin nominal | 3/16 | 18,75 % | 0/6 |
| Deuxième appel identique, sans interruption | 5/16 | 31,25 % | 0/6 |
| Annulation effective, propagation et réponse de reprise | 7/16 | 43,75 % | 0/6 |
| État observable à la pause, après annulation puis après reprise | 15/16 | 93,75 % | 0/6 |
| Reprise avec un état applicatif neuf, en conservant les données durables | 16/16 | 100 % | 0/6 |

Un mutant est une variante du code contenant un défaut volontaire. Un faux positif signifierait que la stratégie rejette une exécution correcte. Les six témoins correspondent aux trois applications correctes sous deux ordonnancements, dont un avec cession supplémentaire de la main au planificateur. Ils sont corrélés. Les lignes sont calculées sur les mêmes observations. Le script collecte toutes les observations, sans mesurer le temps ou le coût marginal de chaque stratégie.

## Expérience réfutable

Un envoi a déjà atteint le transporteur. Avant que la confirmation revienne, la tâche reçoit une annulation. On attend sa fin puis on reprend la même commande. Pour que le contrat soit satisfait, l’annulation doit être propagée, la reprise doit répondre `accepted` et le journal du transporteur doit contenir exactement une expédition vers l’est.

| Version de l’expéditeur | À l’arrêt | Réponse à la reprise | Envois après reprise ordinaire | Envois après redémarrage simulé |
|---|---|---|---:|---:|
| Témoin | `CancelledError` | `accepted` | 1 | 1 |
| Clé de dédoublonnage enregistrée trop tard | `CancelledError` | `accepted` | 2 | 2 |
| Clé conservée seulement en mémoire | `CancelledError` | `accepted` | 1 | 2 |

La réservation d’un bureau et la publication d’un catalogue éprouvent les états transitoires. Une reprise réussie peut masquer un blocage provisoire qui aurait dû être levé. Le catalogue peut également montrer une édition partielle pendant la suspension et pourtant finir dans l’état attendu.

## Méthode et limites

Deux barrières `asyncio.Event` encadrent l’effet métier. Chaque expérience part d’un état neuf, suspend la coroutine à une seule frontière puis appelle réellement `Task.cancel()`. Le délai de garde sert uniquement à détecter une barrière inaccessible. La reprise utilise une nouvelle coroutine. À froid, on recrée en mémoire l’état applicatif en préservant les enregistrements considérés durables. Aucun processus n’est tué et aucun service externe n’est contacté.

La dernière variante défectueuse, la clé volatile, a été ajoutée pour mettre à l’épreuve les contrôles sur processus chaud. Les 16 défauts sont conçus localement et les stratégies ont été affinées sur ces mêmes cas. Ce taux ne prédit pas la qualité de vérification d’un agent sur un projet inédit. Les écritures concurrentes multiples, la perte de données sur disque et les délais de cohérence d’un service externe restent hors de ce périmètre.

## Proposition pour le harnais

Pour une opération dont le contrat prévoit explicitement une reprise, identifier l’effet observable, la frontière de validation et ce qui doit survivre à l’interruption. Si la tâche et les autorisations le permettent, proposer au développeur un essai isolé avec un double du service et des barrières déterministes. Distinguer dans le rapport ce qui a été observé pour les signaux, les effets intermédiaires, le rejeu et la persistance. Laisser les propriétés non mesurées ouvertes. Aucune relance d’un effet réel, aucune modification des permissions, aucune validation générale déduite d’un seul scénario.

## Reproduction

Dans ce dossier, avec Python standard, exécuter

```sh
python3 -B audit.py
python3 -B -m unittest -v test_audit.py
```

Le [CSV](measurements.csv) comporte 22 lignes. Les colonnes de contrôle valent 1 quand une anomalie est détectée. La dernière colonne précise les états divergents. Huit tests vérifient les contrats, les totaux, la reproductibilité du CSV et l’absence de tâche restante.

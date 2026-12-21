# H148 · Ne plus proposer une commande déjà refusée

Sur les cinq premiers verdicts Terminal-Bench de [H147](https://github.com/dubrouarthur/Bird-Harness/blob/fdef48b461467f5076cf7f4904c069c62dfc1731/docs/fr.md), deux échecs cumulent 69 refus pour absence de progression. Le compteur indique que la commande n'a pas été exécutée. Il ne permet pas de déduire ce que le modèle aurait fait avec une autre liste d'outils.

Une lecture utile pouvait remettre le compteur général d'inactivité à zéro, tout en laissant la console bloquée. H148 retire la commande de la liste présentée au modèle après un refus si elle reste indisponible. Une lecture, une écriture refusée ou un contenu identique ne réactive pas la commande. Une modification effective permet la reprise. La validation finale réservée reste disponible quand elle est recevable. Les autorisations et limites sont inchangées.

Le compactage léger réservait parfois ses deux places de diagnostic à de brèves notifications déjà conservées. Il privilégie désormais les anciens résultats qui seraient effectivement effacés. Les contrôles ouverts identifiés par l'hôte restent prioritaires.

## Rejeu local

Le [simulateur](menu148.py) appelle la CLI dans un répertoire temporaire, sans modèle. Il lit 23 entrées distinctes, tente des commandes facultatives, écrit un fichier et relit le résultat par une dernière commande. Les deux versions réalisent les 23 lectures, exécutent neuf commandes et sauvegardent le fichier.

| Comportement simulé | Échanges H147 | Échanges H148 | Refus H147 | Refus H148 |
|---|---:|---:|---:|---:|
| Suit la liste d'outils | 58 | 36 | 23 | 1 |
| Ignore la liste | 58 | 58 | 23 | 23 |

On peut exécuter le même simulateur avec les deux révisions en utilisant deux extractions Git et le même interpréteur Python.

```sh
PYTHONPATH="$PWD/../H147" python bench/campaign/random20/menu148.py
PYTHONPATH="$PWD" python bench/campaign/random20/menu148.py
```

Le témoin qui ignore la liste n'obtient aucun gain. Ce rejeu montre ce qu'une politique sensible à la liste peut économiser, sans mesurer le comportement de Qwen, la qualité du fichier ou le taux de résolution. Il ne permet pas d'attribuer les échecs de DeepSWE à ce mécanisme. H148 reste expérimental.

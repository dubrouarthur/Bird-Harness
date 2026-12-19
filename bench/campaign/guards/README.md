# Série 28 · Éditions ciblées et résultats de tests

Sur 48 contrôles ciblés, la version 28 évite 18 modifications au mauvais endroit et maintient ouverts 9 contrôles que la version 27 déclarait résolus. Ce petit panel synthétique a été écrit pour reproduire les deux défauts. Plusieurs cas déclinent le même scénario. Il ne mesure ni le taux de réussite sur des projets inédits ni le classement de Bird.

![Décisions correctes aux versions 27 et 28](comparison.svg)

| Décisions correctes | [27](controls27.csv) | [28](controls28.csv) |
|---|---:|---:|
| Remplacer le texte demandé | 12/12 | 12/12 |
| Refuser une autre ligne ou une sélection ambiguë | 0/18 | 18/18 |
| Clore après un bilan positif | 3/3 | 3/3 |
| Laisser ouvert après un échec, un bilan vide ou des tests tous ignorés | 6/15 | 15/15 |
| Total | 21/48 | 48/48 |

## Pourquoi ces vérifications

Pour une chaîne répétée, Bird pouvait remplacer une ligne entière différente de celle demandée. Désormais, si le numéro ne désigne aucune occurrence ou en désigne plusieurs, il refuse le lot sans écrire et demande une cible plus précise. Une chaîne unique conserve la priorité sur un simple indice de ligne. Le remplacement global reste explicite.

Une commande peut sortir avec le code zéro alors que tous les tests sont ignorés ou que le bilan signale un échec. La boucle de projet conserve ce désaccord jusqu’au prochain contrôle. Le lecteur de bilans reconnaît des formats courants de pytest, unittest et Node. Un format personnalisé, une sortie tronquée ou un autre moteur peuvent échapper à la détection. Les autorisations d’exécution restent identiques.

Les 30 éditions combinent trois textes, deux ordres et cinq cibles. Les 18 vérifications combinent trois outils avec six résultats après un échec initial. Le test sérialise chaque état puis exécute une commande sans rapport avant de vérifier ce qui reste ouvert. Chaque ligne compte une fois. Le script compare le fichier obtenu ou l’état du contrôle à l’attendu. Les tests qui lancent de vrais processus et les contrôles d’interface sont distincts de ce tableau.

## Reproduire les deux colonnes

Depuis un clone complet du dépôt avec Python 3.11 ou supérieur et les dépendances installées, exécuter les commandes suivantes sous Bash.

```bash
set -eu
tmp=$(mktemp -d)
for version in 27 28; do
  ref=5933523e80c1addb174253170b4f7cbaa39570e2
  if [ "$version" = 28 ]; then ref=74a87808ac2cd27aff7f5609dd083b004a846297; fi
  mkdir "$tmp/$version"
  git archive "$ref" birds | tar -xf - -C "$tmp/$version"
  PYTHONPATH="$tmp/$version" python -PB bench/campaign/guards/measure.py > "$tmp/$version.csv"
  cmp "$tmp/$version.csv" "bench/campaign/guards/controls$version.csv"
done
python -B bench/campaign/guards/compare.py
```

[Scénarios](measure.py) · [Calcul et graphique](compare.py) · [Derniers essais Qwen4‑35B‑A3B](../repetitions.md)

## Limites de comparaison avec Harness Hub

Aucun appel de modèle, aucun hébergement HF et aucune dépense HF supplémentaire dans cette série. La dernière mesure locale avec Qwen reste celle de la version 27, soit 10 réussites sur 12 tentatives couvrant quatre tâches. Aucun résultat de modèle n’est attribué à la version 28.

Le [protocole communautaire allégé](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/community_light.json) du 18 décembre 2026 prévoit 87 tâches Terminal-Bench 2.1 et 50 DeepSWE, une fois sur chacune de trois configurations, soit 411 essais. Il exclut Qwen. L’accès à l’évaluation complète exige de rejoindre le premier groupe statistique de cette présélection. Son coût indicatif de 35 USD dépasse le budget de la campagne. L’évaluation complète comprend notamment 195 tâches répétées trois fois pour Qwen, soit 585 trajectoires avec ce modèle. La [procédure financée par le déposant](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community_eval.py#L30) exige une réserve disponible de 3 000 USD pour la phase complète. Ce seuil ne prédit pas la facture. Aucun classement officiel n’a été obtenu.

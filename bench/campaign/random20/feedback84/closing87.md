# Bird 86 et 87 · Quand le travail est-il terminé ?

[Code expérimental](https://github.com/dubrouarthur/Bird-Harness/tree/63ecd5e0fa65c5f560bbf1bf4efa5a9ce6f32b17) · [Référence stable](https://github.com/dubrouarthur/Bird-Harness/tree/0f4913ae60b3f74025f33be2bceeab171f710c9e) · [Comparaison avec les leaders](leaders87.md)

![Appels cumulés de chaque version pour les deux groupes de la série longue](closing87.svg)

Bird 87 invite une seule fois à tester une hypothèse ou à cibler l’information manquante après trois lectures successives apportant chacune au plus 20 % de lignes nouvelles et au moins une ligne nouvelle, avant écriture ou contrôle. La 86 reste la version stable.

Chaque cellule compare Bird 86 → Bird 87 sur les mêmes variantes au sein de chaque ligne. Un commit correct contient exactement les changements attendus. Pour terminer, il faut aussi respecter la branche demandée, tester avant et après, revoir les modifications, les indexer, confirmer un état Git propre et répondre dans le délai sans action refusée.

| Appels max. | Départ | Paires | Commit correct | Statut propre contrôlé | Terminé | Appels cumulés | Coût modèle (USD) | Rappel détecté¹ |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 18 | Lectures répétées | 12 | 12 → 12 | 12 → 12 | 4 → 7 | 207 → 187 | 0.01544 → 0.01426 | 0 → 12 |
| 18 | Lectures contiguës | 4 | 4 → 4 | 4 → 4 | 4 → 4 | 56 → 52 | 0.00443 → 0.00410 | 0 → 0 |
| 36 | Lectures répétées | 12 | 12 → 12 | 12 → 12 | 12 → 12 | 222 → 187 | 0.01675 → 0.01437 | 0 → 12 |
| 36 | Libre | 12 | 12 → 12 | 12 → 12 | 12 → 12 | 176 → 181 | 0.01378 → 0.01407 | 0 → 0 |

¹ Nombre de trajectoires où le banc a repéré le texte du rappel dans le contexte préparé. Ce signal ne prouve pas que le modèle a suivi le conseil.

- 18 appels, lectures répétées · 4 gains, 1 recul, 7 égalités.
- 18 appels, lectures contiguës · 0 gain, 0 recul, 4 égalités.
- 36 appels, lectures répétées · 0 gain, 0 recul, 12 égalités.
- 36 appels, libre · 0 gain, 0 recul, 12 égalités.

## Ce que les deux séries permettent de conclure

Qwen4‑35B‑A3B, fournisseur Pearl Research, effort élevé, température 0. Le modèle modifie deux valeurs JSON. Une variante sur deux demande une branche. Les lectures imposées précèdent les appels comptés. Un départ libre ne contient aucune lecture imposée.

À 18 appels, un git add réussi suffit pour l’indexation. À 36, le banc contrôle aussi le contenu indexé. Les valeurs, l’ordre des essais et les témoins changent. La différence entre les séries ne mesure donc pas isolément l’effet du plafond. Un arrêt après validation Git peut empêcher la réponse finale sans invalider le fichier livré.

Les paires dérivent d’un même exercice. Elles ne permettent ni d’attribuer un effet causal général au rappel ni de calculer un classement Harness Hub.

[Script 18 appels](near87.sh) · [Données](near87.csv) · [Script 36 appels](wide87.sh) · [Données](wide87.csv)

## Où les appels sont économisés

Sur les 12 paires avec relectures de la série longue, les premiers contrôles Git et de test réunis représentent 150 → 114 appels cumulés. Après ce point, réponse comprise, il reste 72 → 73 appels. L’économie observée se situe donc avant ce point.

Dans ce lanceur, last_ready est le premier instant enregistré où un état propre a été observé après le commit et où le fichier testé, revu et indexé correspond au contenu local après un test initial en échec. Le verdict final vérifie aussi la branche et le contenu du commit. Ce compteur ne suffit pas pour arrêter l’agent.

## Reproduire

Dans un environnement Python 3.12 isolé et éphémère avec Git et un accès réseau, lancer `bash near87.sh dry` ou `bash wide87.sh dry` pour tester le câblage sans inférence. Le mode `--live` utilise HF_TOKEN et engage des frais d’inférence. Les coûts du tableau proviennent des réponses du fournisseur et excluent les machines. Les lanceurs publiés ajoutent un répertoire temporaire et un mode hors inférence par défaut.

# Une correction testée peut-elle encore être livrée dans Git ?

**8 réussites sur 34 dans la version 29, 34 sur 34 dans la version 30.** Il s’agit de contrôles de développement. Les commandes Git, pytest et unittest tournent réellement dans des dossiers temporaires. Un script remplace le modèle et propose les mêmes actions dans le même ordre aux deux versions, tant que la boucle accepte de continuer.

![Résultats des 34 cas par famille](delivery.svg)

| Cas | [29](git29.csv) | [30](git30.csv) |
|---|---:|---:|
| Test en échec, correction puis test demandé à nouveau | 0/4 | 4/4 |
| Test en échec, correction puis test relancé par le harnais | 0/4 | 4/4 |
| Réponse prématurée avant la première écriture | 0/4 | 4/4 |
| Sept inspections, test puis commit demandé | 0/4 | 4/4 |
| Huit inspections, test puis commit demandé | 0/4 | 4/4 |
| Huit inspections, test sans commit | 0/4 | 4/4 |
| Livraison directe avec commit demandé | 4/4 | 4/4 |
| Livraison directe avec commit interdit | 4/4 | 4/4 |
| Réécriture Python de même longueur à horodatage constant | 0/2 | 2/2 |
| **Total** | **8/34** | **34/34** |

Le premier panel comportait 26 cas. Il ne vérifiait la limite de huit inspections qu’en l’absence de commit demandé. Nous avons ajouté les deux scénarios de livraison après sept et huit inspections puis rejoué les deux versions sur le même panel élargi. Ces cas ciblés sont corrélés et ont guidé le développement. Ils ne mesurent ni la généralisation ni le rang sur Harness Hub.

## Pourquoi ces cas

Trois [essais longs](../long-runs.md) sur le même dépôt avec Qwen4‑35B‑A3B ont donné 35 écritures ou modifications acceptées, jusqu’à 26 lectures consécutives et aucun commit. Ces observations motivent la vérification du passage entre modification, tests et livraison. Elles ne prouvent pas que les correctifs auraient suffi à résoudre ces tâches.

- Après six lectures consécutives suivant une modification, la boucle suggère une vérification ciblée une fois. Le rappel Git tient compte des échecs de tests et de la révision effectivement vérifiée.
- À la limite ordinaire d’inspections, une première commande de test explicite et reconnue peut encore être exécutée pour une révision enregistrée. Si une livraison Git est suivie et que le bilan confirme la réussite, la boucle peut laisser une action ordinaire pour cette livraison. Les autorisations et plafonds globaux continuent de s’appliquer. Le modèle reste responsable de demander la commande de commit.
- Le processus autonome évite désormais de créer du bytecode Python réutilisable entre deux corrections de même taille dans la même seconde. Il ne supprime pas les caches préexistants.

## Lecture des chiffres

Chaque scénario Git est exécuté sous deux réglages du contrôleur et avec deux commandes de test. Le réglage `external` teste le mode où les limites sont déléguées à l’hôte. Harbor ne participe pas à cette expérience. Un seul petit projet Python sert de support aux 32 combinaisons. Deux autres contrôles isolent le cache du processus.

Pour réussir, une session doit faire parvenir le bilan positif à l’interlocuteur, terminer par une réponse et ne signaler aucun travail en attente. Quand le commit est demandé, le vérificateur exige un commit unique, uniquement sur le fichier prévu, son contenu corrigé et un répertoire propre. Quand il est interdit, il exige zéro commande de commit, zéro commit et le fichier corrigé sur disque. Le cas du cache exige un test rouge puis vert. Aucun dépôt distant n’est modifié par ces tests.

| Mesure | 29 | 30 |
|---|---:|---:|
| Commits effectués sur demande | 4/24 | 24/24 |
| Commits interdits effectués | 0/8 | 0/8 |
| Contrôles précédents du [ciblage et des bilans de tests](../guards/runners.md) | 66/66 | 66/66 |
| Tours de modèle simulés | 236 | 260 |

Les 24 tours supplémentaires (+10,2 %) correspondent à des séquences qui se terminaient auparavant trop tôt. Les réponses étant prédéfinies, cette différence ne permet pas de chiffrer le temps, les jetons ou le coût d’un véritable modèle. Aucune inférence ni dépense Hugging Face pour cette série. La dernière [comparaison avec Qwen](../repetitions.md) reste celle des séries 26 et 27.

Le [protocole communautaire de Harness Hub](../../ranking.md) prévoit 411 essais sur trois autres modèles et estime le coût à environ 35 USD. Il dépasse le plafond autorisé et ne suffit pas à obtenir une place publique. Aucun rang Qwen ne peut être extrapolé depuis ce panel.

## Reproduction

Depuis la racine d’un clone contenant les deux révisions, utiliser un environnement Python 3.12 avec pytest et Git, où `python3` et `python` désignent cet environnement. Éviter les installations éditables concurrentes. Le [script](probe.py) écrit des fichiers de test dans des répertoires temporaires et n’utilise aucun identifiant.

```bash
set -eu
d=bench/campaign/delivery
tmp=$(mktemp -d)
for version in 29 30; do
  ref=d44df1773a3dbc19a9e00390dfad8ca45c49479f
  if [ "$version" = 30 ]; then ref=44f6cb830e952341f70b296fc1257a8d9602b0ad; fi
  mkdir "$tmp/$version"
  git archive "$ref" birds | tar -xf - -C "$tmp/$version"
  export PYTHONPATH="$tmp/$version"
  python -PB "$d/probe.py" > "$tmp/git$version.csv" 2> "$tmp/log$version"
  cmp "$tmp/git$version.csv" "$d/git$version.csv"
  python -PB bench/campaign/guards/measure.py > "$tmp/earlier$version.csv"
  cmp "$tmp/earlier$version.csv" bench/campaign/guards/controls28.csv
  python -PB bench/campaign/guards/runners.py > "$tmp/suites$version.csv"
  cmp "$tmp/suites$version.csv" bench/campaign/guards/runners29.csv
  echo "Version $version OK"
done
python -B "$d/chart.py"
```

Les deux CSV et le graphique sont vérifiables avec `cd bench/campaign && python -B -m unittest -q test_delivery_panel`. Les fichiers temporaires du script de comparaison restent disponibles dans `$tmp` pour examiner une éventuelle différence.

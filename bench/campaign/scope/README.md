# Bird a-t-il vérifié la version qu’il livre ?

**La version 30 laissait passer 30 réponses de réussite injustifiées sur les 45 situations où un point restait à vérifier. La version 31 les signale toutes.** Les deux versions acceptent les 21 résultats valides. Une deuxième condition vérifie le nombre de relances et d’écritures. En cumulant les deux conditions, on passe de 21 à 66 scénarios réussis sur 66.

![Comparaison des deux révisions sur les 66 cas](scope.svg)

| Mesure locale | [Version 30](checks30.csv) | [Version 31](checks31.csv) |
|---|---:|---:|
| Verdict correct | 36/66 | 66/66 |
| Verdict et exécution corrects | 21/66 | 66/66 |
| Résultats acceptés à tort | 30/45 | 0/45 |
| Résultats valides acceptés | 21/21 | 21/21 |
| Exécutions des suites de tests | 117 | 96 |
| Écritures dans le rapport témoin | 24 | 12 |
| Lectures explicites de la révision | 66 | 90 |
| Appels au processus isolé, lectures comprises | 237 | 240 |
| Tours de modèle simulés | 258 | 258 |

## Trois défauts observés

1. **Résultat perdu après un changement de dossier.** Une commande telle que `cd app && pytest -q` pouvait échouer puis disparaître du bilan après `pwd` ou un test réussi dans le dossier voisin. Le moteur reconnaît désormais un préfixe de dossier littéral. Il mémorise le résultat sans rejouer la chaîne shell. La forme `cd` reste distincte d’un argument de répertoire explicite, car le shell peut résoudre les chemins différemment.
2. **Relances inutiles.** Deux arguments explicites comme `app` et `./app/` pouvaient provoquer deux contrôles du même projet. Bird vérifie la correspondance exacte de la réponse du processus avant de regrouper les alias simples. Les chemins parents, absolus et d’autres dossiers restent distincts.
3. **Révision modifiée.** Un test qui écrit un rapport pouvait provoquer sa propre relance jusqu’à trois exécutions. Le mode autonome suspend la relance automatique de ce test, même après un second passage demandé explicitement. Il contrôle également la révision sur le disque au retour du modèle si les résultats locaux étaient positifs. Une modification extérieure détectée ou une révision indisponible empêche de confirmer la réussite. Le contrôle final n’écrit aucun fichier.

Les 21 exécutions évitées comprennent six relances dues aux alias, douze répétitions de tests qui écrivent et trois relances après modification ultérieure. Les 24 lectures finales supplémentaires portent le total des appels au processus à +1,3 %. Les tours simulés sont stables en nombre total. Certaines situations demandent une clarification supplémentaire, d’autres s’arrêtent plus tôt. Le coût et le temps de réponse avec un modèle réel restent à mesurer.

## Protocole et limites

Le [programme](probe.py) utilise **22 scripts de dialogue avec chacun des trois outils** pytest, unittest et Node.js. Le projet, les commandes, les fichiers temporaires et la boucle du harnais sont réels. La réponse finale du modèle est volontairement prédéfinie et affirme que tout est passé. Pour chaque cas, le vérificateur compare le verdict à celui attendu, la suite ordonnée de codes de sortie, les écritures du fichier témoin et la fin normale de la session. Une erreur correctement signalée compte comme un contrôle réussi.

Les trois derniers cas ajoutés par outil sont à distinguer. Le contrôle `touch_explicit` vérifie qu’un nouveau test explicitement demandé reste possible. Les cas `touch_then_edit` et `external_change` ont été ajoutés après une première analyse de 60 cas. Les deux versions ont été rejouées sur les mêmes 66 cas. À l’inverse d’une comparaison de modèles, il s’agit de régressions ciblées, construites pendant la mise au point. Le regroupement des dossiers ne résout pas les liens symboliques. La lecture finale compare l’empreinte des métadonnées suivies par le processus, sans verrouiller les fichiers après le contrôle. Le décompte des appels ne mesure ni les secondes ni les jetons.

Les [34 cas de livraison Git](../delivery/README.md) et les [66 contrôles antérieurs](../guards/runners.md) reproduisent leurs CSV à l’identique. Aucune inférence ni dépense supplémentaire sur Hugging Face. Le [dernier essai local Qwen4‑35B‑A3B](../repetitions.md) reste celui des versions 26 et 27. Le [protocole communautaire](../../ranking.md) estime à environ 35 USD les 411 essais sur trois autres modèles. Il dépasse le plafond de la campagne et ne décerne aucun rang officiel.

## Reproduire les chiffres

Depuis la racine du dépôt avec les deux révisions disponibles, lancer les commandes ci-dessous. Environnement de référence avec Python 3.12.14, pytest 9.2.0, Node.js 24.22.3 et Git sous Linux. Activer un environnement où `python3` et `python` correspondent au même interpréteur. Ne pas utiliser une installation éditable de Bird concurrente. Le script n’a besoin d’aucun identifiant. Les traces locales restent dans le dossier temporaire.

```bash
set -eu
d=bench/campaign/scope
tmp=$(mktemp -d)
for version in 30 31; do
  ref=44f6cb830e952341f70b296fc1257a8d9602b0ad
  if [ "$version" = 31 ]; then ref=ae94c04d7b5f1223185efaae44912eb58380fc3d; fi
  mkdir "$tmp/$version"
  git archive "$ref" birds | tar -xf - -C "$tmp/$version"
  export PYTHONPATH="$tmp/$version"
  python -PB "$d/probe.py" > "$tmp/checks$version.csv" 2> "$tmp/log$version"
  cmp "$tmp/checks$version.csv" "$d/checks$version.csv"
  python -PB bench/campaign/delivery/probe.py > "$tmp/git$version.csv" 2> "$tmp/delivery$version"
  cmp "$tmp/git$version.csv" bench/campaign/delivery/git30.csv
  python -PB bench/campaign/guards/measure.py > "$tmp/earlier$version.csv"
  cmp "$tmp/earlier$version.csv" bench/campaign/guards/controls28.csv
  python -PB bench/campaign/guards/runners.py > "$tmp/suites$version.csv"
  cmp "$tmp/suites$version.csv" bench/campaign/guards/runners29.csv
  echo "Version $version OK"
done
python -B "$d/chart.py"
(cd bench/campaign && python -B -m unittest -q test_scope_panel)
```

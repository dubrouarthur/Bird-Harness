# Série 29 · Distinguer une suite réussie d’une suite ignorée

Sur le même ensemble de 18 vérifications, la version 28 prend 8 bonnes décisions et la version 29 en prend 18. Chacune conserve aussi 48/48 sur les [cas de la série 28](README.md). Le panel commun élargi passe donc de 56/66 à 66/66. Il cible des erreurs connues. Il ne permet pas d’estimer le taux de réussite sur des projets de code inédits.

![Verdicts sur les bilans enregistrés et les exemples construits](runners.svg)

| Cas | [28](runners28.csv) | [29](runners29.csv) |
|---|---:|---:|
| Bilans observés de Jest et Vitest | 6/8 | 8/8 |
| Échecs masqués par le code de sortie et variantes JS construites | 0/6 | 6/6 |
| Bilans Cargo simulés | 2/4 | 4/4 |
| Total des nouveaux cas | 8/18 | 18/18 |

## Ce qui a changé

Jest peut déclarer une suite réussie et préciser sur la ligne suivante que le seul test est ignoré et qu’un autre est prévu. Bird examine les tests eux-mêmes. Il maintient aussi le contrôle ouvert quand le bilan indique un échec malgré un processus terminé avec succès. Une suite mixte avec des tests réellement réussis et aucun échec reste acceptée. Pour Cargo, un dernier bloc de tests ignorés ne doit pas annuler une réussite dans un autre binaire.

La règle ne déclenche aucune commande et ne modifie aucune autorisation. Elle reconnaît certains formats dans les 8 192 derniers caractères. Des sorties personnalisées ou tronquées restent difficiles à classifier. Un bilan positif ne constitue pas une preuve de couverture fonctionnelle.

## Source et protocole

Huit exécutions locales dans un répertoire temporaire, avec Node 24.22.3, Jest 30.2.0 et Vitest 3.2.4. Chaque outil a exécuté quatre fois le même fichier de test, dont le contenu a été remplacé entre les essais. Les commandes étaient `jest --runInBand probe.test.js` et `vitest run --globals --fileParallelism=false probe.test.js`. Les deux ont renvoyé 0 pour les cas ignoré, réussi et mixte, et 1 pour l’échec.

| Cas | Contenu de probe.test.js |
|---|---|
| Ignoré | `test.skip("ignored",()=>{});test.todo("later");` |
| Échec | `test("regression",()=>expect(1).toBe(2));test("check",()=>{});` |
| Réussi | `test("check",()=>{});` |
| Mixte | `test.skip("ignored",()=>{});test("check",()=>{});` |

Les [deux lignes de bilan par essai](js-footers.json) sont rejouées sur les deux versions après un premier échec de la même commande. Pour les deux cas de sortie masquée, seul le code de retour est remplacé par zéro. Quatre autres bilans JavaScript et quatre bilans Cargo sont construits. Chaque ligne compte une fois. Le scénario vérifie si le contrôle reste ouvert après sérialisation de l’état. Le calcul exige les mêmes commandes, cas, codes de sortie et verdicts attendus.

## Reproduire les chiffres

Avec le dépôt complet et un environnement Python 3.11 ou supérieur contenant ses dépendances, lancer sous Bash à la racine du dépôt.

```bash
set -eu
d=bench/campaign/guards
tmp=$(mktemp -d)
for version in 28 29; do
  ref=74a87808ac2cd27aff7f5609dd083b004a846297
  if [ "$version" = 29 ]; then ref=d44df1773a3dbc19a9e00390dfad8ca45c49479f; fi
  mkdir "$tmp/$version"
  git archive "$ref" birds | tar -xf - -C "$tmp/$version"
  PYTHONPATH="$tmp/$version" python -PB "$d/runners.py" > "$tmp/$version.csv"
  cmp "$tmp/$version.csv" "$d/runners$version.csv"
  PYTHONPATH="$tmp/$version" python -PB "$d/measure.py" > "$tmp/earlier$version.csv"
  cmp "$tmp/earlier$version.csv" "$d/controls28.csv"
done
python -B "$d/chart29.py"
```

[Protocole des nouveaux cas](runners.py) · [Calcul du graphe](chart29.py) · [Mesures précédentes de Qwen4‑35B‑A3B](../repetitions.md)

Aucune inférence ni dépense HF supplémentaire dans cette série. Les scénarios de l’adaptateur web sont comptés séparément dans le dépôt de l’application. Les derniers résultats locaux du modèle restent ceux de la version 27 avec 10 réussites sur 12 tentatives couvrant quatre tâches. Aucun rang officiel. Les [contraintes de l’évaluation communautaire](README.md#limites-de-comparaison-avec-harness-hub) restent inchangées.

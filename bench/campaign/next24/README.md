# Itération 34 — admissibilité des 12 ajouts DeepSWE 1.1

**12 tâches présentes dans la sélection complète de 108.** Les [résultats des 25 harnais sur les 24 tâches](comparison.md) donnent les cibles de qualité, de coût et de durée. Le contrôle de métadonnées décrit ici ne produit aucune note. Le contrôle porte sur les métadonnées publiques. Il ne valide ni le démarrage des images, ni les couches du registre, ni le fonctionnement des vérificateurs.

La sélection provient des lignes `first_panel_size=24` et `benchmark=deep-swe` du [plan antérieur](../doubling.csv). Le script vérifie le [manifeste Harness Hub épinglé](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/benchmarks.json) et la [révision DeepSWE](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks). Aucune entrée exclue ou retirée. On compte quatre tâches Go, quatre TypeScript, trois Python et une Rust. JavaScript est absent de ce sous-ensemble.

Les manifestes des 12 images ont été relus par empreinte après consultation de leur étiquette. Les empreintes des arbres de vérification viennent du répertoire parent, sans ouvrir les arbres de tests. Les identifiants complets, bases, recettes, temps et ressources se trouvent dans [inventory.json](inventory.json). Les 429 temporaires du registre ont été résolus avec attente et nouvelle lecture.

| Tâche | Image compressée (Mo) | SHA-256 du manifeste, début | Arbre de vérification, début |
|---|---:|---|---|
| tomlkit-toml-table-converters † | 838.1 | `0785d2c9caa6` | `35f9897d1841` |
| mobly-grouped-test-barriers † | 757.5 | `e7f48723e4bf` | `ccaa539a034e` |
| koota-deferred-mutation-buffer | 882.0 | `8d481c02e44d` | `250bf25528c9` |
| anko-typed-variable-bindings | 785.9 | `4fb704fd8dff` | `c535c050e638` |
| true-myth-iterable-collection-combinators | 867.4 | `7bdf0b71ad1b` | `aa5a2a26f4da` |
| anko-default-function-arguments | 769.4 | `31c8dce39317` | `d8a6a75b2e1f` |
| fd-deterministic-multi-key-sorting | 1013.3 | `31c4201bbe4b` | `b32b1847f0bc` |
| kea-atomic-signal-selectors | 818.8 | `2a3e673e71b0` | `97dd191c7e42` |
| opa-rego-rule-profiling | 2092.6 | `997efc73fe63` | `8f45ed48142c` |
| adaptix-name-mapping-aliases | 788.2 | `528654670f3c` | `b76023e088cb` |
| valibot-recursive-schema-composition | 982.5 | `a52ea332702e` | `e9237e7b94de` |
| scriggo-method-declarations | 787.0 | `9f1218d6e40f` | `7ae254451e7e` |

† Tomlkit et Mobly ont [déjà servi au développement](../README.md). Conserver le total préenregistré et isoler ces deux cas dans le bilan. L’absence de marque ne prouve pas qu’une tâche est inédite.

## Coût et faisabilité

Avec **72 essais** et les volumes des 25 harnais publics aux prix observés de Pearl, le [calcul avec cache](pricing/method.md) donne entre **2,88 et 6,02 USD** d’inférence. La médiane est de 3,99 USD. Chaque profil dépasse ainsi l’enveloppe locale de 1,30 USD utilisée pour la série précédente. Le volume de Bird dépendra de ses propres trajectoires. Cette simulation ne constitue ni une facture ni une décision de dépense.

Le [calendrier préalable](schedule.csv) conserve les 24 noms et alterne les deux bancs. Toutes les tâches reçoivent une première tentative avant la deuxième, puis la troisième. Le premier banc alterne selon le passage. Le suivi sépare toute tentative manquante d’une tentative notée en échec. Aucun essai de la version précédente ne sera réutilisé comme une nouvelle mesure.

## Conditions d’un futur essai

- Les 12 fiches prescrivent chacune 10 800 s d’agent, 300 s de collecte et 1 800 s de vérification. La construction de chaque environnement est prévue pour 1 800 s avant le multiplicateur de préparation de 3 du [worker](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/worker.py). Les 36 trajectoires prévues pour ces seuls ajouts correspondent à 108 heures-agent **au plafond**. Ce plafond ne prédit ni le temps réel ni le coût.
- Prévoir deux environnements séparés hors réseau, chacun à 2 CPU, 8 192 Mo de mémoire et 20 480 Mo de stockage. La collecte transfère uniquement la différence binaire entre la base et HEAD sauvegardée dans `model.patch`. Des changements non commités seraient perdus.
- Les couches annoncées totalisent 11 382 724 261 octets comprimés, dont 3 124 047 967 octets après déduplication. L’environnement de cette mesure n’avait qu’environ 100 Mio libres. Il ne peut pas accueillir un cache neuf. Ces tailles ne couvrent ni la décompression ni les systèmes de fichiers de travail.
- Avant notation, réserver un environnement adapté, figer le candidat, les outils, le modèle, la route, l’effort, les limites, le comptage et les répétitions. Vérifier les bases vierges avec un correctif vide en isolation. Garder les incidents techniques séparés et publier les tentatives manquantes. Ne lancer aucune trajectoire sans une borne de dépense acceptable.
- Ces ajouts compléteraient le panel local à 24 tâches. À trois répétitions, cela donnerait 72 trajectoires par réglage. Le classement complet en requiert 585, réparties entre 87 tâches Terminal-Bench et 108 DeepSWE avec moyenne à poids égaux entre les deux bancs. Un tel panel ne permet aucune attribution de rang.

## Refaire le contrôle

Python 3.11 ou plus récent, bibliothèque standard. Depuis ce dossier, le contrôle du fichier existant se fait hors ligne avec la première commande. La deuxième vérifie la sélection locale et les 72 créneaux. La troisième relit les métadonnées publiques. Aucun identifiant personnel, lancement d’image, téléchargement de couche ou appel de modèle.

```sh
printf '%s  inventory.json\n' f2fc2d94911c96da79db811953345737e5e982b543e6006afb6603f05d913df1 | sha256sum --check
python -B schedule.py
python -B inventory.py --check
```

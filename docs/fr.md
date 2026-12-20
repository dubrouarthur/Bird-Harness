![Bird Harness. Exécuter le code en environnement isolé et examiner chaque modification.](banner.svg)

**Bird Harness** modifie et teste une copie de votre code dans Docker. Examinez les changements avant de les appliquer. [English](../README.md) · [Terminal et VS Code](terminal.md) · [Résultats](../bench/campaign/random20/scores.md)

[Installer Bird 0.1.7](../install.sh) sur Linux, macOS ou WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

Essayez `bird demo` hors ligne, sans Docker ni clé. Si nécessaire, lancez `export PATH="$HOME/.local/bin:$PATH"`. Pour discuter, démarrez Docker puis tapez `bird`. L’inférence peut être facturée. [Premiers pas](#installer-la-commande)

Pour une demande sur plusieurs lignes, tapez `/paste`, puis `/send` pour envoyer ou `/cancel` pour annuler. Pour [reprendre un travail](terminal.md#reopen-an-export), lancez `bird resume`, choisissez un export et vérifiez les fichiers avant d’envoyer une nouvelle demande.

<!-- bird-progress -->
## Bird 86 → 87 · Essais appariés · Qwen4-35B-A3B

**10/195 tâches observées (5,13 %) · 3/195 complètes (1,54 %) · 16/585 essais par version.** Comparaison locale provisoire, hors classement officiel.

Le panel prévu compte 20 tâches et 3 essais par tâche. Les vérificateurs ont rendu 16/60 paires de verdicts, dont 3/20 tâches avec trois essais.

| Banc | Tâches | Bird 86 · score · rang | Bird 87 · score · rang | Meilleur score public ici |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/87 | 80,0 % · =1/26 | 40,0 % · =14/26 | 80,0 % |
| DeepSWE 1.1 | 5/108 | 0,0 % · =23/26 | 0,0 % · =23/26 | 80,0 % |
| Macro | 10/195 | 40,0 % · =10/26 | 20,0 % · =25/26 | 73,3 % |

Chaque version affronte 25 harnais publics sur les mêmes essais. = indique un ex æquo. 10 → 6 réussites. 1094 → 1388 appels. Fournisseur différent. Poids égal par tâche dans chaque banc.

[Résultats, ex æquo et coûts](../bench/campaign/random20/paired88.md) · [Audit du code](../bench/campaign/random20/competitors88.md)

<details><summary>Graphique des essais appariés</summary>

![Scores par banc](../bench/campaign/random20/paired88.svg)

</details>

### Essais exploratoires

Essais notés uniquement. Échantillons différents, sans classement. La 90 teste une option de branche hors ligne. La référence reprend les mêmes essais, si disponibles.

| Version | Banc | Réussites | Appels | Bird 86 sur essais communs | Appels 86 |
|---|---|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/3 | 138 | 3/3 | 67 |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 0/2 | 660 | — | — |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 0/2 | 390 | 0/2 | 267 |

## Bird 85 → 86 · Tests internes

**Bird 86 réussit 72/72 cas contre 64/72 pour la 85, avec moins d’appels au modèle (−17 %).** Un essai par version et par cas synthétique avec Qwen4‑35B‑A3B en effort élevé.

![Bird 85 → Bird 86. Cas vérifiés 64/72 → 72/72. Cas vérifiés sans opération refusée 64/72 → 70/72. Appels au modèle 276 → 229.](../bench/campaign/random20/feedback84/comparison86-fr.svg)

Le décompte strict exclut les 2 cas réussis par Bird 86 après un refus du banc de test. Les tests portent sur la recherche de valeurs, la modification de JSON et la correction de code Python. Bird 86 n’a pas de score sur Harness Hub.

[Méthode et coûts](../bench/campaign/random20/feedback84/) · [36 premiers cas](../bench/campaign/random20/feedback84/lookup86.csv) · [36 cas suivants](../bench/campaign/random20/feedback84/stress86.csv)

<details><summary>Voir Bird 82 à 86 et les gains par tâche</summary>

![Tests internes distincts. Bird 82–84 · 24/36 → 26/36 → 28/36. Bird 85–86 · 64/72 → 72/72.](../bench/campaign/random20/feedback84/versions-fr.svg)

Sur les huit réussites supplémentaires, sept viennent de la recherche et une de la modification de JSON.

</details>

### Bird 87 expérimentale · Git

[Bird 86 → 87](../bench/campaign/random20/feedback84/closing87.md) · **24/24 → 24/24** parcours terminés en 36 appels maximum. Après des lectures répétées, les appels passent de 222 à 187. En départ libre, de 176 à 181. Un exercice synthétique, 24 variantes. [Comparaison avec les leaders](../bench/campaign/random20/feedback84/leaders87.md). Aucun rang sur le Hub.

## Bird 79 · Comparaison locale avec Harness Hub

Bird 79 réussit **3/10** essais et se classe **24/26** face à 25 harnais publics sur les mêmes essais. Seuls 10 essais sur 60 ont été notés. Aucun rang officiel.

<details><summary>Résultats par banc et classement local</summary>

| Banc | Verdicts | Bird 79 | Rang local | Tâches avec 3 verdicts |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/27 | 3/5 | 4/26 · 9 ex æquo | 0/87 |
| DeepSWE 1.1 | 5/33 | 0/5 | 25/26 · 2 ex æquo | 0/108 |

[10/60 essais notés](../bench/campaign/random20/sessions81.md) · Rang local moyen des deux bancs 24/26. Sur 10 essais communs, Bird 52 en réussit 3 et Bird 79 en réussit 3. Appels modèle 567 → 1847. 3 incidents exclus. Aucun rang officiel.

| Rang local | Harnais · essais communs | Score | Appels |
|---:|---|---:|---:|
| 1 | codex, openhands-sdk | 80% | 737–818 |
| 3 | goose, openclaw, qwen-code, reasonix | 70% | 665–778 |
| 24 | **Bird 79**, zcode | 30% | 975–1847 |

Dix premières tentatives, cinq par banc. Fourchette des appels par groupe d’ex æquo. Fournisseur différent pour Bird. Couverture de 10/195 tâches (5,13 %) et 10/585 essais (1,71 %).

</details>

[Résultats précédents](../bench/resultats.md)
<!-- /bird-progress -->

## Installer la commande

Prévoyez Python 3.11 ou plus récent sous Linux, macOS ou WSL. Pour essayer la démo sans installer de commande permanente, utilisez `uvx`.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@27b7e29db9c559f7388fc834a0404be6231fe048 bird demo
```

La démo compare une correction Python et repère un graphique manquant dans un classeur. Elle crée ses propres exemples et les supprime à la fin.

## Corriger un fichier en deux échanges

Démarrez Docker en mode conteneurs Linux. Dans le dossier du projet, ouvrez un terminal et tapez `bird`. Si l’image Python manque, Bird vous demande l’autorisation de la télécharger. Si aucune clé n’est configurée, saisissez à l’invite masquée un [jeton Hugging Face](https://huggingface.co/settings/tokens) autorisé à utiliser les fournisseurs d’inférence. Il sert uniquement pour la session.

**Les appels au modèle peuvent être facturés.** Le fournisseur reçoit les demandes, les noms des fichiers joints et les résultats des outils. Ces résultats peuvent contenir du code ou des données privées. Vérifiez vos fichiers avant de les joindre.

Si votre fichier `app.py` contient une fonction d’addition défectueuse, saisissez ces lignes une par une dans Bird. Attendez la réponse après chaque demande.

```text
/add app.py
/files
Corrige add(12, 30) pour que le résultat soit 42. Lance un test.
/diff --patch
Accepte aussi les nombres écrits sous forme de chaînes. Teste les deux cas.
/diff --patch
/quit
```

Les deux demandes utilisent la même sandbox. Chaque export crée un dossier `bird-output-*`. La commande `/diff --patch` compare le dernier export à vos fichiers de travail. Bird laisse les originaux intacts.

| Commande dans le terminal | Utilité |
|---|---|
| `bird setup` | Préparer Docker à l’avance |
| `bird doctor --sandbox` | Tester la copie des fichiers, Python et l’export sans appeler le modèle |
| `bird -a app.py "Ajoute des tests et exécute-les"` | Faire une seule demande et quitter |
| `bird diff bird-output-example --patch` | Examiner un export après la session en remplaçant le nom du dossier par celui affiché |

Avant la première demande, utilisez `/model` pour voir le modèle par défaut, `Qwen/Qwen4-35B-A3B:pearl-research`, ou `/model organisation/modèle:fournisseur` pour en changer. Utilisez `/clear` pour retirer toutes les pièces jointes. En cours de session, `/diff` résume les changements. Entrée sur une ligne vide termine la session.

Les outils fonctionnent sans réseau externe. Bird accepte **16 fichiers UTF-8, 512 Kio au total** et exporte jusqu’à **128 fichiers, 8 Mio au total** par réponse. Le conteneur dure au maximum 30 minutes. Une interruption peut empêcher l’export. [Limites et dépannage](terminal.md#runtime-boundaries)

## Vérifier un document Office en local

```bash
bird check ventes.xlsx --sheet Synthèse --sheet Détail --charts 2
bird check bilan.pptx --slides 7 --charts 1
bird check rapport.docx --tables 2
```

Le contrôle ouvre le fichier enregistré, jusqu’à 20 Mio, et renvoie du JSON sans envoi au fournisseur. Ces exemples vérifient deux feuilles et au moins deux graphiques natifs, exactement sept diapositives avec au moins un graphique natif, ou encore deux tableaux minimum dans le corps du document. La mise en page, les calculs et le sens des données restent à vérifier.

[Résultats Qwen4 et bureautique](../bench/resultats.md) · [Grille PowerPoint et Word](../bench/quality/README.md)

[Anciens pilotes](../bench/qwen.md) · [Trois modèles](../bench/pilot.md) · [Protocole](../bench/README.md) · [Travaux antérieurs](prior-art.md)

[Licence Apache 2.0](../LICENSE)

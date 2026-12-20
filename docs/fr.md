![Bird Harness. Exécuter le code en environnement isolé et examiner chaque modification.](banner.svg)

**Bird Harness** modifie et teste une copie de votre code dans Docker. Examinez les changements avant de les appliquer. [English](../README.md) · [Terminal et VS Code](terminal.md) · [Résultats](../bench/campaign/random20/scores.md)

[Installer Bird](../install.sh) sur Linux, macOS ou WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

Essayez `bird demo` hors ligne, sans Docker ni clé. Si nécessaire, lancez `export PATH="$HOME/.local/bin:$PATH"`. Pour discuter, démarrez Docker puis tapez `bird`. L’inférence peut être facturée. [Premiers pas](#installer-la-commande)

Pour une demande sur plusieurs lignes, tapez `/paste`, puis `/send` pour envoyer ou `/cancel` pour annuler. Pour [reprendre un travail](terminal.md#reopen-an-export), lancez `bird resume`, choisissez un export et vérifiez les fichiers avant d’envoyer une nouvelle demande.

<!-- bird-progress -->
## Qwen4‑35B‑A3B · Classement et résultats

### Bird 79 · résultats partiels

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

### [Bird 85 → 86 · diagnostics appariés](../bench/campaign/random20/feedback84/)

![Cas vérifiés par version sur trois séries distinctes](../bench/campaign/random20/feedback84/trend-fr.svg)

| Série | Bird | Vérifiés | Vérifiés sans refus | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|
| [Nouveaux cas](../bench/campaign/random20/feedback84/lookup86.csv) | 85 | 33/36 | 33/36 | 131 | 0.00971 |
| [Nouveaux cas](../bench/campaign/random20/feedback84/lookup86.csv) | 86 | 36/36 | 34/36 | 118 | 0.00823 |
| [Leurres et modifications](../bench/campaign/random20/feedback84/stress86.csv) | 85 | 31/36 | 31/36 | 145 | 0.01091 |
| [Leurres et modifications](../bench/campaign/random20/feedback84/stress86.csv) | 86 | 36/36 | 36/36 | 111 | 0.00852 |

Tests synthétiques avec Qwen4‑35B‑A3B élevé. Trois gabarits, un essai par cas. Aucun rang officiel pour la 86. Aucun déploiement.

### [Bird 82 → 84 · contrôles internes](../bench/campaign/random20/feedback84/)

| Bird | Vérifiés / 36 | Lecture | JSON | Python | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| 82 | 24/36 | 0/12 | 12/12 | 12/12 | 214 | 0.01701 |
| 83 | 26/36 | 3/12 | 11/12 | 12/12 | 170 | 0.01311 |
| 84 | 28/36 | 4/12 | 12/12 | 12/12 | 154 | 0.01273 |

Qwen4‑35B‑A3B élevé. Trois familles synthétiques, un essai par cas. Aucun score Hub ni déploiement en production.

[Bird 84 → 85 · tâches Git isolées](../bench/campaign/random20/feedback84/git85.csv) · Commits corrects 12/12 → 12/12 · Terminés en 18 appels maximum 10/12 → 10/12 · Appels 194 → 179. Test synthétique distinct.

### Bird 52 · évaluation aléatoire

| Banc | Tirage | Tâches couvertes | Essais notés | Bird | Rang | Meilleur sur le tirage |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 9/87 · 10,34 % | 8/87 · 9,20 % | 26/27 | 11/26 · 42,31 % | Bornes 17–19/26 | Cline, goose · 66,67 % |
| DeepSWE 1.1 | 11/108 · 10,19 % | 9/108 · 8,33 % | 31/33 | 0/31 · 0,00 % | Place fixée · 26/26 | DeepSeek Harness · 72,73 % |
| **Ensemble** | 20/195 · 10,26 % | 17/195 · 8,72 % | 57/60 | — | Place fixée · 26/26 | goose · 65,15 % |

Les bornes indiquent les places possibles si tous les essais manquants réussissent ou échouent. Elles ne prédisent aucun rang. Chaque référence a trois essais par tâche.

Trois verdicts, échecs compris, rendent une tâche comparable. Un score final exige 60 verdicts. Chaque banc pèse 50 % du score final. Série close à 57/60 verdicts. [Incidents techniques](../bench/campaign/random20/incidents52.csv) · 20 reprises, 3 verdicts manquants après interruption du contrôleur. Aucune nouvelle tentative prévue. Les coûts d’inférence restent incomplets. Aucun classement par coût ou score combiné.

[Comparaison](../bench/campaign/random20/scores.md) · [Audit Git et variantes](../bench/campaign/random20/experiments.md) · [Tirage figé](../bench/campaign/random20/) · [Tirage élargi](../bench/campaign/random40/) · [Essais Bird 52](../bench/campaign/random20/trials52.csv) · Mesures indépendantes sur Hugging Face. Aucun rang officiel.

**Bird 35 → 52 à essais identiques**

| Banc | Réussis | Gagnés | Perdus | Inférence par réussite en USD |
|---|---:|---:|---:|---:|
| Terminal-Bench | 12/25 → 10/25 | 3 | 5 | 0,0595 → 0,0630 |
| DeepSWE | 1/31 → 0/31 | 0 | 1 | 2,1281 → — |

Même tâche et même numéro d’essai, avec deux verdicts. Le coût inclut les échecs et exclut l’hébergement et les incidents. Un tiret indique zéro réussite ou une facture en attente.

Sur les 16 tâches avec trois verdicts par version, la moyenne des deux bancs de Bird 35 à 52 passe de 28,04 % · 26/26 à 19,05 % · 26/26. Meilleure référence sur ces tâches · DeepSeek Harness 67,99 %. Seul ce diagnostic écarte les tâches incomplètes.

[Trois réussites sur trois](../bench/campaign/random20/scores.md#regularite) · Bird 35 → 52 · 14,29 % → 7,14 %. Le score moyen varie de -8,99 points, avec un intervalle à 95 % de -20,90 à +2,38 points.

[Difficulté DeepSWE](../bench/campaign/rotation/difficulty.md) · Bird 52 obtient 0/31, avec deux incidents. Les 25 harnais du Hub obtiennent 52,97 % sur ces 11 tâches et 51,99 % sur les 108. [Huit harnais, 264 journaux publics](../bench/campaign/random20/sessions76.md) · [Hors ligne, 77 → 78](../bench/campaign/random20/sessions78.md) · 123 → 10 requêtes simulées sur une boucle de recherche. [Hors ligne, 78 → 79](../bench/campaign/random20/sessions79.md) · 27,26 % de jetons d’entrée estimés en moins sur 12 parcours scriptés. Aucun nouveau score Qwen.

[Expériences 72 et 73](../bench/campaign/random20/sessions73.md) · Qwen réussit les trois contrôles Git synthétiques en 42 appels. En simulation, Bird 73 reconnaît 5/5 bilans positifs, contre 0/5 auparavant. Le classement reste inchangé.

[Même poids par tâche](../bench/campaign/random20/method72.md) · Terminal 40,74 % sur 9 tâches, DeepSWE 0 % sur 11. Macro descriptive 20,37 % avec essais manquants. Bird 52 obtient 19,05 % sur les 16 tâches complètes communes. Aucun rang officiel. Le prototype 72 est évalué séparément.

[Hors ligne · 70 → 71](../bench/campaign/random20/idle-review.md) · Cinq rappels ciblés en simulation. [Tests Git fixes](../bench/campaign/random20/controls71.csv) · 32/32 décisions de branche inchangées. [69 → 70](../bench/campaign/random20/read-index.md) · 7,20 % de jetons d’entrée en moins sur 444 envois comparés localement. Aucun nouveau verdict Qwen.

[Vérification · 67 → 68 → 69](../bench/campaign/random20/verification.md) · Sur 12 corrections partielles simulées, les affirmations sans réserve passent de 8 à 4 puis 4. Les trois versions livrent encore 8/12 corrections partielles. Aucun nouveau score Qwen.

[Livraison DeepSWE](../bench/campaign/random20/delivery-comparison.md) · Sur neuf tâches complètes, Bird 52 réussit 0/27 essais (26/26), DeepSeek Harness 20/27. Comparaison locale.

[Pilotes Qwen hors tirage](../bench/campaign/random20/pilot-comparison.md) · Bird 52 et 57 réussissent chacun 0/3 essais DeepSWE comparables. L’inférence passe de 0,0365 à 0,6676 USD. Trois autres essais de la 57 sont restés sans verdict.

[Contrôles Git avec Qwen · 58 → 67](../bench/campaign/random20/pilot-comparison.md) · 3/3 → 3/3, 52 → 47 appels sur trois tâches synthétiques. [Tests hors ligne et limites](../bench/campaign/random20/experiments.md). Les quatre essais DeepSWE interrompus des versions 58 et 67 restent sans verdict.

### Pilote de développement · mêmes tâches pour les deux versions

| Bird | Part du terminal | Part du total | Réussis | Score | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| 0.1.3 | 8/87 · 9,20 % | 8/195 · 4,10 % | 17/24 | 70,8 % | 714 | 0,31140 |
| 0.1.4 | 8/87 · 9,20 % | 8/195 · 4,10 % | 18/24 | 75,0 % | 557 | 0,28008 |

Seuls les montants confirmés sont affichés. Réserves sur les requêtes à l’échéance · 0.1.3 · 0,17 USD, 0.1.4 · 0,17 USD. Classements de coût suspendus.

[Détails et positions](../bench/campaign/round35/expanded.md) · Trois essais par tâche. Le pilote et le tirage aléatoire sont distincts.

### Évolution sur trois tâches communes

![Scores et positions](../bench/campaign/trends/score-fr.svg)

Neuf essais locaux par point. La sélection reprend les trois tâches communes aux séries représentées. L’indice 70/30 utilise les mêmes 25 références publiques. Les limites de sortie ont changé en série 34. Les indices manquants restent vides.

[Toutes les itérations](../bench/campaign/trends/history.md) · [Données](../bench/campaign/trends/fixed_score.csv) · [Résultats Office](../bench/campaign/trends/README.md) · [Comparaison Harness Hub](../bench/campaign/twelve/leaderboard.md)

<details><summary>Pilote sur quatre tâches et anciens classements</summary>

**Stable → Bird 35 · 8/12 → 10/12.** Quatre tâches × trois essais par version. 421 → 264 appels, 0,2011 → 0,1305 USD au total par version. [Pilote et positions](../bench/campaign/round35/report.md).

| Pilote local · 4 tâches | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 25,0 % | =24/26 | 75,0 % | =4/26 | 100,0 % · Copilot CLI, ZCode, mini-swe-agent |
| USD simulés/essai | 0,00512 | 25/26 | 0,00326 | 18/26 | 0,00163 · pi |
| USD simulés/réussite | 0,00768 | 26/26 | 0,00391 | 17/26 | 0,00177 · pi |
| Indice simulé 70/30 | 56,19 | 26/26 | 73,29 | 15/26 | 94,17 · pi |
| Appels/essai | 35,1 | 26/26 | 22,0 | 25/26 | 8,9 · Crush |
| Secondes/essai | 219,0 | 10/26 | 143,0 | 2/26 | 142,7 · oppi |

Chaque version de Bird est comparée séparément à 25 résultats publics. = indique une égalité. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel de Bird.**

[9 exports Office](../bench/campaign/round35/office/README.md) · [16 défauts de reprise simulés](../bench/campaign/round35/concurrency/README.md) · [Expériences Git et nouvelles tentatives](../bench/campaign/round35/followup.md). Évaluations distinctes.

**Bird 33 → 34 · 23/27 → 22/27** sur 9 tâches communes au terminal, 694 → 1190 appels. Contrôles locaux sur dépôts 0/8. Candidat écarté. [Résultats, positions et exclusions](../bench/campaign/round34/report.md).

**Bird 33 · 24/36 en local (66,7 %).** Copilot CLI, mini-swe-agent obtiennent chacun 29/36 sur les mêmes 12 tâches Terminal-Bench sous Harbor. Bird totalise 5 réussites de moins. Facture locale de **0,02161 USD par essai**.

| 12 tâches de terminal | Bird 33 · local | Position¹ | Meilleure des 25 références · Harbor |
|---|---:|---:|---|
| Résolution | **24/36** | =14/26 | 29/36 · Copilot CLI, mini-swe-agent |
| Trois réussites sur trois | **50,0 %** | =11/26 | 75,0 % · Copilot CLI |
| Global 70/30² | **71,09** | 13/26 | 88,58 · Copilot CLI |
| USD par essai² | **0,00623** | 8/26 | 0,00273 · Mistral Vibe |
| USD par réussite² | **0,00934** | 7/26 | 0,00546 · Mistral Vibe |
| Appels par essai | **31,2** | 26/26 | 12,1 · Mistral Vibe |
| Secondes par essai³ | **274,0** | 1/26 | 328,2 · Copilot CLI |

¹ Position indicative de Bird parmi 25 résultats publics sur les mêmes tâches. = signale une égalité exacte. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel pour Bird.**

² [Simulation aux tarifs du classement](../bench/campaign/next24/comparison.md) sur les volumes de Bird. L’indice 70/30 est normalisé sur ces 26 observations. ³ Les machines et le chronométrage diffèrent. Aucun avantage de vitesse démontré.

[Quelle cible pour passer devant ?](../bench/campaign/round34/frontier.md) Avec le coût simulé de Bird 33, il faudrait 32/36 sur ce panel. Avec 30/36, viser moins de 0,00504 USD par essai. [21 scénarios Git synthétiques](../bench/campaign/round34/delivery/README.md) vérifient le correcteur séparément.

[Expérience 35 · trouver les tests manquants](../bench/campaign/round35/contrast/README.md) Deux entrées distinguent trois paires de correctifs sur des cas synthétiques. Aucun score modèle.

<details><summary>Classement complet Harness Hub · 195 tâches</summary>

| Harness Hub · 195 tâches | Bird | Meilleure valeur observée | Harnais |
|---|---|---:|---|
| Résolution | Non classé | 61,86 % | Claude Code |
| Global 70/30 | Non classé | 93,08 | mini-swe-agent |
| Coût par essai | Non mesuré | 0,01945 USD | pi |

Effort élevé · 585 essais par harnais · 18 ex æquo dans le premier groupe de résolution · 0.1.19.

</details>

| Bird · essais locaux | Réussis | Total USD | Secondes/essai |
|---|---:|---:|---:|
| 32 · six communes | 17/18 | 0,23658 | 191,5 |
| 33 · six communes | 15/18 | 0,20111 | 151,7 |
| 33 · six ajouts | 9/18 | 0,57675 | 396,3 |
| **33 · douze tâches** | 24/36 | 0,77786 | 274,0 |

**Panel élargi à 24 tâches.** OpenHands SDK obtient le meilleur total observé sur cette sélection Terminal-Bench et DeepSWE avec 56/72. Bird n’a pas encore de résultat comparable sur 72 essais.

La CLI 0.1.6 signale les régressions après modification et limite l’identité Git temporaire aux commits demandés dans les dépôts isolés. La série 35 évalue la 0.1.4. La 0.1.6 reste sans classement.

[25 harnais et scores par tâche](../bench/campaign/twelve/leaderboard.md) · [Courbes par benchmark](../bench/campaign/trends/README.md) · [24 tâches et 25 harnais](../bench/campaign/next24/comparison.md) · [Itération 34](../bench/campaign/diagnostics34/README.md) · [Coûts et méthode](../bench/campaign/twelve/README.md) · [36 essais](../bench/campaign/twelve/trials.csv) · [Correction Git](../bench/campaign/git-review/README.md) · [Historique et bureautique](../bench/campaign/README.md)


</details>
<!-- /bird-progress -->

## Installer la commande

Prévoyez Python 3.11 ou plus récent sous Linux, macOS ou WSL. Pour essayer la démo sans installer de commande permanente, utilisez `uvx`.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.6 bird demo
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

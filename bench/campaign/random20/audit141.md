# Pourquoi une réponse terminée peut échouer au contrôle indépendant

21 décembre 2026 · [Résultats actualisés](../../../docs/fr.md) · [Comparaison par tâche](coverage116.md#premiers-essais-par-tâche) · [Reçus](receipts89.json) · [Scripts de reproduction](#reproduction)

**Le défaut principal à traiter est la couverture du comportement demandé.** Sur 35 échecs historiques de Bird, 29 ont livré une modification. Dans 26 cas, Bird a terminé normalement et le vérificateur a relevé au moins une assertion en échec. Corriger la reprise d’une écriture ou accélérer les recherches est utile. Ces changements ne suffisent pas à établir que la fonctionnalité livrée est complète.

## Ce que montre H139

Point fixe du 21 décembre à 07 h 11 UTC, onze premiers verdicts indépendants. Les [tableaux générés](../../../docs/fr.md) pourront intégrer des verdicts ultérieurs. [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) reste expérimental.

| Banc | Tâches notées sur le banc | H117 | H139 | Meilleur témoin sur ces tâches | Rang local H139 | Appels H117 → H139 | Inférence USD H117 → H139 |
|---|---:|---:|---:|---:|---:|---:|---:|
| DeepSWE 1.1 | 5/108 | 2/5 | 2/5 | 4/5 | 10ᵉ ex æquo sur 26 | 915 → 779 | 0,4109 → 0,2793 |
| Terminal-Bench 2.1 | 6/87 | 3/6 | 2/6 | 5/6 | 22ᵉ ex æquo sur 26 | 448 → 352 | 0,1011 → 0,1150 |

Sur les cinq tâches DeepSWE, les tests nouveaux qui passent montent de 261 à 300 sur 310, et les anciens de 4 289 à 4 290 sur 4 290. Sur Clack, Bird passe de 38 à 80 tests sur 82. Deux assertions restent en échec. Sur Bandit, il répare une régression mais passe de 66 à 63 nouveaux tests sur 69. Sur kgateway, les deux versions restent à 0/2. FastAPI et l’export du graphe de tâches sont résolus par les deux versions. Chaque tâche garde le même poids, quelle que soit sa taille.

Sur Terminal-Bench, H139 gagne code-from-image et perd adaptive-rejection-sampler et configure-git-webserver. Il termine ce dernier en huit appels avec une opération Git réussie et aucun problème ouvert enregistré. Le vérificateur refuse le résultat. Les agrégats ne permettent pas de reconstituer la commande exacte. Il serait injustifié d’attribuer cet échec à un défaut précis de la CLI.

**Décision** · H117 reste stable. Les onze tâches notées couvrent 5,64 % des 195. Le [tirage fixé](schedule.csv) reste à 20/195, soit 11/108 et 9/87. La couverture notée reste inférieure à l’objectif. Aucun verdict manquant n’est compté. Ces rangs comparent des premiers essais communs face aux 25 témoins. Ils ne constituent pas une soumission au [classement officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard).

[Lot DeepSWE A](https://huggingface.co/jobs/adubrou/6b28c7521ba84414f2884fd4) · [Lot DeepSWE B](https://huggingface.co/jobs/adubrou/6b28c7741ba84414f288500e) · [Lot Terminal](https://huggingface.co/jobs/adubrou/6b28c7751ba84414f2885010) · [Collecte](collect139.py)

DeepSWE tourne hors Internet avec boucle locale, Terminal en ligne. Qwen4-35B-A3B en effort élevé, route Pearl Research, hôte H126. Le fournisseur annonce FP8, sans attestation d’identité des poids avec le Hub. Les onze verdicts représentent 0,394345248 USD d’inférence. Les compteurs des tâches encore sans verdict à cette heure ajoutent au moins 0,063785912 USD, hors classement. Ces compteurs sont cumulatifs. Ne pas les additionner aux coûts finaux des mêmes tâches. Les plafonds des trois lots sont de 1,65, 1,65 et 1,10 USD d’inférence. Hébergement exclu.

## Le cœur des autres agents et celui de Bird

Les liens ci-dessous renvoient à du code public. Les versions publiées permettent d’étudier les mécanismes. Elles ne prouvent pas l’identité de toutes les options de lancement. Les mesures proviennent des actions publiques et de compteurs agrégés. Aucun contenu de solution n’est utilisé.

| Même tirage DeepSWE, premier essai | Réussites | Appels modèle | Groupes de plusieurs outils |
|---|---:|---:|---:|
| Bird H119, version disposant des 11 verdicts | 4/11 | 3 288 | Mesure non comparable |
| OpenHands SDK 1.62.0 | 10/11 | 1 336 | 170 |
| DeepSeek Harness 0.2.2-rc.1 | 9/11 | 1 412 | 230 |
| Claude Code 2.1.300, traces uniquement | 5/11 | 1 223 | 283 |
| mini-swe-agent 2.4.6 | 5/11 | 999 | 165 |

Sur les sept tâches manquées par H119, OpenHands et DeepSeek en ont résolu six chacun. [L’étude des phases](audit135.md) place 1 537 des 1 979 appels de ces échecs entre la première demande d’écriture et la dernière édition enregistrée. Les 26 groupes mixtes refusés sur les 3 288 appels de H119 méritent une correction. Le coût direct de ces refus explique une petite fraction de l’écart de volume. Leur effet sur la suite du travail reste inconnu.

### Décisions de contrôle

1. **Conserver la bonne observation.** [OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/view/properties/tool_call_matching.py#L33-L74) filtre les événements orphelins avant de couper l’historique. Dans Bird, un identifiant présent à l’envoi pouvait encore manquer au moment du compactage. [H140](https://github.com/dubrouarthur/Bird-Harness/blob/7ebff2ee082e92968346188a1a9e5532add887e7/birds/canvas/work.py#L3342-L3354) rattache les lectures natives validées à l’identifiant interne avant cette étape. Aucune reconstruction sur des arguments ambigus.
2. **Compter les décisions du modèle.** [OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L265) regroupe les erreurs d’une même réponse puis [ne prévient qu’une fois](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L343-L368). Bird compte encore certaines erreurs par outil. Un seul des 35 échecs historiques s’est terminé avec le statut de blocage. Nous conservons les protections existantes en attendant un cas où la différence modifie la décision utile.
3. **Séparer groupement et parallélisme.** [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/v2.4.6/src/minisweagent/agents/default.py#L126-L157) exécute en série les actions d’une réponse. [DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/tools/src/batch.ts#L139-L229) forme des groupes et réserve un passage exclusif aux actions qui l’exigent. Sur 33 essais DeepSeek, 618 groupes comportent plusieurs actions, dont 139 mêlent terminal et autre outil et 234 n’utilisent que le terminal. Bird rejette le lot lorsque sa sûreté n’est pas établie. La priorité est de conserver la validation intégrale, l’ordre et la preuve de chaque effet.
4. **Distinguer une action jamais lancée d’une action sans reçu.** La [réparation de session de DeepSeek](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/core/session/src/repair.ts#L105-L187) conserve cette distinction. [H141](https://github.com/dubrouarthur/Bird-Harness/blob/9b494290e25a85252ab636b2f1ecea1aed5bc1cc/birds/standalone.py#L1030-L1091) lie le reçu à la tentative, isole le fichier et vérifie les octets à la relecture. Une requête identique après perte de reçu ne peut plus répéter un ajout pendant la session. Les autres fichiers restent accessibles. La présence du contenu ne suffit pas à en attribuer l’écriture. Cette protection ne survit pas à la destruction du processus.
5. **Choisir le prochain contrôle.** Le [cœur H140](https://github.com/dubrouarthur/Bird-Harness/blob/7ebff2ee082e92968346188a1a9e5532add887e7/birds/canvas/work_evidence.py#L2896-L2919) suggérait de reproduire un échec même si tous les résultats étaient historiques. [H141](https://github.com/dubrouarthur/Bird-Harness/blob/9b494290e25a85252ab636b2f1ecea1aed5bc1cc/birds/canvas/work_evidence.py#L1033-L1065) distingue quatre situations. Un échec actuel demande un diagnostic. Une observation incomplète demande de vérifier le périmètre et la sortie. Un résultat antérieur demande un nouveau contrôle avant toute modification. En l’absence de problème signalé, le mécanisme ne rajoute rien. Les alertes actuelles passent avant les anciennes dans les quatre lignes visibles. Le registre complet reste intact.

### Ce que les meilleures trajectoires permettent de conclure

[Calcul](behavior141.py) sur 132 traces de quatre harnais. Les trois fichiers de mesures [séquences](sequence100.csv), [groupements](counts118.csv) et [marqueurs](markers136.csv) sont joints par empreinte avec contrôle de la tâche, de l’essai, de la version et du verdict. Dans les 66 essais OpenHands et DeepSeek, 15 couples tâche-harnais couvrant 9 tâches ont connu à la fois un succès et un échec. Pour chaque couple, nous moyennons les essais par verdict puis donnons le même poids au couple.

| Indicateur public | Succès | Échec | Écart et intervalle descriptif à 95 % |
|---|---:|---:|---:|
| Tours avec plusieurs outils | 11,88 % | 11,98 % | −0,10 pt [−5,70 à +6,41] |
| Suite après la dernière écriture | 86,67 % | 86,67 % | 0 pt [−19,23 à +18,75] |
| Sortie positive après la dernière écriture | 73,33 % | 80,00 % | −6,67 pts [−34,62 à +15,62] |
| Tours d’écriture pour 100 tours | 28,48 | 24,30 | +4,18 [+2,22 à +5,84] |

Les intervalles proviennent de 4 000 rééchantillonnages par tâche. Les indicateurs sont exploratoires et multiples. Sur les [12 harnais pris ensemble](pairs121.md), la différence de fréquence d’écriture tombe à +0,6 point avec un intervalle de −0,4 à +1,8. Accélérer les modifications sur cette seule base serait fragile. Le point à mesurer est la capacité de chaque modification à satisfaire une exigence et préserver les autres. Un marqueur de succès ne prouve ni le périmètre du test ni la qualité du changement.

## Diagnostic interne et corrections hors ligne

Les 49 premiers essais DeepSWE disponibles pour H117, H118, H119, H120, H124 et H126 portent sur des tâches répétées entre versions. H126 ne fournit aucun verdict DeepSWE. Les versions ne représentent donc pas 49 tâches indépendantes. Les répétitions supplémentaires et les essais H139 sont exclus de ce diagnostic.

| Observation | 14 succès | 35 échecs |
|---|---:|---:|
| Fin par réponse normale | 14 | 28 |
| Point en suspens signalé par le harnais | 14 | 35 |
| Sans compactage intermédiaire | 13 | 27 |
| Refus d’au moins un groupe mixte enregistré | 14 | 33 |
| Lecture aux arguments invalides enregistrée | 2 | 17 |
| Modification aux arguments invalides enregistrée | 6 | 24 |
| Tous les compteurs détaillés de contrôle disponibles | 13 | 30 |
| Contrôles périmés / ouverts dans ces compteurs | 178/193 | 559/617 |

Les 35 échecs comprennent 24 résultats partiels sur les nouveaux tests et six régressions sur des tests existants. Ces catégories se recoupent. Le champ global de travail en suspens inclut aussi Git. Son interprétation en tant que verdict serait erronée.

**Reconstitution des décisions.** [Le simulateur](triage141.py) reprend les nombres de contrôles actuels, anciens, en échec et incertains. Il écarte six registres incomplets, attribue un statut inconnu aux anciens contrôles et appelle exactement le même point de conseil sur les deux versions. Le rappel est forcé pour l’expérience. Il n’est pas établi que ce rappel se soit réellement déclenché dans chacune de ces sessions.

| Situation reconstituée | Cas | Orientation correcte H140 | Orientation correcte H141 |
|---|---:|---:|---:|
| Échec actuel | 5 | 5 | 5 |
| Observation actuelle incertaine sans échec actuel | 13 | 0 | 13 |
| Résultats antérieurs uniquement | 25 | 0 | 25 |

Le classement du texte utilise un vocabulaire fermé. Les tests de non-régression contrôlent aussi les autres chemins de rappel, l’absence d’élévation du texte des outils et le maintien des contrôles en attente. Cette expérience vérifie la décision du logiciel. Elle ne modélise pas la réponse ultérieure de Qwen.

**Perte de reçu.** Avec le vrai processus d’écriture sur des fichiers temporaires, [neuf incidents simulés](receipt141.py) après chacune de trois formes d’écriture, puis une seconde demande identique explicite, donnent les résultats suivants.

| Observation sur 27 cas | H140 | H141 |
|---|---:|---:|
| Deuxième envoi au processus d’écriture | 18 | 0 |
| Contenu final différent d’une seule exécution | 9 | 0 |
| Écriture attribuée malgré un reçu invalide | 10 | 0 |
| Incertitude signalée avant inspection | 0 | 27 |

**Lecture, Git et tests.** Le [profil complet](profile140.csv) montre pourquoi les premières simulations de H139 étaient trop favorables. Sur six cas Git avec branche nommée et fenêtre longue, H138, H139 et H140 consomment tous 54 requêtes. À 65 536 jetons, H138 et H139 terminent trois cas sur six en 75 requêtes, H140 six sur six en 54. Après 119 modules générés et un compactage, H140 garde huit repères sur huit au premier passage contre six sur huit. Les [fréquences historiques](pressure140.csv) limitent la portée de cette correction.

H140 protège aussi les références de lignes coupées par la pagination et distingue une preuve Go ciblée d’une suite complète. H141 distingue une livraison Git d’un contrôle fonctionnel. Un enchaînement littéral de mise à l’index et de commit ne prouve pas le fonctionnement demandé. Un contrôle manuel demandé explicitement et sans observation reste signalé. Aucune commande n’est rejouée automatiquement par ce changement.

## Reproduction

[H140](https://github.com/dubrouarthur/Bird-Harness/tree/7ebff2ee082e92968346188a1a9e5532add887e7) · [H141](https://github.com/dubrouarthur/Bird-Harness/tree/9b494290e25a85252ab636b2f1ecea1aed5bc1cc) · [Tests d’écriture](https://github.com/dubrouarthur/Bird-Harness/blob/9b494290e25a85252ab636b2f1ecea1aed5bc1cc/tests/test_save_receipt141.py) · [Tests Git](https://github.com/dubrouarthur/Bird-Harness/blob/9b494290e25a85252ab636b2f1ecea1aed5bc1cc/tests/test_final_proof141.py)

Depuis main, avec Git et les dépendances de test installées, sur des copies de confiance. La commande locale vérifie les chemins des modules chargés et travaille dans un répertoire temporaire, sans client d’inférence. Les trois contrôles ciblés portent sur les décisions, la reprise des écritures et les lectures.

```sh
git worktree add --detach ../h140 7ebff2ee082e92968346188a1a9e5532add887e7
git worktree add --detach ../h141 9b494290e25a85252ab636b2f1ecea1aed5bc1cc
d=bench/campaign/random20
PYTHONPATH=bench/campaign python -BP -m random20.behavior141
for tree in ../h140 ../h141
do
  PYTHONPATH=bench/campaign:$tree python -BP -m random20.triage141
  PYTHONPATH=bench/campaign:$tree python -BP -m random20.receipt141 ../h141/tests/test_save_receipt141.py
done
python -B "$d/offline141.py" ../h141
(cd ../h141 && python -B -m pytest -q tests)
```

H140 passe 4 131 tests locaux, H141 en passe 4 267, avec quatre tests ignorés sur chaque révision. Les 136 nouveaux contrôles ciblent les défauts étudiés. Ils ne comptent pas dans un score de résolution.

## Où H139 perd des tâches sur Terminal-Bench

Point fixe du 21 décembre à 07 h 25 UTC. Parmi les sept premiers verdicts Terminal communs, trois tâches passent de réussite à échec, une fait le chemin inverse. Les trois autres ne changent pas de verdict. Les [reçus](receipts89.json) donnent les appels, les contrôles du vérificateur et le motif d’arrêt. Un contrôle n’est pas une tâche.

| Créneau du tirage | Appels H117 → H139 | Contrôles réussis H117 → H139 | Arrêt H139 |
|---|---:|---:|---|
| 2 | 51 → 136 | 9/9 → 6/9 | Réponse |
| 8 | 23 → 8 | 1/1 → 0/1 | Réponse |
| 11 | 14 → 24 | 6/6 → 5/6 | Réponse |
| 13 | 143 → 27 | 1/2 → 2/2 | Réponse |

Les trois pertes ont une fin normale et aucun problème ouvert dans le journal. Deux ont pris davantage d’appels, la troisième moins. Le nombre de tours ou le motif d’arrêt ne disent donc pas si le contrat est respecté. Sur le créneau 2, H117 avait même réussi avec un arrêt `stuck`.

Le créneau 5 reste en échec. H139 comptabilise 38 commandes refusées et 28 exécutées, puis un arrêt pour absence de progression. Le [compteur du moteur](https://github.com/dubrouarthur/Bird-Harness/blob/66055fb660dad1cf83d36e94d4e1349ce421bc76/birds/canvas/work.py#L3409-L3718) agrège sept branches, dont les répétitions de commandes, les inspections sans progrès et les reprises après interruption. Le reçu ne donne pas leur répartition. Avant de changer un seuil, il faut distinguer ces motifs et éprouver les deux cas opposés, une inspection justifiée après un changement et la répétition d’une commande sans effet. Aucune attribution à une restriction réseau n’est possible à partir de ce compteur.

## H142 et la portée des tests

[Code de l’expérience](https://github.com/dubrouarthur/Bird-Harness/tree/9d5503c55a267356147421a9c2cc98670ce7cd62) · [Scénarios](https://github.com/dubrouarthur/Bird-Harness/blob/9d5503c55a267356147421a9c2cc98670ce7cd62/tests/test_local_substitute142.py) · [Détecteur](https://github.com/dubrouarthur/Bird-Harness/blob/9d5503c55a267356147421a9c2cc98670ce7cd62/birds/canvas/check_binding.py)

Un test définit sa propre fonction `rate` et vérifie que `rate(3)` renvoie 4. Le test réussit, mais la fonction du module de l’application renvoie 5. Une sonde indépendante importe ce module et constate l’erreur. H141 laisse passer la contradiction. H142 signale la définition locale lors de la sauvegarde et garde la vérification ouverte si elle ne porte que sur ce substitut apparent. Une fonction de référence volontaire reste permise. Autre défaut reproduit, l’exécution d’un test nommé pouvait suffire à satisfaire une demande explicite d’exécuter toute la suite.

| Comportements attendus sur dépôts Git neufs | H141 | H142 |
|---|---:|---:|
| Repérer le substitut et reconnaître une correction vérifiée sur une nouvelle révision | 0/2 | 2/2 |
| Respecter la différence entre demande ciblée et suite complète | 1/2 | 2/2 |
| Conserver les bons verdicts avec un import réel sur code cassé, sur code correct et avec une fonction de référence distincte | 3/3 | 3/3 |
| **Scénarios de développement** | **4/7** | **7/7** |

Les propositions du modèle sont scriptées. Git, Python et les tests s’exécutent réellement. Ces scénarios ciblent les défauts corrigés. Ils ne mesurent ni la généralisation à des tâches inédites ni la réponse de Qwen à l’avertissement. Ils ne démontrent pas que ces défauts ont causé les pertes de H139.

L’analyse se limite aux fonctions Python simples vues pendant la session, aux sauvegardes complètes et à quelques formes directes d’assertions. Elle ignore notamment les liaisons dynamiques détectées et les imports ambigus. Elle garde des empreintes, examine au plus 64 fichiers à la fois et ignore les sources au-delà de 32 768 caractères. La reconnaissance des demandes explicites en français et en anglais couvre certaines commandes `pytest` et `unittest`. Aucun test supplémentaire n’est lancé automatiquement. L’absence d’avertissement ne certifie pas la couverture.

Pour reproduire les sept scénarios sans inférence, utiliser deux copies Git aux révisions H141 et H142 avec les dépendances de test installées. L’exécution sur H141 doit afficher trois échecs. La suite locale complète de H142 compte 4 316 tests réussis et quatre ignorés.

```sh
tmp=$(mktemp -d)
cp ../h142/tests/test_local_substitute142.py "$tmp/compare142.py"
for tree in ../h141 ../h142
do
  (cd "$tree" && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest -q -p no:cacheprovider "$tmp/compare142.py")
done
```

## Avant la prochaine dépense

1. Réutiliser les données existantes et isoler les décisions défaillantes. Vérifier aussi les réussites afin de préserver les parcours qui fonctionnent.
2. Éprouver le candidat sur des cas de développement distincts des exemples ayant servi à écrire le correctif. Inclure une fonction incomplète avec tests locaux verts, un cas limite oublié et une ancienne assertion cassée. Vérifier dans chaque cas que Bird cible une preuve manquante sans invalider une réussite établie. Évaluer les coûts de contrôle et les actions supplémentaires.
3. Regrouper les mécanismes complémentaires et éliminer les régressions hors ligne. Les tests ciblés publiés ici, seuls, ne suffisent pas à franchir cette étape. Aucun lancement payant automatique.
4. Réserver la comparaison Qwen aux candidats retenus, sur les tâches figées, dans les mêmes conditions, avec verdict indépendant. Conserver les coûts et anomalies hors score. Le déploiement exige un gain réel, une couverture suffisante et les validations du produit.

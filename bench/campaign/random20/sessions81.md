# Bird 81 et 82 · Les outils progressent, la résolution reste à démontrer

## Version 82 · préserver les lectures quand le système sature

[Code autonome](https://github.com/dubrouarthur/Bird-Harness/tree/760bc967be8e78c9c5bd56f413deeaed01a8a070) · [Test de régression](https://github.com/dubrouarthur/Bird-Harness/blob/760bc967be8e78c9c5bd56f413deeaed01a8a070/tests/test_queued_read_fallback.py) · [Branche BirdS](https://github.com/dubrouarthur/BirdS/tree/8a4015449ab10e79976f1974d8876c4c54995396)

Un appel de lecture peut être mis en file avant que Python signale l’échec du démarrage d’un thread. Rejouer naïvement le lot pourrait effectuer la même lecture deux fois. Les lecteurs de Bird attendent désormais que tout le lot soit accepté. Si la création d’un thread échoue, aucune de ces lectures ne démarre et le traitement ordinaire les exécute dans l’ordre. Une exception différente remonte. La vérification des permissions et les écritures restent inchangées.

| Contrôles sur trois lectures | 81 | 82 |
|---|---:|---:|
| Panne au premier, deuxième ou troisième démarrage, avec et sans erreur de lecture | 0/6 | 6/6 |
| Exécution normale et autre erreur du pool, avec et sans erreur de lecture | 4/4 | 4/4 |

Le contrôle apparié maintient les lecteurs occupés pendant l’injection pour empêcher la réutilisation d’un thread libre sur la 81. Le transport est scripté. Les threads et la boucle d’outils sont réels. Cette différence ne mesure aucune nouvelle tâche du Hub.

Sur une machine CPU isolée, la suite autonome réussit 2 947 tests, avec 14 tests ignorés. Rejeu des sept fichiers concernés ou de contrôle après ajout de Node.js, npm, Harbor et uv, avec BIRD_TEST_INSTALL=1 pour les téléchargements publics. Les 198 tests de ce second lot passent sans exclusion, y compris les 14 manquants. Les deux ensembles se recouvrent. Les modifications du moteur et du test sont identiques dans les deux dépôts. La machine externe ne pouvait pas cloner BirdS anonymement. Aucun déploiement de la 82 ni validation de bout en bout sur AskBird.

## Version 81 · observations et limites

**État du 20 décembre 2026.** La version 81 est disponible sur les branches expérimentales du [standalone](https://github.com/dubrouarthur/Bird-Harness/tree/4ef51cd252cbd3886c1c5cd2417da274ef3902de) et de [BirdS](https://github.com/dubrouarthur/BirdS/tree/289a1812557209370070c55c4d57ae2385ebc051). Elle n’a aucun score de bout en bout sur les deux bancs du Hub. Aucun changement de poids. Les mesures de la 79 restent attribuées à la 79.

## Même tâche, même tentative, même critère de réussite

[Bird 79](matched79.csv) · [Bird 52](trials52.csv) · [25 témoins](controls79.csv) · [Incidents](ungraded79.csv) · [Tirage initial](schedule.csv) · [Relevé initial limité à 3 verdicts et diagnostics associés](progress79.md)

| Banc | Tâches notées | 52 | 79 | Appels 52 → 79 | USD 52 → 79 | Rang local 79 |
|---|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/87 (5,75 %) | 3/5 | 3/5 | 230 → 447 | 0,06388 → 0,17416 | 4/26, 9 ex æquo |
| DeepSWE 1.1 | 5/108 (4,63 %) | 0/5 | 0/5 | 337 → 1 400 | 0,08983 → 0,40685 | 25/26, 2 ex æquo |
| Ensemble | 10/195 (5,13 %) | 3/10 | 3/10 | 567 → 1 847 | 0,15371 → 0,58101 | 24/26, 2 ex æquo |

Bird 79 gagne `configure-git-webserver` et perd `adaptive-rejection-sampler`. Le nombre d’appels est multiplié par 3,26 et le coût d’inférence par 3,78 sur les verdicts communs. Un test de réparation sur soixante reste en échec sur sqlite-utils malgré 1 038 tests de préservation réussis. Le fichier transmis au vérificateur indépendant fait 56 407 octets. Le résultat compte comme un échec.

Le tirage fixe couvre 20/195 tâches (10,26 %). Ce point comprend seulement 10/60 verdicts planifiés, soit 10/585 des tentatives du panel Qwen complet (1,71 %). Aucune tâche n’a les trois verdicts. L’ordre de fin peut favoriser les tâches courtes. Le rang ci-dessous utilise la première tentative de chaque tâche et la moyenne des deux bancs. La 52 sert de référence interne hors des 26 rangs. Les égalités sont arithmétiques. Le Hub utilise aussi des intervalles statistiques. Aucun classement officiel de Bird ne découle de cet échantillon.

Les créneaux 7 et 11 ont été interrompus par une limite du fournisseur puis un arrêt de protection. Ils représentent 103 appels comptés et 0,030098864 USD, avec 0,17 USD supplémentaires réservés par prudence. La reprise sur le créneau 9 a terminé en erreur d’exécution après 102 appels et 0,034905452 USD. La ligne 9 est provisoire dans l’attente de la réconciliation. Aucun de ces trois essais ne contribue au score. Les prix ici couvrent l’inférence mesurée, hors machines et hors essais annexes. Une réservation n’est pas une dépense confirmée.

### Résultats sur ces dix tentatives uniquement

| Rang | Harnais | Terminal /5 | DeepSWE /5 | Total /10 | Appels |
|---:|---|---:|---:|---:|---:|
| 1 | codex | 4 | 4 | 8 | 737 |
| 1 | openhands-sdk | 3 | 5 | 8 | 818 |
| 3 | goose | 4 | 3 | 7 | 778 |
| 3 | openclaw | 3 | 4 | 7 | 665 |
| 3 | qwen-code | 3 | 4 | 7 | 726 |
| 3 | reasonix | 3 | 4 | 7 | 761 |
| 7 | bionic | 3 | 3 | 6 | 774 |
| 7 | deepseek-harness | 2 | 4 | 6 | 794 |
| 7 | fx | 3 | 3 | 6 | 660 |
| 7 | grok-build | 2 | 4 | 6 | 1038 |
| 7 | kimi-code | 1 | 5 | 6 | 709 |
| 12 | antigravity | 2 | 3 | 5 | 950 |
| 12 | cline | 4 | 1 | 5 | 795 |
| 12 | copilot-cli | 3 | 2 | 5 | 593 |
| 12 | hermes | 1 | 4 | 5 | 712 |
| 12 | mini-swe-agent | 3 | 2 | 5 | 644 |
| 12 | mistral-vibe | 1 | 4 | 5 | 819 |
| 12 | opencode | 2 | 3 | 5 | 903 |
| 12 | oppi | 2 | 3 | 5 | 834 |
| 12 | pi | 2 | 3 | 5 | 699 |
| 21 | claude-code | 2 | 2 | 4 | 736 |
| 21 | crush | 2 | 2 | 4 | 703 |
| 21 | oh-my-pi | 1 | 3 | 4 | 793 |
| 24 | **Bird 79** | 3 | 0 | 3 | 1847 |
| 24 | zcode | 2 | 1 | 3 | 975 |
| 26 | minimax-code | 2 | 0 | 2 | 314 |

Sources des témoins, [Harness Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z), Qwen4‑35B‑A3B FP8, effort élevé. Bird a demandé Qwen/Qwen4-35B-A3B chez Pearl Research au même effort, sur une route annoncée FP8. L’identité de la révision des poids et de la pile de service avec le point de terminaison dédié du Hub n’est pas attestée. Le décompte des appels peut également différer selon le transport.

### Pourquoi le petit panel peut tromper

Sur 14 625 verdicts publics (25 harnais × 195 tâches × 3 tentatives), 10 000 tirages stratifiés simulés donnent une erreur absolue moyenne de 6,47 points à 20 tâches × 3, 4,34 à 40 × 3 et 2,63 à 80 × 3. Ces moyennes décrivent les références. Elles ne constituent pas une marge d’erreur pour Bird. Sur les 20 tâches présélectionnées et leurs trois tentatives publiques, Claude Code passe de 61,86 % sur tout le panel à 49,49 %. Changer d’échantillon change le classement sans changer le logiciel.

## Ce qui a changé dans Bird

| Inspiration examinée | Mise à l’épreuve dans Bird | Limite |
|---|---|---|
| [oh-my-pi répartit les résultats entre fichiers](https://github.com/can1357/oh-my-pi/blob/21f1188cf88b2f534c092181968cd5a4d1a9c296/packages/coding-agent/src/tools/grep.ts#L988-L1045) | L’index signale les positions de chemins masqués au milieu d’une longue recherche, avec priorité aux tests probables. | Un nom de fichier ne prouve aucun succès. |
| [DeepSeek réduit le contexte avant de résumer](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/compaction/compaction-basic/src/index.ts#L324-L364) | Regroupement de lectures anciennes dont la sortie a déjà été supprimée, déduplication des rappels identiques de l’hôte. | Sur 1 000 inspections mixtes simulées, 199,89 à 12,93 Mo de JSON cumulés. Aucun gain de prix déduit des octets. |
| [OpenHands compare les alternances](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L412-L450) et [Qwen Code examine les résultats](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/services/loopDetectionService.ts#L539-L577) | Distinguer une consultation qui apporte de nouvelles lignes d’une répétition sur la même révision. | Deux trajectoires de la 79 ont relu 68,5 % et 94,4 % des lignes observées sans envoyer de patch. |
| [Pi, Oppi et mini-swe-agent](interface80.md) | Conserver les liens entre appels et résultats et signaler les tests dont le statut est ambigu. | La réparation des arguments refusés reste à évaluer. |

[Analyse des trois premiers dépôts](competitors80.md) · [Étape 80 et lecture du code de Codex](sessions80.md) · [Source de la version 81](https://github.com/dubrouarthur/Bird-Harness/tree/4ef51cd252cbd3886c1c5cd2417da274ef3902de/birds)

### Une bonne première action ne suffit pas

- Sur six recherches synthétiques avec lecteur scripté, le nombre de lectures de pages passe de 18 à 5. Sur 24 paires d’observations synthétiques soumises à Qwen, l’appel suivant choisit exactement la bonne page dans 1/24 cas avant l’index et 16/24 avec l’index. Un seul appel est évalué. Les outils proposés ne sont pas exécutés. Coût mesuré des 48 décisions, 0,013838660 USD.
- Sur 12 demandes de lecture avec une recherche initiale imposée, huit fichiers de test possibles et six appels modèle au maximum, Bird 52 répond exactement dans 4/12 cas en 47 appels. Bird 81 obtient 3/12 en 59 appels. Sur les six sorties paginées, les deux obtiennent 1/6. Coût des 24 essais, 0,012341904 USD. La contrainte de réponse exacte pénalise aussi les erreurs de forme.
- Dans deux essais ultérieurs d’un nouveau guide, la création de threads de lecture a échoué. Ces essais incomplets ne justifient aucun gain. La prochaine comparaison doit conserver les résultats déjà obtenus si l’hôte cesse d’accepter des lectures en parallèle.

### Contrôle de livraison

Sur une reproduction réelle Git et pytest, la 80 perdait un échec sous `cd /racine && pytest` après un `git status` réussi. L’exécuteur de la 81 atteste le dossier racine pour la forme littérale prise en charge. L’échec reste visible après une autre commande réussie et la validation revient après correction et réexécution. Une racine non attestée ne doit jamais certifier un succès.

La branche 81 a passé 2 947 tests du standalone (4 ignorés) et 3 757 d’intégration (28 ignorés). Les 34 modules Python exportés ont été comparés à leur source. Dans les 97 scénarios appariés avec la 80, huit rappels de vérification ont été ajoutés après modification. Aucun autre champ observé n’a changé. Ces contrôles ne sont pas des tâches du Hub.

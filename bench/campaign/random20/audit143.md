# Bird reconnaît-il une nouvelle observation ?

[Résultats et courbes actualisés](../../../docs/fr.md) · [Détail par tâche](coverage116.md#premiers-essais-par-tâche) · [Reçus](receipts89.json) · [Étude précédente](audit141.md) · [Expérience H143](https://github.com/dubrouarthur/Bird-Harness/tree/a7045dc88295989ee5cc8c259c704187125bc906)

**Décision de publication.** H117 reste la version stable. Le candidat H139 réduit le nombre d’appels du modèle et perd deux tâches sur l’intersection notée. H143 corrige des défauts reproduits hors ligne. Il n’a pas de score Qwen ni de rang officiel.

## Comparaison des premiers essais

Point fixe du 21 décembre 2026 à 08 h 20 UTC. [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) utilise Qwen4-35B-A3B en effort élevé. H117 et les 25 témoins publics sont limités aux mêmes identifiants de tâche et au même numéro de tentative. Les coûts ci-dessous couvrent l’inférence mesurée sur les verdicts retenus. À ce pointage, le créneau 3 attendait un verdict pour H139. [Le lot est depuis clôturé sans note sur ce créneau](audit144.md). H117 ne possède aucun verdict sur ce créneau, il restera donc hors de la comparaison H117–H139. Les lots [A](https://huggingface.co/jobs/adubrou/6b28c7521ba84414f2884fd4), [B](https://huggingface.co/jobs/adubrou/6b28c7741ba84414f288500e) et [Terminal](https://huggingface.co/jobs/adubrou/6b28c7751ba84414f2885010) restent distincts.

| Banc | Couverture notée | H117 | H139 | Meilleur témoin public | Rang local H139 | Appels H117 → H139 | Inférence USD H117 → H139 |
|---|---:|---:|---:|---|---:|---:|---:|
| DeepSWE 1.1 | 10/108 · 9,26 % | 4/10 | 3/10 | OpenHands SDK 9/10 | =23/26 | 2 689 → 2 517 | 1,4673 → 1,1599 |
| Terminal-Bench 2.1 | 9/87 · 10,34 % | 4/9 | 3/9 | Qwen Code 7/9 | =21/26 | 617 → 544 | 0,1676 → 0,1953 |

Le [tirage fixé](schedule.csv) porte sur 20/195 tâches, soit 10,26 %. Les 19 verdicts couvrent 9,74 % des tâches. Le coût des 19 premiers essais H139 s’élève à 1,3553 USD. Les relevés du créneau 3 restent hors classement à ce pointage. Quand un verdict arrive, son total remplace le relevé intermédiaire. Aucun coût d’hébergement n’est inclus.

Sur DeepSWE, H139 réussit 453/541 nouvelles assertions et 6 966/6 967 contrôles existants, contre 435/541 et 6 966/6 967. Les deux versions échouent sur des contrôles existants différents. Le vérificateur exige la réussite de la tâche entière. Les tests de tâches différentes ont des tailles et des dépendances très variables.

Sur Terminal, H139 gagne les créneaux 13 et 16 et perd les créneaux 2, 8 et 11. Le 16 obtient 4/4 malgré un arrêt pour temps écoulé. Les trois pertes ont une fin de tour normale. La mesure indépendante prime dans les deux sens.

**Limites.** Le classement officiel publie trois tentatives et des agrégats sur l’ensemble des deux bancs. La route Pearl de Bird annonce FP8, sans attestation indépendante de l’identité des poids. DeepSWE est isolé d’Internet avec boucle locale. Terminal est en ligne. Le [contrôle de la publication v0.1.20](feedback84/check_hub.py) a vérifié les empreintes des fichiers et les 1 500 correspondances du tirage. Les 14 625 verdicts publics Qwen du périmètre donnent Claude Code en tête du score macro à 61,86 %. Cette référence et les rangs locaux ont des dénominateurs différents.

## Les refus n’expliquent qu’une partie des échecs

[Calcul](refusals143.py) · [Tableaux détaillés](refusals143.csv). Les cohortes regroupent les versions mesurées H117, H118, H119, H120, H124, H126 et H139, en premier essai. Les mêmes tâches reviennent sur plusieurs versions. Les lignes du CSV par population, paire ou disponibilité des compteurs se recouvrent.

* Sur les 42 échecs DeepSWE, 33 ne présentent aucun refus. Sur les 17 réussites, 5 en présentent. Les 59 essais signalent tous un point ouvert, y compris les réussites. Un avertissement de branche, un test encore inconnu et une livraison incomplète pouvaient partager le même indicateur.
* Parmi les échecs Terminal, 15/21 ont des compteurs exploitables. Onze contiennent un refus. Parmi les réussites, 13/15 sont mesurables et onze contiennent un refus. Trois créneaux concentrent 170 des 180 refus mesurés sur les échecs. Aucun zéro n’est imputé aux huit essais sans télémétrie.
* Sur le créneau 18, H139 fait 322 appels contre 158. Le dernier test direct positif arrive à l’appel 317. Lors de la réponse, une autre vérification reste en échec sur la version courante et 17 sont anciennes. Le vérificateur indépendant mesure 42/47 nouvelles assertions et 12/13 contrôles préexistants, contre 47/47 et 13/13 sur H117. Aucun refus de commande n’a été enregistré pour H139. Les compteurs ne permettent pas de savoir si le modèle avait encore accès au diagnostic précis.
* Sur le créneau 4 de H139, le journal indique 39 changements, une dernière sauvegarde au 319ᵉ appel, un arrêt sans progrès et un patch final vide. Le vérificateur obtient 0/38. Un rappel de livraison avait déjà été présenté. Les reçus ne permettent pas d’établir quelle condition a bloqué une nouvelle revue. Aucune soumission, création de commit ou relance automatique ne découle de ce signal.

## Ce qui change dans H143

**Réévaluer les observations Git.** [OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L157-L190) compare les dernières actions et observations. [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/guard/repeat-tool-reminder/src/index.ts#L189-L238) émet des rappels lors de répétitions consécutives. Dans les deux cas, une opération Git intermédiaire rompt la séquence. Bird recherche aussi les répétitions non consécutives sur une même version des fichiers. Or `git add` peut changer l’index sans modifier ces fichiers. Deux lectures antérieures identiques suffisaient à bloquer l’inspection de l’état indexé.

Le worker compare désormais des métadonnées Git locales autour d’une opération sélectionnée réussie, sans commande supplémentaire. Une transition observée distingue la prochaine lecture simple de `git status` ou `git diff`. Les écritures, l’autorisation des commandes, le suivi des preuves et le compteur global restent séparés. En cas de lien symbolique, d’index de plus de 8 Mio ou de structure Git non reconnue, l’observation supplémentaire peut rester indisponible.

**Reconnaître le contenu déjà vu.** Les lectures directes de `grep -n`, `rg -n` et de plages `awk` sont comparées aux fenêtres de source précédentes par chemin, numéro de ligne et empreinte. Seules les commandes déjà exécutées avec une sortie complète et attribuable sont éligibles. Les sorties partielles ou ambiguës ne relancent pas le compteur. Les limites de la session standard ne changent pas.

**Séparer les motifs de refus et les preuves manquantes.** Sept compteurs agrégés distinguent la reprise, deux cas de navigateur, la sonde répétée, la répétition d’un résultat, le test connu en échec et les inspections sans progrès. Des indicateurs distincts décrivent les vérifications, la sauvegarde, le document, Git, la demande de test, la réponse coupée et la branche de départ. Ils ne contiennent ni chemin, ni argument, ni sortie. Une demande explicite de test après édition peut désormais rester ouverte même sans demande de commit. La reconnaissance des formulations reste limitée. Un appel de commande ne certifie pas la correction du code.

## Contrôles de développement sans inférence

| Contrôle indépendant du développement Git | H142 | H143 |
|---|---:|---:|
| État indexé réellement visible après 1, 2 ou 3 inspections préalables, deux commandes de lecture | 2/6 | 6/6 |
| Refus sur ces six parcours | 6 | 2 |
| Exécution Python observée sur ces six parcours | 6/6 | 6/6 |

[Scénarios et vérification](observations143.py) · [Données H142](controls-142.csv) · [Données H143](controls-143.csv). Le modèle est scripté. Chaque scénario utilise Git et Python sur un dépôt neuf. Le programme échoue sur le fichier initial puis passe sur le fichier édité. Les deux refus restants concernent la troisième inspection avant indexation. Sur les douze autres parcours en anglais et en français, les rappels restent identiques. Même une vérification déclarée facultative peut encore susciter un rappel général sur le fichier modifié. Ce comportement ajoute un tour dans ces scénarios.

Les [tests ciblés](https://github.com/dubrouarthur/Bird-Harness/tree/a7045dc88295989ee5cc8c259c704187125bc906/tests) font également passer de 8/12 à 12/12 les lectures distinctes avec chacune des trois syntaxes étudiées. Les relectures de la même fenêtre à travers des chemins équivalents restent limitées. La suite autonome complète de H143 compte 4 447 tests réussis et 4 ignorés. Les résultats locaux ne permettent pas de prédire une résolution supplémentaire sur DeepSWE.

### Un succès ultérieur efface-t-il l’échec ?

Un [contrôle supplémentaire](mixed143.py) exécute deux modules Python indépendants. L’un détecte une erreur de signe et l’autre réussit. H142 et H143 conservent le contrôle en échec dans les deux ordres d’exécution. Après correction et nouvelle exécution des deux modules, les deux versions ferment le problème. Douze simulations supplémentaires du registre de contrôles, avec 0, 4, 12, 17, 64 ou 126 résultats anciens et les deux ordres d’exécution, conservent l’échec actuel en tête du résumé en français et en anglais, même après sérialisation. Cette expérience vérifie le registre, elle ne simule ni la mémoire du modèle après compactage ni la qualité du diagnostic qu’il reçoit. Ce test n’utilise aucun énoncé ni correctif du banc.

### Reproduire

Depuis la racine de main, avec Git, Python 3.12, les dépendances du projet et deux copies de confiance H142 (`9d5503c`) et H143 (`a7045dc`) dans les dossiers voisins.

```sh
d=bench/campaign/random20
PYTHONPATH=bench/campaign python -B -m random20.refusals143 > refusals.csv
cmp refusals.csv "$d/refusals143.csv"
panel="$PWD/$d/observations143.py"
(cd ../h142 && PYTHONPATH="$PWD" python -BP "$panel") > observations-142.csv
(cd ../h143 && PYTHONPATH="$PWD" python -BP "$panel" --gate) > observations-143.csv
cmp observations-142.csv "$d/controls-142.csv"
cmp observations-143.csv "$d/controls-143.csv"
mixed="$PWD/$d/mixed143.py"
(cd ../h143 && PYTHONPATH="$PWD" python -BP "$mixed")
(cd ../h143 && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -B -m pytest -q -p no:cacheprovider tests)
```

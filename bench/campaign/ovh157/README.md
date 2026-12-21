# Bird face à mini-swe-agent sur huit projets Git

**H158 réussit les cinq mêmes projets que H117 et H156.** Le total baisse de 164 à 101 appels par rapport à H117. Sur les cinq projets résolus par les trois versions, H158 utilise 81 appels, H156 en utilise 82 et H117 en utilise 124. Le comparateur mini-swe-agent adapté en utilise 44 sur ces cinq projets et en résout deux de plus sur l’ensemble. H158 reste expérimental.

[Chaque projet et ses résultats](results.md) · [Analyse séparée de DeepSWE avec Qwen4](deepswe.md) · [Compteurs](trials.csv) · [Actions](decisions.csv) · [Interventions](signals.csv)

![Résolution, nombre d’appels et coût estimé sur les mêmes projets](comparison.svg)

## Deux échecs différents face à mini-swe-agent

- Sur `roster`, H158 lit le projet puis atteint deux fois de suite le plafond de 8 192 jetons sans produire d’action. Il s’arrête après quatre appels. Le comparateur atteint le plafond une fois et livre une solution acceptée après treize appels. Les appels économisés ici correspondent à un abandon précoce.
- Sur `wallclock`, H157 et H158 livrent un commit propre. Bird ne relève plus de contrôle en attente. L’évaluation indépendante du code livré échoue. Le comparateur réussit. La cause fonctionnelle précise reste inconnue, car le pilote conserve des catégories et des compteurs, sans les solutions.
- Sur `transfers`, les cinq agents échouent. Mini-swe-agent atteint lui aussi trois fois le plafond de sortie.

Sur `savepoints`, H158 demande 27 appels contre 6 pour mini. Après une seule écriture, H158 observe neuf commandes avec code de sortie non nul. Il signale encore une réserve malgré le verdict positif. Le journal ne distingue pas toutes les commandes de test, d’inspection et de livraison. On ne peut pas attribuer les 21 appels supplémentaires à une cause unique.

## Pourquoi le réseau n’a pas changé la décision

Le [contrôleur H157](https://github.com/dubrouarthur/Bird-Harness/tree/1a5fa815bacfc2359121ca480f6fa7b5d2f0a146/bench/campaign/hybrid157) combine les deux dernières classes d’action, un indicateur d’écriture et un réseau CPU de 99 892 paramètres. Le réseau utilise 16 caractéristiques de l’historique. Il ne voit ni contenu du projet, ni commande, ni texte de la demande. Pour chaque projet, les démonstrations de ce projet sont exclues de l’entraînement. Les huit projets sont néanmoins connus lors du développement du harnais.

Les seize premières suggestions ont atteint le transport. Le réseau, la table et leur combinaison proposent tous une édition dans les seize cas. **Treize sessions ont le même préfixe, une commande réussie puis deux lectures groupées. Six aboutissent et sept échouent.** Un contrôleur qui n’observe que ce préfixe n’a aucun signal pour les distinguer à ce moment. Le modèle principal reçoit toujours le texte complet. Augmenter la taille du classifieur ne lui donnerait pas les informations absentes.

Le graphe conseille une petite modification si le diagnostic est clair. Les dix réponses immédiates avec édition demandent toutes une écriture du fichier entier. Les six autres sont coupées. Le graphe transmet ensuite six conseils de reproduction. Quatre sont suivis d’une commande, un seul de ces six essais se termine par une livraison validée. Ces comptes vérifient le déclenchement. Aucun groupe témoin simultané sans conseil ne permet d’attribuer un gain au graphe.

[H158](https://github.com/dubrouarthur/Bird-Harness/compare/1a5fa815bacfc2359121ca480f6fa7b5d2f0a146...ec8df5d710e12c58de1382e7b1c4b0084f8cffb1) garde les outils, le graphe, les poids, le profil et les dépôts de H157. Il raccourcit les consignes Git et aligne le regroupement conseillé sur la description de l’outil shell. Seul `fare` passe d’un échec à une réussite. Une tentative par version et par projet ne suffit pas pour conclure à un effet reproductible.

## Ce que les outils mesurent

Le comparateur exécute la [boucle DefaultAgent 2.4.6](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L88-L157), son [format de reprise](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L129-L141) et un adaptateur local avec un outil shell. Bird utilise des outils distincts pour les fichiers et les commandes et garde ses contrôles. Les deux reçoivent le même dépôt et la même demande. La comparaison porte sur les agents complets. Le seul raccourcissement des instructions de Bird ne reproduit pas l’architecture de mini-swe-agent.

Les [règles du pilote Git](../ovh155/README.md) et les [tâches](../ovh155/fixtures.py) sont inchangées. Le correcteur vérifie la branche, le commit, les chemins, l’index, le répertoire et le comportement dans une copie séparée du code livré. Un arrêt sans édition est un échec si le correcteur a effectivement examiné le dépôt. Une interruption sans verdict reste exclue. Les cinq agents ont chacun huit verdicts sous ce profil. Les références antérieures sont reprises depuis le registre figé. Les versions ont été exécutées successivement.

Modèle OVH DeepSeek-V4.1-Flash-1017, température nulle, effort par défaut, sortie de 8 192 jetons, 32 requêtes au maximum, 540 secondes et délai de 150 secondes par requête. Seul le transport contacte le modèle. Les projets sont isolés sans Internet. **Ces exercices internes ne mesurent ni le classement Harness Hub ni Qwen4.** La comparaison locale Qwen4 repose sur un autre protocole et un tirage de 20 tâches sur 195, dont dix verdicts DeepSWE communs.

## Comptabilité et reproduction

Les 182 appels de H157 et H158 représentent 0,48878504 USD d’inférence estimée, hors hébergement. Une sonde de reprise séparée impose quatre tours simulés avant seize appels réels. Elle produit un commit accepté pour 0,02074261 USD et reste hors score. Le total de cette session atteint 0,50952765 USD au tarif de 0,31 USD par million de jetons d’entrée et 1,25 USD en sortie. Il ne s’agit pas d’une facture.

Les lignes de `decisions.csv` donnent les jetons de chaque réponse et des codes bornés. Les lettres r et w indiquent les lectures et écritures. Les lettres x, e et u indiquent les commandes avec sortie nulle, non nulle ou incertaine. La lettre f indique un refus ou une erreur, o une autre action et le tiret l’absence d’action. Les signaux indiquent séparément le conseil prévu, sa présence dans le dernier message transmis et la classe de l’action suivante. Les coupures sont vérifiées par leur motif de fin.

Depuis `bench/campaign`, les commandes suivantes vérifient les empreintes des journaux, les rapprochements par tâche, les deux classements et les sorties publiées. Elles n’appellent aucun modèle.

```sh
export PYTHONPATH=..:.
python -m ovh157.diagnose
python -m ovh157.deepswe
python -m pytest -q ovh157
python release_check.py
```

## Contrôle avant un nouvel essai payant

Depuis ce dossier de campagne, `PYTHONPATH=..:. python -m ovh157.intervention` rejoue les occasions où le prédicteur a déclenché un conseil d’édition. Même une fonction qui retourne systématiquement « modifier » reproduit les seize décisions. La table est donc suffisante pour reproduire ce comportement. Les préfixes ne contiennent ni verdict, ni tâche, ni réponse future.

Pour une autre méthode, `compare_policy(propose)` indique combien de messages auraient réellement changé sur ces occasions. Une prédiction différente ne mesure aucun gain de résolution. Cette comparaison ne couvre ni les conseils non déclenchés ailleurs ni la trajectoire après une décision différente. La prochaine expérience utile doit distinguer les commandes qui font avancer la tâche, les commandes infructueuses et les vérifications déjà obtenues sur la même révision. Il faut ensuite mesurer la livraison avec le correcteur indépendant.

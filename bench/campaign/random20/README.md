# Qwen4‑35B‑A3B · échantillon aléatoire enregistré

[Audit des dépôts, vérifications et variantes expérimentales](experiments.md)

**Cible minimale par itération** — 20 des 195 tâches du [classement de référence](https://huggingface.co/spaces/harness-hub/harness-leaderboard/tree/b440a1d965b6a02f991521321de96a6c56d5c76d), avec trois essais indépendants par tâche et par version. Départ sur Bird 0.1.4, effort élevé. La première mesure prévue utilise le fournisseur Pearl Research, différent de l’infrastructure du classement. Aucun rang officiel.

| Banc | Population | Tâches tirées | Part prévue | Essais prévus |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 87 | 9 | 10,34 % | 27 |
| DeepSWE | 108 | 11 | 10,19 % | 33 |
| Ensemble | 195 | 20 | 10,26 % | 60 |

Le [calendrier](schedule.csv) est fixé avant la première tentative de cette expérience. Le tirage est sans remise dans chaque banc. Une graine de 32 octets produite par le système a été enregistrée une seule fois dans [seed.txt](seed.txt). Le script classe les noms par empreinte de la graine, du banc et du nom de la tâche. Il ignore difficulté, coût, résultats publics, disponibilité de l’image et résultats précédents. Une tâche déjà vue en développement peut donc réapparaître. Aucun verdict antérieur n’est réutilisé. Le panel est conservé pour comparer les versions. Ce panel de développement public ne constitue pas un test aveugle.

**Décompte** — Une tâche est couverte lorsque les trois verdicts du vérificateur de référence sont disponibles. Chaque tableau doit séparer les réussites des essais notés, les tâches couvertes et la population. Un essai manquant, une erreur technique et une adaptation locale restent distincts d’un échec. Aucun remplacement en fonction du résultat ou de la difficulté. Une tâche bloquée reste inscrite. Le score de résolution global n’est calculé que lorsque les deux bancs sont complets sur ce tirage. Les taux de résolution des deux bancs ont chacun un poids de 50 %. L’indice de coût et résolution 70/30 est distinct et exige des coûts comparables.

Pour contrôler la [population figée](../coverage.csv), la graine et les 60 créneaux, exécuter `python3 -B bench/campaign/random20/draw.py` depuis la racine du dépôt. Le script ne lance aucune inférence.

## Suivi et conditions d’exécution

[Résultats et vérifications par tâche](scores.md) · [Avancement par version](progression-fr.svg) · [English](progression-en.svg)

Chaque essai commence dans une sandbox Hugging Face distincte, sur l’image de la tâche. Le modèle Qwen4‑35B‑A3B est servi par Pearl Research en FP8 à effort élevé. Le contrôleur externe applique l’échéance de la tâche. Les coûts sont les montants d’inférence déclarés par le fournisseur. Les durées excluent la création de la machine et la correction.

- **Terminal-Bench 2.1** · Les contrôles sont installés après l’arrêt de Bird. Les images sans Python reçoivent les dépendances du client avant le début du chronomètre. Deux démarrages du test d’échantillonnage adaptatif ont été repris avant tout appel au modèle pour cette raison.
- **DeepSWE 1.1** · Les commandes de l’agent et les tests fonctionnent hors réseau. Un second environnement vérifie uniquement la différence entre le commit de départ et le dernier commit. Il faut satisfaire les nouvelles exigences et préserver les tests déjà réussis.
- **Comparaison** · On ne classe que des ensembles entièrement notés. Le rapport compare les mêmes identifiants de tâches aux résultats publics archivés. Les machines, le fournisseur et le contrôleur diffèrent de ceux de Harness Hub. Un essai diagnostique sur une autre version ne remplace jamais un échec.

Pour ajouter une série, enregistrer sa révision dans `versions.csv`, les verdicts dans `trialsN.csv` et les vérifications dans `checksN.csv`, où N est le numéro de série. Exécuter `python3 -B bench/campaign/publish_results.py` puis `python3 -B bench/campaign/release_check.py`. Ces commandes fonctionnent hors ligne.

### Incidents du contrôleur et reprise

Le 19 décembre, une requête encore en vol à l’échéance du créneau 36 a conservé sa réserve de 0,17 USD. Le contrôleur a arrêté les autres essais actifs à leur appel suivant. Les créneaux concernés sont 3, 5, 16, 19, 25, 30, 31, 36, 50, 51, 52 et 53. Aucun n’a atteint le vérificateur. Cette interruption technique a reçu par erreur le libellé interne `budget`.

Avant reprise, la règle retenue est de conserver ces incidents et leurs frais et de relancer une fois chacun des douze créneaux sans verdict, dans une nouvelle machine, à tâche, numéro d’essai, code et paramètres identiques. Aucun essai noté ne peut être repris. Une échéance normale déclenche la vérification du travail disponible. La réserve d’une requête sans reçu reste comptée indépendamment des autres essais. Les coûts affichés par essai sont les seuls montants confirmés.

Deux remplacements du terminal, créneaux 36 et 51, ont interrompu une opération de la sandbox à l’échéance de 900 secondes. Aucun reçu n’établit son arrêt avant la vérification. Ils restent sans verdict, sans troisième essai. La couverture complète de cette série est donc hors d’atteinte. Aucun classement ne sera extrapolé.

# Qwen4‑35B‑A3B · échantillon aléatoire enregistré

[Bird 86 et 87 sur les mêmes essais](paired88.md) · [Difficulté des tâches](../rotation/difficulty.md) · [Groupes tournants](../rotation/) · [Analyse de huit harnais](sessions76.md) · [Détection des relectures](sessions78.md) · [Contexte et Git](sessions79.md) · [Audit Git](experiments.md)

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

Chaque essai commence dans une sandbox Hugging Face distincte, sur l’image de la tâche. Le modèle Qwen4‑35B‑A3B est servi par Pearl Research à effort élevé. La précision des poids utilisés pour chaque requête reste à confirmer. Le contrôleur externe applique l’échéance de la tâche. Les coûts sont les montants d’inférence déclarés par le fournisseur. Les durées excluent la création de la machine et la correction.

- **Terminal-Bench 2.1** · Les contrôles sont installés après l’arrêt de Bird. Les images sans Python reçoivent les dépendances du client avant le début du chronomètre. Deux démarrages du test d’échantillonnage adaptatif ont été repris avant tout appel au modèle pour cette raison.
- **DeepSWE 1.1** · Les commandes de l’agent et les tests fonctionnent hors réseau. Un second environnement vérifie uniquement la différence entre le commit de départ et le dernier commit. Il faut satisfaire les nouvelles exigences et préserver les tests déjà réussis.
- **Comparaison** · On ne classe que des ensembles entièrement notés. Le rapport compare les mêmes identifiants de tâches aux résultats publics archivés. Les machines, le fournisseur et le contrôleur diffèrent de ceux de Harness Hub. Un essai diagnostique sur une autre version ne remplace jamais un échec.

Pour ajouter une série, enregistrer sa révision dans `versions.csv`, les verdicts dans `trialsN.csv` et les vérifications dans `checksN.csv`, où N est le numéro de série. Exécuter `python3 -B bench/campaign/publish_results.py` puis `python3 -B bench/campaign/release_check.py`. Ces commandes fonctionnent hors ligne.

### Incidents du contrôleur et reprise

Le 19 décembre, une requête encore en vol à l’échéance du créneau 36 a conservé sa réserve de 0,17 USD. Le contrôleur a arrêté les autres essais actifs à leur appel suivant. Les créneaux concernés sont 3, 5, 16, 19, 25, 30, 31, 36, 50, 51, 52 et 53. Aucun n’a atteint le vérificateur. Cette interruption technique a reçu par erreur le libellé interne `budget`.

Avant reprise, la règle retenue est de conserver ces incidents et leurs frais et de relancer une fois chacun des douze créneaux sans verdict, dans une nouvelle machine, à tâche, numéro d’essai, code et paramètres identiques. Aucun essai noté ne peut être repris. Une échéance normale déclenche la vérification du travail disponible. La réserve d’une requête sans reçu reste comptée indépendamment des autres essais. Les coûts affichés par essai sont les seuls montants confirmés.

Deux remplacements du terminal, créneaux 36 et 51, ont interrompu une opération de la sandbox à l’échéance de 900 secondes. Aucun reçu n’établit son arrêt avant la vérification. Ils restent sans verdict, sans troisième essai. La couverture complète de cette série est donc hors d’atteinte. Aucun classement ne sera extrapolé.

## Série 52 · protocole fixé avant exécution

Cette série porte sur le [tag 0.1.6](https://github.com/dubrouarthur/Bird-Harness/tree/9bffc00624cffa657ad320ab63f4f01d377a4911), dont tous les modules sont vérifiés avant chaque essai. Les 60 créneaux de schedule.csv sont inchangés. Chaque résultat provient d’une exécution neuve, même sur les tâches réussies au tour précédent. Pas de nouveau modèle ni d’échange de tâche. On conserve la route Pearl, l’effort élevé, les prix et les limites des tâches. Une seule reprise technique par créneau sans verdict est admise. Une réponse notée, même vide, est définitive.

Le contrôleur arrête les nouveaux appels d’outil six secondes avant la fin. Il mesure aussi le délai restant dans la sandbox et borne chaque commande afin de laisser le temps de l’arrêter. Les requêtes tardives du modèle ne servent qu’au rapprochement de la facturation. Une interruption sans reçu, des comptes de tests incohérents ou une suite incomplète annoncée réussie restent sans verdict. Les scripts de test de la tâche sont inchangés. Le contrôle a passé 20 tests locaux et un essai d’arrêt sur une machine distante. Cela ne garantit pas l’arrêt de processus détachés indépendants. La comparaison entre séries porte donc sur deux versions du harnais et du contrôleur ensemble.

La version publiée conserve les alertes sur les tests qui réussissaient avant modification et la correction Git isolée. Les variantes 46 à 51 restent expérimentales. Les essais de débogage ne contribuent aux scores d’aucune série.

## Limites de comparaison

La référence publique utilise une révision FP8 identifiée sur SGLang. Le fournisseur Pearl Research annonce du FP8 pour Qwen4‑35B‑A3B sans garantie de révision identique. Les prix de cette route diffèrent aussi. Les taux intermédiaires de Bird divisent les réussites par les essais notés. Cette pondération rejoint la moyenne par tâche seulement lorsque chaque tâche a trois verdicts. Les deux bancs pèsent alors chacun 50 %. Les positions sur le tirage ne sont ni un rang officiel ni une comparaison à coût ou vitesse identique. Les mesures d’inférence ne comprennent pas l’hébergement.

Le contrôleur de la série 52 exige une taille de réponse fixe sur le transport. Une réduction après compactage peut donc causer un incident. Ce défaut a été reproduit hors ligne. Il ne justifie pas de retirer un échec déjà noté. Le protocole et le code restent figés pour toute la série.

## Limitation de débit du 20 décembre

Au créneau 54 de la série 52, le fournisseur a répondu HTTP 429 au 145ᵉ appel. La réserve de 0,17 USD reste comptée en plus des deux réserves historiques. Le contrôleur a suspendu les autres appels en parallèle. Les dix créneaux 45, 51 à 54 et 56 à 60 n’avaient aucun verdict. La reprise technique unique prévue s’applique à chacun. Les essais déjà notés sont figés. Le nombre de tâches simultanées redescend à trois après une pause de cinq minutes. Le contrôle de la version, la durée maximale de chaque tâche et les paramètres du modèle sont inchangés.

Les incidents, le coût et les [diagnostics interrompus](experiments.md#ce-que-montrent-les-interruptions-du-20-décembre) restent séparés des scores.

## Pourquoi Bird ne figure pas encore dans le classement officiel

Le 20 décembre 2026, la [révision du Space](https://huggingface.co/spaces/harness-hub/harness-leaderboard/tree/b440a1d965b6a02f991521321de96a6c56d5c76d) correspondait toujours à celle du tirage. Trois étapes distinctes comptent pour l’interprétation des résultats.

| Évaluation | Échantillon et modèles | Essais prévus | Situation de Bird |
|---|---|---:|---|
| Diagnostic interne Qwen | 9 tâches de terminal, 11 de dépôt, 3 tentatives | 60 | [Résultats indépendants](scores.md), sans rang officiel |
| Qualification communautaire | 87 tâches de terminal et 50 de dépôt, 1 tentative sur GLM faible, DeepSeek faible et Inkling 2 Mini maximal | 411 | Aucun résultat officiel. La version 2026-12-18b de cette sélection exclut Qwen |
| Évaluation complète | 195 tâches, 3 tentatives, 7 configurations, dont Qwen FP8 à effort élevé | 4 095, dont 585 sur Qwen | Aucune qualification acquise |

La [procédure de promotion](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community_eval.py) exige une intégration acceptée et une place dans le premier groupe statistique de la [qualification](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/community_light.json). En cas de financement complet par le contributeur, le service vérifie une capacité de paiement de 3 000 USD. Ce seuil ne donne pas le coût réel du test. Un financement par les responsables du classement requiert leur accord. Aucune soumission ni dépense communautaire n’a été engagée pour ce diagnostic.

Le [calcul officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py) utilise 2 000 rééchantillonnages appariés et distingue les égalités statistiques. Pour les harnais entièrement évalués, l’indice par défaut vaut 70 × (macro / meilleure macro) + 30 × (coût minimal par essai / coût par essai). Le coût par réussite du README répond à une autre question. Les prix du fournisseur, la révision du modèle et le contrôle du temps diffèrent dans notre mesure. Nous n’en déduisons aucun indice 70/30 officiel.

Pour contrôler les sources locales depuis le dépôt Bird Harness, exécuter les commandes suivantes. Le [script](hub_protocol.py) vérifie les empreintes avant de lire les constantes. Il refuse les fichiers modifiés et ne lance aucune inférence.

```sh
cd bench/campaign
python -B -m random20.hub_protocol "$HLB_CHECKOUT"
```

## Couverture et interruptions de la série 52

Les créneaux 51, 52 et 54 ont perdu le contrôleur pendant leur unique reprise technique. Leur dernière ligne dans les [incidents](incidents52.csv) porte la mention `controller_lost`. Pour ces trois lignes uniquement, `seconds=0` indique une durée inconnue. Les 346 appels confirmés coûtent 0,090026864 USD au total. Deux appels sans reçu gardent ensemble une réserve de 0,34 USD. Ni les dépenses ni les fichiers temporaires ne constituent des verdicts.

Ces trois créneaux ne seront plus rejoués. Même si tout le reste est noté, cette version couvrira au plus 57/60 essais et 17/195 tâches avec trois verdicts, soit 8,72 %. Les bornes de position conservent tous les manquants dans les deux cas extrêmes. Les autres essais sont conservés. L’[extension à 40 tâches](../random40/) est enregistrée à part.

# Bird · Résultats expérimentaux

**H162** · [DeepSWE 1.1](ds162.md) · [Git et Python](local162.md) · [Changements et contrôles](port162.md) · [OpenHands et mini sur 108 tâches](contrast162.md)

**H161** · [DeepSWE 1.1](ds161.md) · [Git et Python](ovh161.md) · [Code](https://github.com/dubrouarthur/Bird-Harness/tree/a76a7bd071f6c48a937df62a80d4ce456d86dab2)

**Sources** · [Sept harnais](sources161.md) · [216 trajectoires](peer_phases.md) · [Vingt premiers appels](first20.md) · [Difficulté du tirage](deepwide.md)

## H159 · Quand faut-il intervenir dans une tâche de code ?

[Diagnostic et terminal H160](diagnostic.md) · [Comparaison à fournisseur identique](provider.md) · [Phases des appels](calls.md) · [66 essais publics](publicmetrics.md)

[Résultats et couverture](results.md) · [Code expérimental](https://github.com/dubrouarthur/Bird-Harness/commit/ff18b053f7f710a65fbe0649e8a216ef13aef36f) · [Tirage initial](../random20/schedule.csv) · [Identifiants et empreintes des jobs](../random20/run159.json)

Sur les dix premiers essais DeepSWE comparables, H147 a résolu une tâche, H117 quatre, mini-swe-agent cinq et OpenHands SDK neuf. **Trois essais H147 ont produit un correctif vide malgré 24, 45 et 52 écritures comptabilisées.** Ces trois essais représentent 974 appels, dont 647 de plus qu’OpenHands sur les mêmes tâches. Les compteurs ne disent pas si ces changements auraient satisfait le correcteur. [Décomposition et limites](../ovh157/deepswe.md)

![Réussites sur les mêmes dix tâches. Une révision incomplète reste sans point.](progress.svg)

La courbe compare les révisions sélectionnées qui disposent des mêmes dix verdicts. Un point manquant signifie que la comparaison reste incomplète. H159 reste une expérience, la version stable conserve H117.

## La boucle de décision

L’agent propose une action ou un groupe de lectures. Bird vérifie les permissions, exécute les opérations admissibles et associe chaque résultat à sa demande. Le contrôleur ne peut ni modifier le dépôt ni valider une tâche.

| Situation observée | Décision de H159 |
|---|---|
| Une nouvelle observation arrive | Laisser le modèle choisir la suite. Un changement de révision coupe la série précédente. |
| Quatre tours identiques, trois erreurs identiques ou trois alternances A/B complètes | Comparer les empreintes des actions et des résultats. Conseiller une autre source de preuve une fois par révision pour ce motif. |
| Deux refus de commandes répétées sur la même révision, en six tours au plus | Distinguer une proposition refusée d’une commande exécutée. Si Git confirme un changement en attente, inviter à revoir le diff et à livrer uniquement les chemins demandés. |
| La révision testée est encore courante | Vérifier les demandes de test et les échecs ouverts. Si les preuves concordent, contrôler le statut Git avant de suggérer la livraison. |
| Réponse vide au plafond de sortie | Donner une instruction courte selon le dernier résultat confirmé. Après deux coupures avant toute édition enregistrée, autoriser au plus une demande supplémentaire par session, dans le budget existant. Ne jamais rejouer un appel tronqué. |
| Arrêt imminent pour stagnation | Si la modification en attente est attestée et que les contrôles de fin l’autorisent, réserver une dernière revue. Aucun commit automatique. |

Le [détecteur d’OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L265) inspire la comparaison des actions avec leurs observations. La [boucle de mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents/default.py#L96-L157) et ses [instructions de reprise](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L129-L141) inspirent la reprise courte. Bird conserve son propre système de permissions et ses outils. Les seuils et la revue Git sont des choix de Bird. Le profil expérimental remplace plusieurs rappels concurrents et désactive la prédiction hybride de H157. Sur les seize sessions précédentes, celle-ci avait [toujours recommandé une édition](../ovh157/README.md).

## Ce que le rejeu permet de vérifier

**Trajectoires publiques.** Trois tentatives sur chacune des onze tâches par harnais. Les empreintes des 66 fichiers et du détecteur sont vérifiées. Les commandes des traces ne sont jamais exécutées. Le rejeu porte sur la détection des répétitions. Il n’exécute aucun correcteur et ne simule pas la réponse qu’aurait donnée le modèle.

| Harnais | Tours avec outils | Édition possible | Association incertaine | Tours exploitables | Répétitions | Cycles |
|---|---:|---:|---:|---:|---:|---:|
| OpenHands SDK | 4 482 | 1 170 | 0 | 3 312 | 0 | 0 |
| mini-swe-agent | 2 981 | 797 | 408 | 1 776 | 1 | 0 |

Les 1 776 tours exploitables de mini contiennent chacun une action et un seul résultat sans identifiant source. Aucun groupe ambigu n’est recollé par position. Une édition potentielle ou une association incertaine interrompt la série. L’unique alerte se situe sur un échec. La comparaison qui ignore les résultats donne la même alerte. Ces données ne démontrent donc aucun gain prédictif. Les statuts d’erreur ne sont pas comparables entre harnais. [Comptages](public_replay.csv) · [Code du rejeu](public_replay.py)

Une succession de lectures différentes peut aussi retarder l’édition. Chez OpenHands, 15 des 23 réussites commencent à modifier le code après le vingtième tour avec outils. Une limite de vingt tours sans édition aurait aussi interrompu ces réussites. [Distribution des délais](results.md#quand-les-autres-harnais-commencent-ils-à-modifier-le-code)

**Sessions Bird.** Les [seize journaux H157 et H158](../ovh157/decisions.csv) proviennent de projets internes sous DeepSeek. Six réponses ont été coupées après le premier conseil et cinq sessions se sont terminées sans réponse exploitable. Des entrées neutres reproduisent les cinq formes de séquences observées à travers la vraie fonction de session. Sur les deux formes interrompues avant écriture, H159 demande une réponse supplémentaire sans redistribuer d’action. Sur les trois autres, le nombre de demandes reste identique après écriture. Les instructions divergent dès la première requête. [Test hors ligne](bird_replay.py)

## Évaluation DeepSWE 1.1

- Qwen4-35B-A3B sur Pearl Research, effort élevé. Tirage de 11/108 tâches (10,19 %), premier essai. Les dix tâches communes avec H117 et H147 couvrent 9,26 % de la suite. L’exercice 3 compte pour la couverture H159 et reste en dehors de cette intersection.
- [Lot de cinq](https://huggingface.co/jobs/adubrou/6b2962041ba84414f2893615) et [lot de six](https://huggingface.co/jobs/adubrou/6b29621c1ba84414f2893639). Les agents et les correcteurs distincts disposent uniquement de la boucle locale. Le service d’inférence et la préparation des dépendances restent séparés de l’espace de travail.
- Le lanceur confirme la révision, le profil et l’activation du contrôleur avant le premier appel. Les [deux premiers relevés](activation.json) servent exclusivement à vérifier ce démarrage. Ces montants font partie des coûts cumulés de chaque lot. Un verdict indépendant reste nécessaire. Un refus, un correctif vide ou un arrêt du fournisseur ne suffisent jamais à attribuer un succès ou un échec. Les appels sans verdict sont comptabilisés séparément. Le plafond de réservation d’inférence est de 1,65 USD par lot. Les coûts d’hébergement restent hors comparaison.
- Le classement local ne devient disponible qu’avec les dix verdicts communs. Les 25 références utilisent les compteurs du Hub. L’identité des poids du fournisseur avec la version FP8 du Hub n’est pas confirmée. Certaines anciennes références ont eu accès à Internet. Aucun rang officiel n’est revendiqué.
- Le compteur historique `first_write_request` voit uniquement `project_write`. [Le relevé par requête](flow.py) conserve séparément les catégories de changement, édition, commande et refus, sans texte du modèle, contenu du dépôt ni résultat brut. Une commande qui modifie la révision peut générer un artefact sans corriger le code.

## Reproduire les contrôles hors ligne

Depuis `bench/campaign`, définir `H159` vers la racine du dépôt expérimental à la révision indiquée. Les commandes suivantes ne démarrent aucun job.

```sh
export PYTHONPATH="$H159:..:."
python -BP -m ovh159.public_replay
python -BP -m ovh159.bird_replay --sessions
python -BP -m pytest -q ovh159 random20/test_collect159.py
python -BP release_check.py
```

[build.py](build.py) reconstruit les commandes à partir des exports H147 d’origine dont les empreintes sont fixées. [collect159.py](../random20/collect159.py) rapproche les enregistrements filtrés des identifiants de job, du profil, de la tâche et de l’empreinte de commande. Il produit les nouveaux reçus séparément. Les [reçus H159](receipts.json) déjà publiés doivent être fournis avec `--prior`. Le collecteur refuse les conflits et ne réécrit aucun fichier. Après vérification des nouveaux reçus, `publish_results.py` régénère le tableau et la courbe.

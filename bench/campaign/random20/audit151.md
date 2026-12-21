# H151 · Quelle information change la prochaine action ?

**Candidat expérimental, aucun résultat Qwen4.** Cette branche part de [H150](audit150.md). Les mesures ci-dessous isolent des comportements de la CLI avec des réponses de modèle scriptées, des fichiers temporaires et de vrais processus locaux. La [campagne H147](https://github.com/dubrouarthur/Bird-Harness/blob/9f3e8f4d8b9eb9047cdf3be019a2595a9904bf94/bench/campaign/random20/method150.md) sert au diagnostic. Aucun des changements ne transforme une ancienne note en réussite.

## Trois correctifs vides, plusieurs mécanismes possibles

Dans les dix premiers essais DeepSWE notés, H147 livre trois correctifs vides malgré des modifications locales. Ils représentent 974 des 2 323 appels. Sur les créneaux 4 et 19, 46 refus concernent la répétition de commandes. Sur le 18, il n’y a aucun refus de commande. Le dernier test direct réussi porte le numéro 209. Le relevé suivant au numéro 210 comporte un code de sortie non nul. L’arrêt est marqué `stuck`. Les compteurs de H147 ne permettent pas d’en identifier le déclencheur avec certitude.

### 1. Signaler une vérification qui reste en échec

Dans une reproduction synthétique, une assertion échoue deux fois malgré des réécritures. Un autre contrôle réussit sur une révision plus récente. Une troisième erreur identique déclenche l’arrêt. H151 prévient le modèle avant cet arrêt quand les preuves, la révision, le travail local et la demande de livraison sont confirmés. Le rappel vise les assertions Python reconnues. Aucun commit n’est lancé par ce mécanisme.

Dans [le test de bout en bout](../../../tests/test_stop151.py), si le modèle simulé tient compte de l’avis, il corrige, teste les deux sélections et demande explicitement un commit. S’il ignore l’avis, le seuil historique continue de s’appliquer. Trois compteurs différencient désormais erreur de commande, erreur d’outil et erreur en lecture groupée.

### 2. Séparer exécution et affichage

Les [traces agrégées de Qwen Code](https://github.com/dubrouarthur/Bird-Harness/blob/9f3e8f4d8b9eb9047cdf3be019a2595a9904bf94/bench/campaign/random20/qwen150.md) montrent qu’un filtre peut accompagner une réussite. Son [outil shell](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/shell.ts#L3215-L3274) distingue la sortie enregistrée de celle que reçoit le modèle. Bird dispose déjà d’une pagination. H151 ajoute `view="summary"` à `project_run` pour demander explicitement un extrait après exécution. Le paramètre est retiré avant l’évaluation des permissions et de la répétition. Le reçu original conserve son statut. Une sortie déjà filtrée par la commande ne retrouve pas les données perdues.

Sur [deux exécutions locales de contrôle](../../../tests/test_view151.py), le même journal contient une ligne d’échec au milieu et un message final ambigu. Le code de sortie du processus varie volontairement.

| Sortie | Texte transmis par défaut | Vue courte | Exécutions dans chaque cas |
|---|---:|---:|---:|
| Code 0 | 11 315 caractères | 1 505 caractères | 1 |
| Code 2 | 2 444 caractères | 1 505 caractères | 1 |

La vue courte contient le diagnostic, le code de sortie, la fin et un accès à la page d’origine. La déclaration des outils s’allonge de 145 caractères sur les requêtes de cette simulation. Les nombres de caractères ne mesurent ni les jetons ni les coûts. Un résumé ne vaut jamais validation de la suite. Les cas non paginés, incertains ou soumis au caviardage conservent la présentation habituelle.

### 3. Conserver un refus d’écriture jusqu’au compte rendu

Un refus certain de l’éditeur pouvait être suivi d’une conclusion annonçant la sauvegarde, même après une simple lecture. H151 signale que la récupération n’a pas été confirmée, garde le texte de l’agent et ne répète pas l’écriture. Une sauvegarde confirmée sur une autre cible ne suffit pas. En cas d’ajout, le même ajout doit être confirmé ou le fichier remplacé. Une réparation par le shell peut laisser cet avertissement en place. Le [test de refus](../../../tests/test_refused_save151.py) sépare ce cas d’un reçu de sauvegarde perdu.

### 4. Éviter qu’un chronomètre passe pour du progrès

Avec la même commande `unittest` sur le même module et la même révision, la durée imprimée peut varier. Le [test à durées variables](../../../tests/test_timing151.py) modifie uniquement ce champ après exécution. La clé de répétition neutralise le temps dans un pied de sortie standard réussi. L’observation complète reste intacte. Une autre sélection, un autre résultat ou une sortie incomplète ne sont pas assimilés à cette observation.

Dans un scénario volontairement défavorable, le modèle simulé réitère sa demande indépendamment des avertissements. Les exécutions du test et les appels au modèle simulé doivent être comptés séparément.

| Variante | Appels au modèle simulé | Exécutions du test | Refus de la même commande |
|---|---:|---:|---:|
| Horloge variable, comportement initial | 12 | 8 | 0 |
| Normalisation seule | 18 | 2 | 10 |
| Normalisation et intervention H151 | 10 | 2 | 5 |

La variante intermédiaire réduit le travail local et augmente les appels au modèle. H151 reconnaît une série ininterrompue de refus après deux résultats identiques sur le même module et la même révision. Le modèle garde le rappel de livraison Git et peut changer d’action. S’il ignore le rappel, le tour se termine sans succès. [Les essais de bifurcation](../../../tests/test_noop151.py) contrôlent une autre sélection, une modification, la revue Git et l’arrivée d’un message opérateur. La règle ne s’applique pas aux sessions pilotées. Ce scénario ne mesure ni le prix d’une trajectoire réelle ni sa probabilité de réussite.

## Reproduction hors ligne

Depuis la racine du dépôt avec pytest installé et Git disponible, exécuter les cinq fichiers suivants.

```sh
python -m pytest -q tests/test_view151.py tests/test_refused_save151.py tests/test_stop151.py tests/test_timing151.py tests/test_noop151.py
```

La comparaison avec le modèle réel exige un protocole séparé. Les difficultés de transport, les essais sans verdict et la sensibilité au choix des tâches restent documentés dans [le bilan des mesures](https://github.com/dubrouarthur/Bird-Harness/blob/9f3e8f4d8b9eb9047cdf3be019a2595a9904bf94/bench/campaign/random20/protocol150.md).

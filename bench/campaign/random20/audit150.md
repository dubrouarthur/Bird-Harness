# H150 · Quand faut-il refaire un test ?

Sur la tâche 19 du tirage DeepSWE, H147 a passé les 17 contrôles existants et échoué aux 20 nouveaux. H117 avait réussi les 20 nouveaux. H147 a utilisé 243 appels contre 142 pour H117. Ses compteurs situent le dernier test détecté à l'action 87 et la dernière écriture à l'action 225. Ces compteurs ne permettent ni de connaître les intentions du modèle ni de dire qu'un nouveau test aurait suffi. Voir les [verdicts de la campagne](https://github.com/dubrouarthur/Bird-Harness/blob/736db6f024fb473ae7b41697ec91590507d5ea9a/bench/campaign/random20/receipts89.json).

Son unique test enregistré est une commande Go filtrée avec un code de sortie non nul. Il y a également 74 exécutions de démonstration Go et 73 démonstrations filtrées. Le résultat ne permet pas de trancher entre erreur de lancement, compilation et assertion à partir du seul code de sortie. Le mécanisme de revue Git réservé aux anciens succès ne couvre donc pas cet échec.

Dans les [12 premiers essais communs](https://github.com/dubrouarthur/Bird-Harness/blob/31287b445c8be4a16d16605ea4fdb9d9667eea34/docs/fr.md), le cas 4 présente un autre obstacle. Après 520 appels, l’arbre de travail contient 11 modifications non indexées et 3 fichiers non suivis. La [collecte officielle](https://github.com/dubrouarthur/Bird-Harness/blob/31287b445c8be4a16d16605ea4fdb9d9667eea34/bench/campaign/random20/audit110.md) mesure les commits. Le correctif collecté est vide. Ces deux règles ne garantissent pas la remise d’un commit. On ignore ce qu’auraient donné ces fichiers si le modèle avait choisi de les remettre.

Sur les [sept premiers essais DeepSWE communs au point de mesure suivant](https://github.com/dubrouarthur/Bird-Harness/blob/39b76bb36f833748febe68f1b1096fae26140a28/docs/fr.md), H147 utilise 1 544 appels contre 777 pour OpenHands SDK, pour 1 contre 6 réussites. Les tâches 4 et 19 cumulent 763 appels chez Bird contre 259 chez OpenHands. Leur écart de 504 appels représente 65,7 % des 767 appels supplémentaires. Nous avons choisi ces deux cas après observation des résultats. Les cinq autres tâches laissent encore 263 appels supplémentaires et trois réussites de moins sur ce sous-ensemble.

Les [marqueurs publics d'actions](https://github.com/dubrouarthur/Bird-Harness/blob/39b76bb36f833748febe68f1b1096fae26140a28/bench/campaign/random20/events121.csv) pour OpenHands SDK, essai 1, emplacements 4, 7, 9, 12, 14, 15 et 19, contiennent au moins une commande de commit par tâche. Les filtres sont fréquents aussi chez OpenHands, avec 75 marqueurs sur 80 commandes de test détectées. Ces signaux lexicaux ne certifient ni la réussite de la commande ni sa responsabilité dans le verdict. Interdire les filtres à tous les modèles serait injustifié.

## Trois occasions de changer de stratégie

[Reasonix](https://github.com/esengine/DeepSeek-Reasonix/blob/77bd4e242f95dd3802f5a35fee0f8fdd03726227/internal/safety/evidence/effect_watch.go#L29-L82) tient compte des effets d'une action pour juger de la progression. Son [contrôleur](https://github.com/esengine/DeepSeek-Reasonix/blob/77bd4e242f95dd3802f5a35fee0f8fdd03726227/internal/runtime/agent/progress_watch.go#L70-L103) peut alors orienter la suite. [OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L2189-L2217) renvoie un retour exploitable avant la clôture. Les deux règles suivantes sont implémentées en Python dans Bird. Les seuils sont des choix expérimentaux de Bird.

1. Un exemple peut imprimer une sortie différente après chaque édition sans vérifier le comportement attendu. Après quatre démonstrations admissibles de type `go run`, `cargo run` ou `dotnet run`, Bird peut proposer une seule fois de tester le résultat attendu et un cas limite. Le compteur traverse les éditions locales. Une vérification de la révision courante remet le compteur à zéro. L'exemple seul ne valide rien. Si une alerte de compilation a déjà été donnée, un échec ultérieur attesté par l’hôte suivi de nouvelles modifications permet un conseil distinct. Il demande de reprendre le contrôle en échec sans filtre et de distinguer erreur d’exécution et assertion. Une sortie imprimée ou un échec de commande sans rapport ne suffit pas.
2. Un test réussi avant la dernière édition peut expliquer une fin de travail bloquée. Après deux inspections Git successives identiques, si l'hôte confirme les modifications locales en attente et les anciens tests réussis, Bird précise ce qui doit être revérifié. Le modèle reçoit ce signal avant de demander une troisième inspection. Le signal ne déclenche ni exécution ni commit.

3. Après un premier examen de livraison, une modification sauvegardée peut rester hors du commit. Quand quatre contrôles filtrés distincts du même exécuteur restent sans verdict sur les fichiers actuels et que Git confirme les changements en attente, Bird peut le rappeler une fois au modèle. Ce conseil n’ajoute aucun tour ni permission. Les erreurs connues restent prioritaires et l’examen final reste disponible.

## Contrôle hors ligne

Les mêmes quatorze scénarios de CLI sont exécutés sur [H149](https://github.com/dubrouarthur/Bird-Harness/commit/29187f59dcaf67716c1d760c935850a15b142c1f) et H150. Les assertions portent sur le retour attendu au modèle et les protections du harnais. Les réponses du modèle sont scriptées. Git et le test Python sont exécutés localement. Un script remplace le binaire Go et produit six sorties de démonstration différentes pour trois révisions.

| Scénarios | H149 | H150 |
|---|---:|---:|
| Test périmé, conseil suivi ou ignoré | 0/2 | 2/2 |
| Test échoué, test actuel, inspections différentes, fichiers déjà indexés | 4/4 | 4/4 |
| Démonstrations avec tests autorisés ou interdits | 1/2 | 2/2 |
| Démonstrations après un échec filtré, avec ou sans alerte de compilation antérieure | 0/2 | 2/2 |
| Sauvegarde après première revue et contrôles sans verdict | 0/1 | 1/1 |
| Aucun changement, échec courant ou commit déjà créé | 3/3 | 3/3 |
| **Total des comportements attendus** | **8/14** | **14/14** |

Quand le simulateur suit le conseil du tour 7, il refait le test Python puis crée un commit sur sa branche de travail. S'il l'ignore, les 11 demandes suivantes restent refusées et le travail reste ouvert. Quand les tests sont interdits, aucun conseil de démonstration n'est émis. Ces cas ont servi au développement. Ils ne mesurent ni un gain de score sur Qwen4 ni une économie d'inférence.

Depuis la racine de H150, avec les dépendances de test installées et H149 extrait dans un répertoire voisin nommé h149, exécuter les mêmes tests contre les deux bibliothèques.

```sh
tests150="$PWD/tests"
for root in ../h149 .; do
  (cd "$root" && PYTHONPATH="$PWD:$PWD/tests" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
    python -m pytest -q --import-mode=importlib \
    "$tests150/test_stale150.py" "$tests150/test_effect150.py" "$tests150/test_delivery150.py" \
    -k 'test_cli_late_edit or test_cli_cross_revision_demos or test_cli_refresh')
done
```

Avant toute promotion, vérifier sur des tâches communes la réussite complète des nouveaux tests, les régressions, les appels et le coût par essai. Distinguer les conseils émis des corrections réellement suivies et conserver les résultats sans verdict hors du classement.

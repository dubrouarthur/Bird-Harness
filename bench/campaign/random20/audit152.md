# H152 · Quand faut-il laisser Bird corriger une erreur de plus ?

**Expérience hors ligne.** Les scénarios utilisent le vrai contrôleur, des fichiers temporaires, Git et unittest. Les décisions du modèle sont programmées. Aucun résultat Qwen4, aucune nouvelle note, aucun changement de la version stable.

## Une différence reproductible

Après deux échecs de la même assertion, une édition ciblée et une réécriture complète donnent exactement les mêmes octets. [H151](https://github.com/dubrouarthur/Bird-Harness/blob/3d32e1ca9591c18f8b871e4fd694b34ea9d958ea/birds/canvas/work.py#L5038-L5049) remet à zéro le compteur de commandes en échec dans le premier cas. Dans le second, le troisième échec termine le tour, y compris sur un contenu différent de celui du deuxième essai. Un test vert sur un autre comportement ne valide pas le premier.

Le [détecteur d’OpenHands](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L225-L265) associe actions et erreurs par identifiant et compte une seule tentative par réponse pour les erreurs d’agent consécutives. Son [autre détecteur](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L157-L190) compare actions et observations. Un processus sorti en erreur chez Bird n’est pas nécessairement une erreur d’agent dans le SDK. Nous retenons la distinction entre une répétition et une nouvelle observation après changement.

H152 conserve l’historique d’erreur. Lors d’une livraison Git demandée, une réécriture confirmée dont le contenu a changé peut laisser **une seule possibilité** au modèle de proposer une correction après la troisième occurrence. Bird rapproche la commande, le répertoire, la signature de l’échec et le numéro du contrôle. Il vérifie la révision et les fichiers en attente par une lecture Git. L’assertion reste en échec. Aucune commande ne part automatiquement. Aucun délai, droit d’écriture ou quota supplémentaire. Les autres mécanismes d’arrêt restent actifs.

## Rejeu à décisions imposées

Pour les deux réparations tardives, toute la suite des actions est fixée avant la première réponse. Le programme prévoit une modification correcte, deux tests, une inspection puis une demande explicite de commit. La question est de savoir si le contrôleur laisse passer ces actions. Chaque ligne correspond à une variante du même petit programme. Les appels incluent la clôture.

| Scénario | H151 appels | H152 appels | Livraison vérifiée H151 → H152 |
|---|---:|---:|---|
| Correction après le troisième échec, autre test vert intercalé | 9 | 15 | non → oui |
| Correction après le troisième échec, sans test intercalé | 8 | 14 | non → oui |
| Correction dès le premier avertissement | 14 | 14 | oui → oui |
| Le modèle termine sans corriger | 9 | 11 | non → non |
| Le modèle modifie, mais la même erreur revient | 9 | 11 | non → non |
| Une autre commande de test échoue aussi | 9 | 9 | non → non |
| Édition ciblée sans correction ultérieure | 11 | 11 | non → non |

Le coût local augmente sur deux impasses. Dans le cas sans correction, la conversation peut se terminer avec une réponse et le test reste en échec. La vérification indépendante de ce scénario exige un fichier correct, les contrôles réussis, une branche de travail committée, un arbre propre et la branche initiale intacte. Le statut de fin de conversation ne suffit pas.

[Scénarios Git](../../../tests/test_stop151.py) · [Contrôles négatifs et bilingues](../../../tests/test_recovery152.py) · [Contrôleur](../../../birds/canvas/work.py)

Depuis la racine du dépôt, exécuter `python -m pytest -q tests/test_stop151.py tests/test_recovery152.py`. Pour reproduire le blocage initial, utiliser les mêmes scénarios `late_fix` et `direct` dans une copie de H151. L’assertion portant sur la quatrième exécution échoue puisque la troisième a interrompu la session.

**Limite.** Le mécanisme vise des assertions Python reconnues, dans une session de dépôt isolé avec habilitation de livraison. Les observations H147 ne permettent pas d’attester que cet enchaînement précis explique une de ses notes. Les protections sur les autres types d’erreurs, la répétition sans changement et les résultats incomplets restent nécessaires.

Validation du 21 décembre 2026. La suite isolée donne 5 061 réussites et 21 contrôles ignorés. La reprise avec Node 24 inclut les 17 contrôles JavaScript manquants et les deux modules modifiés (304 réussites avec recouvrement). Total distinct de 5 078 réussites. Les deux installations par téléchargement et les deux intégrations facultatives Harbor restent hors contrôle.

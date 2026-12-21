# Bird H162 · Git et Python sur OVHcloud

**DeepSeek-V4.1-Flash-1017** · Un essai par tâche et par variante. Le tableau retient seulement les tâches avec trois verdicts. Chaque coût moyen couvre toutes les tâches retenues, succès et échecs compris.

| Série | Tâches communes / prévues | Harnais | Réussites | Taux | Appels | USD estimés par tâche |
|---|---:|---|---:|---:|---:|---:|
| Git | 16/18 | Bird H162 | 16/16 | 100,0 % | 156 | 0,029 $ |
| Git | 16/18 | Bird H161 | 15/16 | 93,8 % | 151 | 0,031 $ |
| Git | 16/18 | mini-swe-agent v2.4.6 | 16/16 | 100,0 % | 137 | 0,036 $ |
| Python | 31/32 | Bird H162 | 16/31 | 51,6 % | 278 | 0,046 $ |
| Python | 31/32 | Bird H161 | 18/31 | 58,1 % | 258 | 0,061 $ |
| Python | 31/32 | mini-swe-agent v2.4.6 | 17/31 | 54,8 % | 190 | 0,039 $ |

Le tarif de calcul est de 0,31 USD par million de jetons d’entrée et 1,25 USD par million de jetons de sortie. Ces estimations d’inférence excluent l’hébergement et les essais hors comparaison. Elles ne constituent pas une facture.

## Couverture des essais

| Série | Verdicts H162 | Verdicts H161 | Verdicts mini | Erreurs d’infrastructure | Autres essais sans verdict |
|---|---:|---:|---:|---:|---:|
| Git | 18/18 | 18/18 | 16/18 | 2 | 0 |
| Python | 32/32 | 32/32 | 31/32 | 1 | 0 |

Le correcteur Git vérifie la livraison sur la branche prévue et teste le fichier du commit. Pour Python, il teste le module dans un dossier neuf, sans obligation de commit. Un tiret indique une absence de comparaison. Un essai sans verdict reste hors score.

## Interventions de H162 sur les tâches communes

Chaque case indique le nombre d’événements puis le nombre d’essais concernés. Un groupe trop volumineux est déjà inclus dans les refus. Une réponse coupée ne détermine pas le verdict.

| Compteur final | Git | Python |
|---|---:|---:|
| Rappels de livraison Git | 0 · 0 | — |
| Rappels après répétition | 0 · 0 | 0 · 0 |
| Réponses coupées | 4 · 2 | 9 · 6 |
| Propositions refusées hors coupure | 0 · 0 | 2 · 2 |
| Dont groupes trop volumineux | 0 · 0 | 0 · 0 |
| Champs facultatifs retirés | 0 · 0 | 0 · 0 |
| Tours raccourcis | 0 · 0 | 0 · 0 |
| Tours retirés | 0 · 0 | 0 · 0 |

## Conditions de comparaison

Les trois variantes reçoivent le même énoncé de départ, le même compteur et le même environnement isolé. Chaque commande démarre à la racine du projet via `/bin/sh`. Les fichiers persistent entre les commandes. Les limites communes sont de 40 appels, 850 secondes et 16 384 jetons de sortie par appel. Le compteur rejette une requête JSON de plus de 145 000 caractères.

[Bird H162](https://github.com/dubrouarthur/Bird-Harness/blob/e4f93d6e048391adc6149f0927c5285f693bcf51/birds/harness/terminal_agent.py) ajoute ses propres consignes avec `solve()` et attend `echo BIRD_TASK_COMPLETE`. Sur Git, un contrôle de la branche, de la modification de HEAD et de l’état du dépôt peut déclencher une demande de revue. Ce contrôle ne remplace pas le correcteur. Il est absent en Python. Le [test DeepSWE H162](ds162.md) utilise séparément le gabarit externe et le schéma Bash de mini-swe-agent. Les résultats des deux protocoles restent séparés.

Les trois variantes autorisent le renvoi du champ facultatif de raisonnement. H162 et H161 correspondent à `bird-on` dans deux campagnes distinctes. Le témoin est `mini-on`. Les essais [H161 et mini](ovh161.md) ont été effectués séparément. La sélection des tâches avec verdict peut dépendre des limites et de la durée. Petits échantillons, sans classement officiel ni conclusion causale.

Le [collecteur](local162.py) vérifie les plans, les empreintes des fichiers initiaux, la révision H162 et les cumuls du compteur. Depuis `bench/campaign`, `PYTHONPATH=. python -BP -m ovh159.local162` reproduit le tableau à partir des [agrégats](local162.json).

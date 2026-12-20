# DeepSWE 1.1 · De la livraison au comportement attendu

Relevé du 20 décembre 2026 avec Qwen4-35B-A3B, effort élevé. **Parmi les huit tâches de l’[audit fixe H107](errors113.md), quatre échouent malgré un correctif livré, car des cas demandés restent sans solution.** Bird en résout 2/8, OpenHands SDK 7/8 et DeepSeek Harness 6/8. Récupérer intégralement les deux livraisons incomplètes donnerait au mieux 4/8 sur ce groupe. Le [tableau actualisé](audit110.md) inclut les autres premiers essais dès qu’ils ont un verdict valide. Les comparaisons restent locales, sans rang officiel.

## Échecs et observations sur les huit essais fixes de H107

* Modifications hors commit · 1/8
* Diff vide · 1/8
* Nouveaux tests incomplets · 4/8
* Résolu · 2/8

Sur les 4 échecs avec diff propre et tests existants préservés, 3181 tests existants réussissent. 36 nouveaux tests échouent sur 216.

| Verdict public | Trajectoires | Test en première moitié | Test final | Revue finale | Commit final | Appels médians |
|---|---:|---:|---:|---:|---:|---:|
| Réussite | 96 | 67 | 89 | 93 | 85 | 100 |
| Échec | 69 | 53 | 62 | 67 | 55 | 114 |

## Reprises diagnostiques sur eicrud, emplacement 52

| Version | Nouveaux | Existants | Diff en octets | Appels | Inférence USD | Verdict |
|---|---:|---:|---:|---:|---:|---|
| H107 | 0/14 | 168/168 | 0 | 275 | 0.08869 | diff vide |
| H112 | 0/14 | 168/168 | 0 | 469 | 0.18093 | diff vide |
| H113 | 10/14 | 168/168 | 21145 | 158 | 0.04136 | nouveaux tests incomplets |

## H114 expérimentale, premiers essais

1/11 verdicts enregistrés sur le tirage de 11/108 tâches. Les essais absents sont sans verdict dans ce relevé. Les reprises 52 sont exclues.

| Tâche | Nouveaux | Existants | Appels | Verdict |
|---|---:|---:|---:|---|
| clack-async-autocomplete-options | 65/82 | 643/643 | 111 | nouveaux tests incomplets |

H114 résout 0/1. Meilleure référence sur ces mêmes essais 1/1. Rang local 6/26 avec 20 autre(s) harnais à égalité.

## Clack, premier verdict H114

Sur le [même premier essai](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad), H107 réussit 66/82 nouveaux tests contre 65/82 pour H114. Les deux passent les 643 tests existants. H114 consomme 111 appels contre 234 et 0,04876 USD contre 0,11574 USD en inférence. La tâche reste en échec. Les 17 messages d’échec du vérificateur ont tous été classés par motif comme des écarts d’assertion. Ce classement ne donne pas les causes précises ni le nombre de défauts distincts.

H114 écrit encore à l’appel 98, inspecte Git à 101, présente un commit à 104 et lance une commande de test à 110. Le collecteur récupère un diff de 40 961 octets et un arbre propre. Deux des quatre fichiers ont un nom associé aux tests. Les 23 contrôles internes encore ouverts, dont 18 sur d’anciennes révisions, ne correspondent pas aux 17 assertions du vérificateur indépendant. Un commit tardif et des fichiers de tests ne suffisent donc pas à établir qu’un comportement est couvert.

## Comment lire les chiffres

- Les [165 trajectoires publiques](action-profile.csv) couvrent 11 tâches, cinq harnais et trois essais par tâche. Les colonnes finales comptent la présence d’une commande de test, d’une inspection Git ou d’un commit détecté au même tour que la dernière édition détectée ou après elle. Un tour regroupe des appels d’outils. Les [motifs](action_profile.py) peuvent manquer une action, ne vérifient ni sa réussite ni l’ordre au sein d’un tour. Ces observations corrélées ne démontrent aucune causalité.
- Une vérification tardive apparaît sur 89/96 réussites et 62/69 échecs. Sur les quatre échecs fonctionnels de Bird, le dernier appel ressemblant à un test est postérieur à la dernière écriture observée. Le contrôle doit donc mesurer aussi **ce que le test vérifie**. Sur les huit essais Bird, le drapeau interne `open_issue` est actif huit fois, réussites comprises. La présence d’une barre verticale touche 331 des 358 commandes détectées comme tests, dont les 88 des deux réussites. Elle peut faire partie d’un argument. Aucun de ces signaux n’est un verdict.
- [H113 sur eicrud](https://huggingface.co/jobs/adubrou/6b283152b24e6835cb5c8666) produit enfin un diff non vide. De H112 à H113, les appels passent de 469 à 158, soit 66 % de moins sur une seule reprise. Quatre nouveaux tests échouent encore. Leurs noms et erreurs exactes n’ont pas été conservés. [H114 sur la reprise](https://huggingface.co/jobs/adubrou/6b2835edb24e6835cb5c8a2a) reste séparée du premier essai. Les montants excluent la machine. Une reprise ne remplace jamais l’échec initial.
- Le [contrôle de l’évaluateur](audit110.md) vérifie que la référence réussit et que le diff vide échoue sur les 11 tâches. Les services sur la boucle locale sont autorisés et Internet est coupé dans la sandbox de l’agent. Les anciennes exécutions publiques peuvent différer. Le premier lancement de FastAPI a rencontré un refus Git sur le propriétaire du répertoire avant tout appel au modèle. Sa reprise travaille sur une copie dont la révision initiale est contrôlée.
- [Code H114 complet](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) · [3 613 tests](https://huggingface.co/jobs/adubrou/6b2834eab24e6835cb5c8938) · [Clack, Python, kgateway, Koota](https://huggingface.co/jobs/adubrou/6b2836c4b24e6835cb5c8aad) · [eicrud, Bandit, SQLite, Boa](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f5) · [FastAPI, Go, ofetch](https://huggingface.co/jobs/adubrou/6b2836c51ba84414f287f1f7) · [Reprise technique FastAPI](https://huggingface.co/jobs/adubrou/6b283706b24e6835cb5c8ac7). Chaque tâche dispose de son processus. Les verdicts arrivent séparément. Les données agrégées relevées après notation ne sont pas envoyées au modèle.

## Contrôle séparé de l’interface d’évaluation

Le processus hôte de la série H114 compte les jetons et impose l’alarme du banc. En revanche, il transmet à Bird uniquement la réponse et ses appels d’outils. Il omet les quantités de jetons et la valeur de l’échéance. Cela désactive les rappels liés au temps restant et empêche le recalage de la densité de contexte au fil des réponses. Le coût affiché par le compteur hôte reste disponible. On ne peut pas attribuer les échecs à ce défaut sans mesurer la différence.

Deux essais distincts sur eicrud, emplacement 32, gardent H114, la tâche, les options du modèle, l’alarme et le réseau identiques. Le [témoin](https://huggingface.co/jobs/adubrou/6b283971b24e6835cb5c8c6f) conserve l’ancienne interface. L’[autre essai](https://huggingface.co/jobs/adubrou/6b2839721ba84414f287f3a3) reçoit les compteurs d’usage et l’échéance monotone via [wire115.py](wire115.py). Aucune solution, sortie du vérificateur ou information de coût n’est transmise au modèle. Ce test des deux changements ensemble reste hors classement. Il ne permet pas de séparer leurs effets ou d’écarter la variabilité du modèle.

## Ce qui change

La [CLI 0.1.8](https://github.com/dubrouarthur/Bird-Harness/tree/88ce3ada58d69c83f445a581128355244291ddf3) reprend sur la base de production les corrections de remontée des échecs de tests avec `tail`, de rapprochement avec une relance directe et de détection des lectures répétées sans progression. Un rappel cible le contrôle en échec, incomplet ou obsolète. Il n’autorise aucune commande supplémentaire et n’effectue aucun commit automatique. [Vérification de la CLI et de l’installation](https://huggingface.co/jobs/adubrou/6b2834f0b24e6835cb5c893a) · 3 086 tests. Les mesures de la branche expérimentale complète ne sont pas des scores de la CLI.

[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/context/prompts/sections/static.py#L246-L264) demande de reproduire un défaut, d’emprunter le vrai chemin de code et de tester les limites. [Notre audit](errors113.md) compare aussi les statuts de processus de deux autres terminaux. L’expérience suivante distingue une suite qui passait déjà d’une preuve du changement demandé. Une commande et un nombre de tests identiques ne garantissent pas des assertions identiques. Il faut vérifier un exemple qui distingue les deux versions, puis une limite ou un cas négatif avec un résultat attendu observable.

Depuis ce dossier, exécuter `python -B causes114.py` pour recalculer les tableaux à partir des [verdicts locaux](receipts89.json), du tirage et des actions publiques. `python -B -m unittest test_causes114` contrôle également les correspondances entre les tâches, les essais et les verdicts.

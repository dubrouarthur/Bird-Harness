# Couverture de Bird sur Qwen4‑35B‑A3B

<!-- bird-progress -->
## Qwen4‑35B‑A3B · Classement et résultats

**DeepSeek-V4.1-Flash-1017 · OVHcloud** · Un essai par tâche. Taux de réussite puis coût moyen estimé de l’inférence par tâche en USD, hors hébergement. Chaque ligne retient les tâches notées pour les trois harnais.

#### Benchmark public

| Banc d’essai | Communes / prévues | Bird H162 | Bird H161 | mini-swe-agent 2.4.6 |
|---|:---:|:---:|:---:|:---:|
| [DeepSWE 1.1](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ds162.md) | 2/11 | **100,0 % (2/2)**<br>*3,746 $* | 50,0 % (1/2)<br>*4,678 $* | 50,0 % (1/2)<br>*3,181 $* |
| ↳ FastAPI | 3/3 verdicts | **Réussi** | Échec | **Réussi** |
| ↳ kgateway | 3/3 verdicts | **Réussi** | **Réussi** | Échec |
| ↳ Bandit | 2/3 verdicts | — | Échec | Échec |
| ↳ Clack | 1/3 verdicts | — | — | Échec |

— Sans verdict. Tirage de 11 tâches sur 108 (10,2 %).

#### Tests locaux avec les consignes de Bird

| Banc d’essai | Communes / prévues | Bird H162 | Bird H161 | mini-swe-agent 2.4.6 |
|---|:---:|:---:|:---:|:---:|
| [Git](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/local162.md) | 16/18 | **100,0 % (16/16)**<br>*0,029 $* | 93,8 % (15/16)<br>*0,031 $* | **100,0 % (16/16)**<br>*0,036 $* |
| [Python](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/local162.md) | 31/32 | 51,6 % (16/31)<br>*0,046 $* | **58,1 % (18/31)**<br>*0,061 $* | 54,8 % (17/31)<br>*0,039 $* |

Résultats expérimentaux. Git et Python utilisent les consignes propres à Bird. Pour DeepSWE, H162 et mini reçoivent les consignes et le schéma Bash de mini. Lors de cette ancienne expérience, la CLI utilisait H117. Aucun rang officiel.

[H162](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/port162.md) · [OpenHands vs mini](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/contrast162.md) · [Qwen4-35B-A3B](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/results.md)

<details><summary>Mesures précédentes et autres échantillons</summary>

**DeepSeek-V4.1-Flash-1017** · Tâches communes uniquement (bird-on et mini-on). Chaque case indique le taux de réussite et le coût moyen estimé de l’inférence par tâche en USD. Le meilleur score et le coût le plus bas figurent en gras.

| Banc d’essai | Paires notées / prévues | Bird H161 | mini-swe-agent v2.4.6 |
|---|:---:|:---:|:---:|
| [Git](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ovh161.md) | 16/18 | 93,8 % (15/16)<br>***0,031 $*** | **100,0 % (16/16)**<br>*0,036 $* |
| [Python](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ovh161.md) | 31/32 | **58,1 % (18/31)**<br>*0,061 $* | 54,8 % (17/31)<br>***0,039 $*** |
| [DeepSWE 1.1](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/ovh159/ds161.md) | 3/11 | 33,3 % (1/3)<br>*4,462 $* | 33,3 % (1/3)<br>***3,162 $*** |

Sur les 18 tâches Git synthétiques, Bird en a résolu **17/18** en **182 appels au modèle**. Petits échantillons. Aucun rang officiel.

</details>

![Révisions de Bird sur les 18 mêmes tâches Git · succès et appels au modèle](./ovh159/git161-fr.svg)

**[H159 · DeepSWE 1.1 · Qwen4-35B-A3B](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159)** · 11/108 tâches tirées (10,19 %). 7/11 notées. 0/7 résolues parmi les essais notés. Version expérimentale. Aucun rang officiel. [Courbe](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/progress.svg) · [Détail](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/results.md) · [Même fournisseur](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/provider.md) · [Terminal H160](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/diagnostic.md)

**DeepSeek V4.1 Flash · OVH.** Livraisons validées sur les mêmes tâches Git, appels entre parenthèses. H117 5/8 (164) · H156 5/8 (108) · H157 4/8 (81) · H158 5/8 (101) · mini* 7/8 (75). [* mini-swe-agent adapté. Hors Harness Hub. Coûts et exclusions](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157).

[DeepSWE · appels et échecs de livraison](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh157/deepswe.md) · [Essais Git précédents](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh155) · [Python](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh154)

### H147 · Qwen4-35B-A3B · Effort élevé

Premiers essais communs uniquement. Totaux H147 et écarts face à H117 puis H139. Inférence en USD hors hébergement et essais sans verdict. Aucun rang officiel.

| Banc | H147 notées | Communes | H117 | H139 | H147 | OpenHands SDK | Appels (Δ) | USD (Δ) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 8/87 (9,20%) | 8/87 | 3/8 | 3/8 | 2/8 | 4/8 | 685 (+119 / +277) | 0,2189 (+0,0750 / +0,0655) |
| DeepSWE 1.1 | 10/108 (9,26%) | 10/108 | 4/10 | 3/10 | 1/10 | 9/10 | 2323 (-366 / -194) | 0,9032 (-0,5640 / -0,2567) |

**Classement provisoire · 18/195 tâches communes.** Chaque banc pèse 50 %. Chaque version de Bird affronte séparément les mêmes 25 harnais publics. Pour classer les harnais publics, seule H147 représente Bird. = signale une égalité exacte.

| Harnais | Résolues | Macro | Rang local | Appels | Total USD |
|---|---:|---:|---:|---:|---:|
| H117 | 7/18 | 38,8 % | =23/26 | 3255 | 1,6112 |
| H139 | 6/18 | 33,8 % | 24/26 | 2925 | 1,3134 |
| H147 | 3/18 | 17,5 % | 26/26 | 3008 | 1,1222 |
| OpenHands SDK | 13/18 | 70,0 % | 2/26 | 1379 | 0,5353 |
| Qwen Code | 13/18 | 73,8 % | 1/26 | 1209 | 0,7602 |

Totaux sur ces premiers essais communs, hors hébergement. Les tarifs du fournisseur de Bird et ceux du Hub pour les autres harnais diffèrent. Sur DeepSWE, H147 a remis un correctif vide sur 3/10 tâches (974 appels inclus dans le total). [Comparaisons par paires et variabilité des essais](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/random20/method150.md)

H147 termine avec 18/195 tâches notées (9,23 %). Deux arrêts du fournisseur restent sans verdict. Leurs 0,0145 USD d’inférence observée sont exclus du tableau.

**Essais locaux sans verdict Qwen4.** [H148](https://github.com/dubrouarthur/Bird-Harness/blob/6b089ddc7ac13eaa645af39c02c534787c40cb2b/bench/campaign/random20/audit148.md) adapte les outils proposés après un refus. [H149](https://github.com/dubrouarthur/Bird-Harness/blob/29187f59dcaf67716c1d760c935850a15b142c1f/tests/test_behavior149.py) et [H150](https://github.com/dubrouarthur/Bird-Harness/blob/f20b4303762a328050f0947e8804df825c7d1d80/bench/campaign/random20/audit150.md) suivent les tests valides sur la dernière révision. [H151](https://github.com/dubrouarthur/Bird-Harness/blob/3d32e1ca9591c18f8b871e4fd694b34ea9d958ea/bench/campaign/random20/audit151.md) passe de 12 à 10 appels simulés sur un cas de test répété. Le cas reste sans solution. [H152](https://github.com/dubrouarthur/Bird-Harness/blob/297807a742b994800b8ddf0ce8e59ea9511e9146/bench/campaign/random20/audit152.md) laisse aboutir deux corrections programmées, avec deux appels de plus sur chacune des deux impasses. [216 trajectoires publiques sur six tâches](https://github.com/dubrouarthur/Bird-Harness/blob/main/bench/campaign/random20/actions152.md). H117 reste la version stable.

### Qwen4-35B-A3B · Effort élevé · 19 tâches communes

Comparaison locale avec 25 harnais publics. Sur les 20/195 tâches tirées (10,26 %), 19/195 (9,74 %) ont un premier verdict pour les trois versions. La tâche 3 est exclue pour tous. DeepSWE (10 tâches) et Terminal-Bench (9) pèsent chacun 50 %.

| Bird | Résolues | Macro | Rang local | Gains / pertes face à H117 | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 8/19 | 42,2 % | =16/26 | — | 3306 | 1,6348 |
| H120 | 4/19 | 21,7 % | 26/26 | 0 / 4 | 3261 | 1,2590 |
| H139 | 6/19 | 31,7 % | 24/26 | 2 / 4 | 3061 | 1,3553 |

**OpenHands SDK arrive en tête de cet échantillon avec 72,8 %.** Coûts des essais notés, hors hébergement. Bird n’a pas de rang officiel. [Contrôles locaux H145 et analyse des actions publiques](./random20/audit145.md).

[H147 · éditions successives](./random20/audit147.md) · 24 → 18 actions sur trois cas simulés en local. Témoin groupé inchangé à 12. Aucun score Qwen déduit.

[Six échecs DeepSWE](./random20/calls146-fr.svg) · 1 733 appels pour H139 et 814 pour OpenHands SDK. [Analyse des trajectoires et contrôles H146](./random20/audit146.md). H146 reste sans verdict Qwen.

### DeepSWE 1.1 · Résultats expérimentaux

[H126 et H124](./random20/audit126.md) · [720 trajectoires publiques](./random20/study121.md) · [Portée des tests](./random20/audit124.md) · [Mesures appariées](./random20/pairs121.md)

Qwen4-35B-A3B, effort élevé. Premiers essais notés. Le tirage fixe couvre 11/108 tâches (10,2 %). H115 est un diagnostic ciblé. Chaque ligne a son propre périmètre. Rang local de Bird face à 25 témoins sur les mêmes essais, hors classement officiel.

| Version | Notées | Couverture | Résolues | Rang local | Meilleur public | Appels | Modèle USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| [H114](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) | 11/11 | 10.2% | 1/11 | =25/26 | 10/11 | 3061 | 1.3407 |
| [H115](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) | 3/3 | 2.8% | 2/3 | =4/26 | 3/3 | 663 | 0.2543 |
| [H116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9) | 10/11 | 9.3% | 1/10 | =25/26 | 10/10 | 1821 | 0.7887 |
| [H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | 10/11 | 9.3% | 4/10 | =17/26 | 9/10 | 2689 | 1.4673 |
| [H118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) | 10/11 | 9.3% | 4/10 | =22/26 | 9/10 | 2438 | 1.0297 |
| [H119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) | 11/11 | 10.2% | 4/11 | 23/26 | 10/11 | 3288 | 1.6296 |
| [H120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | 11/11 | 10.2% | 1/11 | =25/26 | 10/11 | 3117 | 1.3502 |
| [H124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | 7/11 | 6.5% | 1/7 | =25/26 | 6/7 | 1302 | 0.6904 |
| [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | 10/11 | 9.3% | 3/10 | =23/26 | 9/10 | 2517 | 1.1599 |
| [H147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | 10/11 | 9.3% | 1/10 | =25/26 | 9/10 | 2323 | 0.9032 |

![Mêmes tâches, premiers essais · H86 0/7 · H117 4/7 · H118 4/7 · H119 2/7 · H120 1/7 · H124 1/7](./random20/paired119-fr.svg)

### Terminal-Bench 2.1 · Résultats expérimentaux

Internet autorisé. Premiers essais avec verdict sur le tirage fixe de 9 tâches sur 87. Le rang local provisoire porte sur les tâches notées de la ligne. Une égalité sur une seule tâche ne donne aucun classement général.

| Version | Notées | Couverture | Résolues | Rang local | Meilleur public | Appels | Modèle USD |
|---|---:|---:|---:|---:|---:|---:|---:|
| [H117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | 9/9 | 10.3% | 4/9 | =11/26 | 7/9 | 617 | 0.1676 |
| [H120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | 9/9 | 10.3% | 3/9 | =21/26 | 7/9 | 888 | 0.3380 |
| [H124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | 7/9 | 8.0% | 3/7 | =15/26 | 6/7 | 522 | 0.1716 |
| [H126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) | 2/9 | 2.3% | 2/2 | =1/26 | 2/2 | 117 | 0.0395 |
| [H139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | 9/9 | 10.3% | 3/9 | =21/26 | 7/9 | 544 | 0.1953 |
| [H147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | 8/9 | 9.2% | 2/8 | 25/26 | 7/8 | 685 | 0.2189 |

**H126 reste incomplète.** Seuls 2/20 premiers essais ont un verdict. [Interruption du fournisseur et tests H127–H128](./random20/audit126.md). Bird n’a pas de rang officiel.

**[Comparatif sur les 11 tâches](./random20/draw138-fr.svg)** · H119 en résout 4 en 3 288 appels, OpenHands SDK 10 en 1 336 appels. Jusqu’à H126, sur 14 lots, les essais interrompus représentent au moins 0,4702 USD d’inférence hors classement.

**[H139 · 19/20 tâches notées](./random20/audit144.md)** · 1,3553 USD sur les essais notés et 0,1273 USD pour 330 appels avant une erreur 401. Total d’inférence observé de 1,4826 USD hors hébergement. L’interruption reste sans note. H140 à H146 ont des tests locaux uniquement. H117 reste stable.

![Bird et H117 sur les mêmes premiers essais](./random20/progress141-fr.svg)

[Analyse H143](./random20/audit143.md) · [Simulation des lectures H139](./random20/audit139.md) · [Audit du code et des actions](./random20/audit141.md)

Études locales précédentes · [Régressions et journaux](./random20/audit131.md) · [Comparaison des lanceurs](./random20/audit133.md) · [Lecture et édition](./random20/audit135.md) · [Édition par ligne et mesure des tests](./random20/audit137.md) · [Exécution des tests](./random20/audit138.md)

### Chaque candidate face à H117 stable

Chaque ligne compare les mêmes premiers essais. Les scores indiquent les tâches résolues puis, pour DeepSWE, les nouveaux contrôles réussis. Les écarts sur les contrôles existants réussis et les appels sont calculés par rapport à H117. Une réussite partielle ne valide aucune tâche.

| Banc | Version | H117 | Candidate | Δ existants | Δ appels |
|---|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | H120 | 4/9 | 3/9 | — | +271 |
| Terminal-Bench 2.1 | H124 | 3/7 | 3/7 | — | +22 |
| Terminal-Bench 2.1 | H126 | 1/2 | 2/2 | — | -77 |
| Terminal-Bench 2.1 | H139 | 4/9 | 3/9 | — | -73 |
| Terminal-Bench 2.1 | H147 | 3/8 | 2/8 | — | +119 |
| DeepSWE 1.1 | H118 | 4/9 · 435/503 | 4/9 · 459/503 | 0 | +100 |
| DeepSWE 1.1 | H119 | 4/10 · 435/541 | 3/10 · 452/541 | -35 | -110 |
| DeepSWE 1.1 | H120 | 4/10 · 435/541 | 1/10 · 445/541 | +1 | -316 |
| DeepSWE 1.1 | H124 | 4/7 · 322/371 | 1/7 · 167/371 | +1 | +36 |
| DeepSWE 1.1 | H139 | 4/10 · 435/541 | 3/10 · 453/541 | 0 | -172 |
| DeepSWE 1.1 | H147 | 4/10 · 435/541 | 1/10 · 375/541 | +1 | -366 |

### Stabilité sur kgateway

Diagnostic choisi après le succès de H119 et les échecs de H117 et H120. Chaque cellule donne les contrôles nouveaux et existants réussis. Les répétitions ne modifient pas les rangs du premier essai. Un tiret indique un verdict absent.

| Version | Essai 1 | Essai 2 | Essai 3 | Résolus | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| H117 | 0/2 · 214/214 | 2/2 · 214/214 | 0/2 · 214/214 | 1/3 | 308 | 0.1053 |
| H119 | 2/2 · 214/214 | 0/2 · 214/214 | 2/2 · 214/214 | 2/3 | 443 | 0.1546 |
| H120 | 0/2 · 214/214 | 0/2 · 214/214 | 0/2 · 214/214 | 0/3 | 491 | 0.1621 |

[Étude des actions et comparaison des premiers essais](./random20/trace118.md) · [H107 et H114](./random20/matched118.svg)

[Verdicts par tâche et analyse de 165 trajectoires publiques](./random20/coverage116.md). Comparer les versions uniquement à tâches identiques. Les montants excluent la location des machines.

### DeepSWE 1.1 · Expérience H114

Premiers essais notés **11/11** sur le tirage de 11/108 (10,2 %). H107 et H114 ont 9 tâches comparables. [Verdicts et exclusions](./random20/diagnostic114.md). Les essais sans verdict et les reprises sont exclus.

| Même sélection | Résolues | Nouveaux tests | Appels | Inférence USD | Rang local |
|---|---:|---:|---:|---:|---:|
| H107 | 2/9 | 337/497 | 2758 | 1.2024 | =24/26 |
| H114 | 0/9 | 391/497 | 2457 | 1.1217 | 26/26 |

Meilleur résultat sur ces tâches **8/9** (openhands-sdk). Chaque version de Bird est comparée séparément aux 25 témoins publics. Bird passe par Pearl, le Hub par un serveur FP8 à révision fixe. Aucun rang officiel.

### Bird 107 · Premiers essais DeepSWE

Les 11 mêmes tâches que Bird 86. Seuls les verdicts indépendants comptent. Les différentes tentatives figurent à part. Ce sous-ensemble ne donne aucun rang officiel.

**Audit réseau.** Premiers essais bruts 2/10. La comparaison écarte ofetch et eicrud pour tous les harnais. La première sandbox bloquait le TCP local. Les tableaux et courbes historiques conservent les mesures d’origine, y compris les essais affectés. Les répétitions ne remplacent pas un échec initial.

| Notées | Couverture | Bird 107 | Bird 86 | Meilleur des 25 | Rang local · à égalité avec Bird 107 | Exclus ou sans verdict |
|---:|---:|---:|---:|---:|---:|---:|
| 9/11 | 9/108 · 8,3 % | 2/9 | 0/9 | 8/9 | 24/26 · 1/25 | 2 |

[Livraison, appels et 25 témoins appariés](./random20/audit110.md) · La seconde tentative Go échoue à 19/20 nouveaux tests après une première réussite. Bird 108 résout Python mais échoue sur Go et FastAPI. La reprise ofetch échoue avec 46/47 nouveaux tests et 13/13 anciens.

[Bird 111 · Expérience Go](./random20/audit110.md) · 20/20 nouveaux tests sans continuité, 19/20 avec. Ces deux essais restent hors de la comparaison classée. [Erreurs et Bird 113](./random20/errors113.md)

[H114 · Diagnostic et état des essais](./random20/diagnostic114.md) · Lors de la reprise distincte d’eicrud, H113 a livré un correctif et réussi 10/14 nouveaux tests et 168/168 tests existants. La tâche reste en échec.

## Qwen4-35B-A3B · Première tentative sur les 20 tâches tirées au sort

20/195 tâches (10,26 %) · 20/585 essais (3,42 %) par version affichée. Comparaison locale avec 25 harnais publics. Le score macro donne le même poids aux deux bancs. Fournisseurs différents. Hors classement officiel.

| Version | Banc | Tâches | Résolues | Score | Rang local | Meilleur public |
|---|---|---:|---:|---:|---:|---|
| Bird 86 | Terminal-Bench 2.1 | 9/87 | 5/9 | 55,6 % | =7/26 | qwen-code · 77,8 % |
| Bird 86 | DeepSWE 1.1 | 11/108 | 0/11 | 0,0 % | 26/26 | openhands-sdk · 90,9 % |
| Bird 86 | Macro | 20/195 | 5/20 | 27,8 % | 25/26 | openhands-sdk · 73,2 % |
| Bird 120 | Terminal-Bench 2.1 | 9/87 | 3/9 | 33,3 % | =21/26 | qwen-code · 77,8 % |
| Bird 120 | DeepSWE 1.1 | 11/108 | 1/11 | 9,1 % | =25/26 | openhands-sdk · 90,9 % |
| Bird 120 | Macro | 20/195 | 4/20 | 21,2 % | 26/26 | openhands-sdk · 73,2 % |

Bird 86 · 3527 appels au modèle · 1,2631 USD d’inférence pour ces 20 essais uniquement.
Bird 120 · 4005 appels au modèle · 1,6882 USD d’inférence pour ces 20 essais uniquement.

## Bird 86 → 87 · Essais appariés · Qwen4-35B-A3B

**18/195 tâches observées (9,23 %) · 3/195 complètes (1,54 %) · 24/585 essais par version.** Comparaison locale provisoire, hors classement officiel.

Le panel prévu compte 20 tâches et 3 essais par tâche. Les vérificateurs ont rendu 24/60 paires de verdicts, dont 3/20 tâches avec trois essais.

| Banc | Tâches | Bird 86 · score · rang | Bird 87 · score · rang | Meilleur score public ici |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 9/87 | 55,6 % · =6/26 | 33,3 % · =22/26 | 77,8 % |
| DeepSWE 1.1 | 9/108 | 0,0 % · =25/26 | 0,0 % · =25/26 | 88,9 % |
| Macro | 18/195 | 27,8 % · 25/26 | 16,7 % · 26/26 | 70,4 % |

Chaque version affronte 25 harnais publics sur les mêmes essais. = indique un ex æquo. 11 → 7 réussites. 2444 → 2636 appels. Fournisseur différent. Poids égal par tâche dans chaque banc.

[Résultats, ex æquo et coûts](./random20/paired88.md) · [Audit du code](./random20/competitors88.md) · [Livraison et difficulté DeepSWE](./random20/deepswe99.md) · [Rejeu des traces](./random20/trajectories100.md)

![Scores par banc et évolution sur DeepSWE](./random20/paired88.svg)

[Export du graphe Go](./random20/go102.svg) · Nouveaux tests réussis · Bird 99 0/20 · Bird 100 19/20 · Bird 101 0/20 · Bird 102 17/20 · Bird 105 19/20 · Bird 106 19/20 · Bird 107 20/20 · Bird 108 19/20 · Bird 109 18/20 · Bird 114 19/20 · Bird 115 20/20 · Bird 116 19/20 · Bird 117 20/20 · Bird 118 20/20 · Bird 119 20/20 · Bird 120 17/20 · Bird 124 17/20 · Bird 139 20/20 · Bird 147 0/20. Premiers essais entièrement réussis 6/19.

### Essais exploratoires · mesures brutes

Essais notés uniquement. Chaque ligne compare une version à Bird 86 et à 25 harnais sur ses propres essais. Rangs locaux avec ex æquo et poids égal par tâche. Les échantillons diffèrent. Le nombre de réussites porte sur les essais. Le pourcentage donne le même poids à chaque tâche, même répétée.

| Version | Banc | Tâches | Réussites | Appels | Bird 86 | Appels 86 | Rang local | Meilleur public |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/87 · 3.4% | 3/3 · 100.0% | 138 | 3/3 | 67 | =1/26 | 100.0% |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 2/108 · 1.9% | 0/3 · 0.0% | 1143 | 0/3 | 912 | =21/26 | 100.0% |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 390 | 0/2 | 267 | =19/26 | 100.0% |
| [Bird 91](https://github.com/dubrouarthur/Bird-Harness/tree/9f88e563bf97ce106d905b967e40f7829f5e9fda) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 501 | 0/2 | 403 | =21/26 | 100.0% |
| [Bird 92](https://github.com/dubrouarthur/Bird-Harness/tree/513b101a908ee91b6f16e16b575c9c25aa9c62d2) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1482 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 93](https://github.com/dubrouarthur/Bird-Harness/tree/67f5b41060133125ff333125caddb27a69e1d810) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 847 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | Terminal-Bench 2.1 | 3/87 · 3.4% | 2/3 · 66.7% | 87 | 3/3 | 67 | =3/26 | 100.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1062 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 95](https://github.com/dubrouarthur/Bird-Harness/tree/c5143475c6f02167c2ca53de2b032a7dbc8fa75a) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 565 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 96](https://github.com/dubrouarthur/Bird-Harness/tree/345f6785dd04d23f915d7413bd1d1b3430c13e19) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1084 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 97](https://github.com/dubrouarthur/Bird-Harness/tree/147aa007902fccfc2aa5ff9435998efcba2fff39) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1123 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 98](https://github.com/dubrouarthur/Bird-Harness/tree/08032bbd9790cb35d2ec58642a29fea3054fe1ed) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 452 | 0/1 | 41 | =6/26 | 100.0% |
| [Bird 99](https://github.com/dubrouarthur/Bird-Harness/tree/f4bca7d539e5dad64399cdb52cad5e0309eeab67) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 214 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 100](https://github.com/dubrouarthur/Bird-Harness/tree/dc5f01d93907b690c97b99af37446b1877ea8c12) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 1027 | 0/2 | 1090 | =24/26 | 100.0% |
| [Bird 101](https://github.com/dubrouarthur/Bird-Harness/tree/67c2b5a625f0d6a1d841a01b0ee56ecfd9eb9d9f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 39 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 102](https://github.com/dubrouarthur/Bird-Harness/tree/bfc9a958e6172aeb90321c9d9ff4611dc4b8992f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 108 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 105](https://github.com/dubrouarthur/Bird-Harness/tree/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 357 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 415 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | DeepSWE 1.1 | 11/108 · 10.2% | 2/13 · 13.6% | 3555 | — | — | 26/26 | 90.9% |
| [Bird 108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | DeepSWE 1.1 | 3/108 · 2.8% | 1/3 · 33.3% | 1033 | 0/3 | 1225 | =16/26 | 100.0% |
| [Bird 109](https://github.com/dubrouarthur/Bird-Harness/tree/1c32aec976f3f18f7216efee6cd9895c2d8d865e) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 117 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 112](https://github.com/dubrouarthur/Bird-Harness/tree/8f62021846584238496f84fe01b374a7e4b21ca4) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 469 | — | — | =18/26 | 100.0% |
| [Bird 113](https://github.com/dubrouarthur/Bird-Harness/tree/c54d7af927f25a40891dbd6c564c9d797e7f4f42) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 158 | — | — | =18/26 | 100.0% |
| [Bird 114](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) | DeepSWE 1.1 | 11/108 · 10.2% | 2/12 · 9.1% | 3384 | — | — | 26/26 | 90.9% |
| [Bird 115](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) | DeepSWE 1.1 | 3/108 · 2.8% | 2/3 · 66.7% | 663 | 0/3 | 1144 | =4/26 | 100.0% |
| [Bird 116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 1821 | 0/10 | 2928 | =25/26 | 100.0% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | Terminal-Bench 2.1 | 9/87 · 10.3% | 4/9 · 44.4% | 617 | 5/9 | 551 | =11/26 | 77.8% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | DeepSWE 1.1 | 10/108 · 9.3% | 5/12 · 43.3% | 2862 | — | — | =19/26 | 86.7% |
| [Bird 118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) | DeepSWE 1.1 | 10/108 · 9.3% | 4/10 · 40.0% | 2438 | 0/10 | 2844 | =22/26 | 90.0% |
| [Bird 119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) | DeepSWE 1.1 | 11/108 · 10.2% | 5/13 · 33.3% | 3611 | — | — | 23/26 | 87.9% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 888 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | DeepSWE 1.1 | 11/108 · 10.2% | 1/13 · 9.1% | 3373 | — | — | =25/26 | 87.9% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | Terminal-Bench 2.1 | 7/87 · 8.0% | 3/7 · 42.9% | 522 | 4/7 | 507 | =15/26 | 85.7% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | DeepSWE 1.1 | 7/108 · 6.5% | 1/7 · 14.3% | 1302 | 0/7 | 2146 | =25/26 | 85.7% |
| [Bird 126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) | Terminal-Bench 2.1 | 2/87 · 2.3% | 2/2 · 100.0% | 117 | 1/2 | 180 | =1/26 | 100.0% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 544 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | DeepSWE 1.1 | 10/108 · 9.3% | 3/10 · 30.0% | 2517 | 0/10 | 2671 | =23/26 | 90.0% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | Terminal-Bench 2.1 | 8/87 · 9.2% | 2/8 · 25.0% | 685 | 4/8 | 450 | 25/26 | 87.5% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 2323 | 0/10 | 2671 | =25/26 | 90.0% |

### DeepSWE · Trois tâches communes

Un essai par tâche. Les trois premières colonnes comptent les nouveaux tests réussis. Seule une tâche entièrement résolue rapporte un point au banc. Chaque ligne exige trois verdicts.

| Version | Koota | Clack | sqlite-utils | Tests existants | Diffs | Résolues | Appels | Modèle USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 0/38 | 0/82 | 53/60 | 1853/1853 | 1/3 | 0/3 | 444 | 0.1283 |
| Bird 87 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 405 | 0.1068 |
| Bird 92 | 0/38 | 0/82 | 0/60 | 1853/1853 | 1/3 | 0/3 | 893 | 0.2699 |
| Bird 93 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 555 | 0.1276 |
| Bird 94 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 404 | 0.1097 |
| Bird 95 | 0/38 | 73/82 | 0/60 | 1853/1853 | 2/3 | 0/3 | 565 | 0.2284 |
| Bird 96 | 31/38 | 81/82 | 50/60 | 1853/1853 | 3/3 | 0/3 | 1084 | 0.5276 |
| Bird 97 | 22/38 | 49/82 | 24/60 | 1827/1853 | 3/3 | 0/3 | 1123 | 0.5548 |
| Bird 107 | 0/38 | 66/82 | 51/60 | 1853/1853 | 3/3 | 0/3 | 1148 | 0.5130 |
| Bird 114 | 24/38 | 65/82 | 42/60 | 1853/1853 | 3/3 | 0/3 | 1126 | 0.6087 |
| Bird 116 | 0/38 | 81/82 | 57/60 | 1853/1853 | 3/3 | 0/3 | 636 | 0.2811 |
| Bird 117 | 0/38 | 38/82 | 54/60 | 1853/1853 | 2/3 | 0/3 | 1297 | 0.8458 |
| Bird 119 | 24/38 | 46/82 | 60/60 | 1827/1853 | 3/3 | 1/3 | 883 | 0.4217 |
| Bird 120 | 0/38 | 79/82 | 54/60 | 1853/1853 | 3/3 | 0/3 | 634 | 0.2806 |
| Bird 139 | 0/38 | 80/82 | 46/60 | 1853/1853 | 2/3 | 0/3 | 728 | 0.3810 |
| Bird 147 | 0/38 | 63/82 | 59/60 | 1853/1853 | 2/3 | 0/3 | 1034 | 0.4202 |

### Bird 79 · résultats partiels

| Banc | Verdicts | Bird 79 | Rang local | Tâches avec 3 verdicts |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/27 | 3/5 | 4/26 · 9 ex æquo | 0/87 |
| DeepSWE 1.1 | 5/33 | 0/5 | 25/26 · 2 ex æquo | 0/108 |

[10/60 essais notés](./random20/sessions81.md) · Rang local moyen des deux bancs 24/26. Sur 10 essais communs, Bird 52 en réussit 3 et Bird 79 en réussit 3. Appels modèle 567 → 1847. 3 incidents exclus. Aucun rang officiel.

| Rang local | Harnais · essais communs | Score | Appels |
|---:|---|---:|---:|
| 1 | codex, openhands-sdk | 80% | 737–818 |
| 3 | goose, openclaw, qwen-code, reasonix | 70% | 665–778 |
| 24 | **Bird 79**, zcode | 30% | 975–1847 |

Dix premières tentatives, cinq par banc. Fourchette des appels par groupe d’ex æquo. Fournisseur différent pour Bird. Couverture de 10/195 tâches (5,13 %) et 10/585 essais (1,71 %).

### [Bird 85 → 86 · diagnostics appariés](./random20/feedback84/)

![Cas vérifiés par version sur deux séries distinctes](./random20/feedback84/versions-fr.svg)

| Série | Bird | Vérifiés | Vérifiés sans refus | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|
| [Nouveaux cas](./random20/feedback84/lookup86.csv) | 85 | 33/36 | 33/36 | 131 | 0.00971 |
| [Nouveaux cas](./random20/feedback84/lookup86.csv) | 86 | 36/36 | 34/36 | 118 | 0.00823 |
| [Leurres et modifications](./random20/feedback84/stress86.csv) | 85 | 31/36 | 31/36 | 145 | 0.01091 |
| [Leurres et modifications](./random20/feedback84/stress86.csv) | 86 | 36/36 | 36/36 | 111 | 0.00852 |

Tests synthétiques avec Qwen4‑35B‑A3B élevé. Trois gabarits, un essai par cas. Aucun rang officiel pour la 86. AskBird utilise la mise à jour de la recherche.

### [Bird 82 → 84 · contrôles internes](./random20/feedback84/)

| Bird | Vérifiés / 36 | Lecture | JSON | Python | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| 82 | 24/36 | 0/12 | 12/12 | 12/12 | 214 | 0.01701 |
| 83 | 26/36 | 3/12 | 11/12 | 12/12 | 170 | 0.01311 |
| 84 | 28/36 | 4/12 | 12/12 | 12/12 | 154 | 0.01273 |

Qwen4‑35B‑A3B élevé. Trois familles synthétiques, un essai par cas. Aucun score Hub ni déploiement en production.

[Bird 84 → 85 · tâches Git isolées](./random20/feedback84/git85.csv) · Commits corrects 12/12 → 12/12 · Terminés en 18 appels maximum 10/12 → 10/12 · Appels 194 → 179. Test synthétique distinct.

### Bird 52 · évaluation aléatoire

| Banc | Tirage | Tâches couvertes | Essais notés | Bird | Rang | Meilleur sur le tirage |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 9/87 · 10,34 % | 8/87 · 9,20 % | 26/27 | 11/26 · 42,31 % | Bornes 17–19/26 | Cline, goose · 66,67 % |
| DeepSWE 1.1 | 11/108 · 10,19 % | 9/108 · 8,33 % | 31/33 | 0/31 · 0,00 % | Place fixée · 26/26 | DeepSeek Harness · 72,73 % |
| **Ensemble** | 20/195 · 10,26 % | 17/195 · 8,72 % | 57/60 | — | Place fixée · 26/26 | goose · 65,15 % |

Les bornes indiquent les places possibles si tous les essais manquants réussissent ou échouent. Elles ne prédisent aucun rang. Chaque référence a trois essais par tâche.

Trois verdicts, échecs compris, rendent une tâche comparable. Un score final exige 60 verdicts. Chaque banc pèse 50 % du score final. Série close à 57/60 verdicts. [Incidents techniques](./random20/incidents52.csv) · 20 reprises, 3 verdicts manquants après interruption du contrôleur. Aucune nouvelle tentative prévue. Les coûts d’inférence restent incomplets. Aucun classement par coût ou score combiné.

[Comparaison](./random20/scores.md) · [Audit Git et variantes](./random20/experiments.md) · [Tirage figé](./random20/) · [Tirage élargi](./random40/) · [Essais Bird 52](./random20/trials52.csv) · Mesures indépendantes sur Hugging Face. Aucun rang officiel.

**Bird 35 → 52 à essais identiques**

| Banc | Réussis | Gagnés | Perdus | Inférence par réussite en USD |
|---|---:|---:|---:|---:|
| Terminal-Bench | 12/25 → 10/25 | 3 | 5 | 0,0595 → 0,0630 |
| DeepSWE | 1/31 → 0/31 | 0 | 1 | 2,1281 → — |

Même tâche et même numéro d’essai, avec deux verdicts. Le coût inclut les échecs et exclut l’hébergement et les incidents. Un tiret indique zéro réussite ou une facture en attente.

Sur les 16 tâches avec trois verdicts par version, la moyenne des deux bancs de Bird 35 à 52 passe de 28,04 % · 26/26 à 19,05 % · 26/26. Meilleure référence sur ces tâches · DeepSeek Harness 67,99 %. Seul ce diagnostic écarte les tâches incomplètes.

[Trois réussites sur trois](./random20/scores.md#regularite) · Bird 35 → 52 · 14,29 % → 7,14 %. Le score moyen varie de -8,99 points, avec un intervalle à 95 % de -20,90 à +2,38 points.

[Difficulté DeepSWE](./rotation/difficulty.md) · Bird 52 obtient 0/31, avec deux incidents. Les 25 harnais du Hub obtiennent 52,97 % sur ces 11 tâches et 51,99 % sur les 108. [Huit harnais, 264 journaux publics](./random20/sessions76.md) · [Hors ligne, 77 → 78](./random20/sessions78.md) · 123 → 10 requêtes simulées sur une boucle de recherche. [Hors ligne, 78 → 79](./random20/sessions79.md) · 27,26 % de jetons d’entrée estimés en moins sur 12 parcours scriptés. Aucun nouveau score Qwen.

[Expériences 72 et 73](./random20/sessions73.md) · Qwen réussit les trois contrôles Git synthétiques en 42 appels. En simulation, Bird 73 reconnaît 5/5 bilans positifs, contre 0/5 auparavant. Le classement reste inchangé.

[Même poids par tâche](./random20/method72.md) · Terminal 40,74 % sur 9 tâches, DeepSWE 0 % sur 11. Macro descriptive 20,37 % avec essais manquants. Bird 52 obtient 19,05 % sur les 16 tâches complètes communes. Aucun rang officiel. Le prototype 72 est évalué séparément.

[Hors ligne · 70 → 71](./random20/idle-review.md) · Cinq rappels ciblés en simulation. [Tests Git fixes](./random20/controls71.csv) · 32/32 décisions de branche inchangées. [69 → 70](./random20/read-index.md) · 7,20 % de jetons d’entrée en moins sur 444 envois comparés localement. Aucun nouveau verdict Qwen.

[Vérification · 67 → 68 → 69](./random20/verification.md) · Sur 12 corrections partielles simulées, les affirmations sans réserve passent de 8 à 4 puis 4. Les trois versions livrent encore 8/12 corrections partielles. Aucun nouveau score Qwen.

[Livraison DeepSWE](./random20/delivery-comparison.md) · Sur neuf tâches complètes, Bird 52 réussit 0/27 essais (26/26), DeepSeek Harness 20/27. Comparaison locale.

[Pilotes Qwen hors tirage](./random20/pilot-comparison.md) · Bird 52 et 57 réussissent chacun 0/3 essais DeepSWE comparables. L’inférence passe de 0,0365 à 0,6676 USD. Trois autres essais de la 57 sont restés sans verdict.

[Contrôles Git avec Qwen · 58 → 67](./random20/pilot-comparison.md) · 3/3 → 3/3, 52 → 47 appels sur trois tâches synthétiques. [Tests hors ligne et limites](./random20/experiments.md). Les quatre essais DeepSWE interrompus des versions 58 et 67 restent sans verdict.

### Pilote de développement · mêmes tâches pour les deux versions

| Bird | Part du terminal | Part du total | Réussis | Score | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|---:|
| 0.1.3 | 8/87 · 9,20 % | 8/195 · 4,10 % | 17/24 | 70,8 % | 714 | 0,31140 |
| 0.1.4 | 8/87 · 9,20 % | 8/195 · 4,10 % | 18/24 | 75,0 % | 557 | 0,28008 |

Seuls les montants confirmés sont affichés. Réserves sur les requêtes à l’échéance · 0.1.3 · 0,17 USD, 0.1.4 · 0,17 USD. Classements de coût suspendus.

[Détails et positions](./round35/expanded.md) · Trois essais par tâche. Le pilote et le tirage aléatoire sont distincts.

### Évolution sur trois tâches communes

![Scores et positions](./trends/score-fr.svg)

Neuf essais locaux par point. La sélection reprend les trois tâches communes aux séries représentées. L’indice 70/30 utilise les mêmes 25 références publiques. Les limites de sortie ont changé en série 34. Les indices manquants restent vides.

[Toutes les itérations](./trends/history.md) · [Données](./trends/fixed_score.csv) · [Résultats Office](./trends/README.md) · [Comparaison Harness Hub](./twelve/leaderboard.md)

<details><summary>Pilote sur quatre tâches et anciens classements</summary>

**Stable → Bird 35 · 8/12 → 10/12.** Quatre tâches × trois essais par version. 421 → 264 appels, 0,2011 → 0,1305 USD au total par version. [Pilote et positions](./round35/report.md).

| Pilote local · 4 tâches | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 25,0 % | =24/26 | 75,0 % | =4/26 | 100,0 % · Copilot CLI, ZCode, mini-swe-agent |
| USD simulés/essai | 0,00512 | 25/26 | 0,00326 | 18/26 | 0,00163 · pi |
| USD simulés/réussite | 0,00768 | 26/26 | 0,00391 | 17/26 | 0,00177 · pi |
| Indice simulé 70/30 | 56,19 | 26/26 | 73,29 | 15/26 | 94,17 · pi |
| Appels/essai | 35,1 | 26/26 | 22,0 | 25/26 | 8,9 · Crush |
| Secondes/essai | 219,0 | 10/26 | 143,0 | 2/26 | 142,7 · oppi |

Chaque version de Bird est comparée séparément à 25 résultats publics. = indique une égalité. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel de Bird.**

[9 exports Office](./round35/office/README.md) · [16 défauts de reprise simulés](./round35/concurrency/README.md) · [Expériences Git et nouvelles tentatives](./round35/followup.md). Évaluations distinctes.

**Bird 33 → 34 · 23/27 → 22/27** sur 9 tâches communes au terminal, 694 → 1190 appels. Contrôles locaux sur dépôts 0/8. Candidat écarté. [Résultats, positions et exclusions](./round34/report.md).

**Bird 33 · 24/36 en local (66,7 %).** Copilot CLI, mini-swe-agent obtiennent chacun 29/36 sur les mêmes 12 tâches Terminal-Bench sous Harbor. Bird totalise 5 réussites de moins. Facture locale de **0,02161 USD par essai**.

| 12 tâches de terminal | Bird 33 · local | Position¹ | Meilleure des 25 références · Harbor |
|---|---:|---:|---|
| Résolution | **24/36** | =14/26 | 29/36 · Copilot CLI, mini-swe-agent |
| Trois réussites sur trois | **50,0 %** | =11/26 | 75,0 % · Copilot CLI |
| Global 70/30² | **71,09** | 13/26 | 88,58 · Copilot CLI |
| USD par essai² | **0,00623** | 8/26 | 0,00273 · Mistral Vibe |
| USD par réussite² | **0,00934** | 7/26 | 0,00546 · Mistral Vibe |
| Appels par essai | **31,2** | 26/26 | 12,1 · Mistral Vibe |
| Secondes par essai³ | **274,0** | 1/26 | 328,2 · Copilot CLI |

¹ Position indicative de Bird parmi 25 résultats publics sur les mêmes tâches. = signale une égalité exacte. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel pour Bird.**

² [Simulation aux tarifs du classement](./next24/comparison.md) sur les volumes de Bird. L’indice 70/30 est normalisé sur ces 26 observations. ³ Les machines et le chronométrage diffèrent. Aucun avantage de vitesse démontré.

[Quelle cible pour passer devant ?](./round34/frontier.md) Avec le coût simulé de Bird 33, il faudrait 32/36 sur ce panel. Avec 30/36, viser moins de 0,00504 USD par essai. [21 scénarios Git synthétiques](./round34/delivery/README.md) vérifient le correcteur séparément.

[Expérience 35 · trouver les tests manquants](./round35/contrast/README.md) Deux entrées distinguent trois paires de correctifs sur des cas synthétiques. Aucun score modèle.

<details><summary>Classement complet Harness Hub · 195 tâches</summary>

| Harness Hub · 195 tâches | Bird | Meilleure valeur observée | Harnais |
|---|---|---:|---|
| Résolution | Non classé | 61,86 % | Claude Code |
| Global 70/30 | Non classé | 93,08 | mini-swe-agent |
| Coût par essai | Non mesuré | 0,01945 USD | pi |

Effort élevé · 585 essais par harnais · 18 ex æquo dans le premier groupe de résolution · 0.1.19.

</details>

| Bird · essais locaux | Réussis | Total USD | Secondes/essai |
|---|---:|---:|---:|
| 32 · six communes | 17/18 | 0,23658 | 191,5 |
| 33 · six communes | 15/18 | 0,20111 | 151,7 |
| 33 · six ajouts | 9/18 | 0,57675 | 396,3 |
| **33 · douze tâches** | 24/36 | 0,77786 | 274,0 |

**Panel élargi à 24 tâches.** OpenHands SDK obtient le meilleur total observé sur cette sélection Terminal-Bench et DeepSWE avec 56/72. Bird n’a pas encore de résultat comparable sur 72 essais.

La CLI 0.1.6 signale les régressions après modification et limite l’identité Git temporaire aux commits demandés dans les dépôts isolés. La série 35 évalue la 0.1.4. La 0.1.6 reste sans classement.

[25 harnais et scores par tâche](./twelve/leaderboard.md) · [Courbes par benchmark](./trends/README.md) · [24 tâches et 25 harnais](./next24/comparison.md) · [Itération 34](./diagnostics34/README.md) · [Coûts et méthode](./twelve/README.md) · [36 essais](./twelve/trials.csv) · [Correction Git](./git-review/README.md) · [Historique et bureautique](./README.md)


</details>

![Qwen4-35B-A3B · 32 → 33](twelve/progress.svg)

L’indice local 70/30 est renormalisé sur chaque paire, avec les tâches communes uniquement. Les valeurs de deux paires différentes ne se comparent pas directement.

## Terminal-Bench 2.1 · Six tâches en local · #27 → #32

Sur quatre tâches communes avec Qwen4-35B-A3B en effort élevé, Bird passe de 10/12 à 11/12. Le coût augmente de 0.10283 à 0.21588 USD. Deux tâches plus faciles ajoutent 6/6, soit 17/18 au total. Indice local 70/30 de 93,64 à 84,29. Candidat gardé en évaluation. Aucun rang officiel.

[Coûts et méthode](./six_tasks/README.md) · [CSV 32](./six_tasks/trials.csv) · [Avertissements de sélection dans pytest, 8/36 → 36/36](./six_tasks/selection/README.md) · [6 → 12 → 195](./doubling.md)

![Six tâches en local · Qwen4-35B-A3B](./six_tasks/progress.svg)

### Terminal-Bench 2.1 · comparaison locale · #26 → #27

Qwen4-35B-A3B · 4 tâches × 3 tentatives par version. 9/12 → 10/12 après correction du vérificateur. Coût total 0.14005 → 0.10283 USD. Aucun rang officiel.

[Coûts et méthode](./repetitions.md) · [CSV 26](./three26.csv) · [CSV 27](./three27.csv) · [Essais longs](./long-runs.md)

### Vérification de la version livrée · #30 → #31

21/66 → 66/66 sur 22 scénarios avec pytest, unittest et Node.js. Les cas non résolus passés sous silence passent de 30 à 0. Les deux versions acceptent les 21 résultats valides. Le nombre de tests lancés passe de 117 à 96. Les lectures finales portent les appels à la sandbox de 237 à 240. Réponses prédéfinies, sans inférence ni dépense HF supplémentaire.

[Protocole, données et limites](./scope/README.md)

![Vérification de la version livrée · 21/66 → 66/66](./scope/scope.svg)

### Livraison des modifications Git · #29 → #30

Bird passe de 8/34 à 34/34 sur des scénarios prédéfinis avec Git et Python réels. Les commits demandés passent de 4/24 à 24/24. Aucune des deux versions ne fait de commit dans les huit cas interdits. Le nombre de tours simulés passe de 236 à 260. Les 66 contrôles précédents restent au vert. Aucun nouvel essai du modèle ni coût HF.

[Scénarios, données et reproduction](./delivery/README.md)

![Livraison des modifications Git · 8/34 → 34/34](./delivery/delivery.svg)

### Verdicts sur les tests · #28 → #29

Sur les 66 mêmes contrôles de développement, Bird passe de 56 à 66 décisions correctes. Les 18 ajouts couvrent huit exécutions enregistrées de Jest et Vitest et dix exemples construits. Aucune nouvelle mesure Qwen ni dépense HF.

[Bilans enregistrés, cas et limites](./guards/runners.md)

![Verdicts sur les tests · 8/18 → 18/18](./guards/runners.svg)

### Contrôles ciblés · #27 → #28

Le ciblage des lignes passe de 12/30 à 30/30 et les décisions sur les tests de 9/18 à 18/18. Ces cas synthétiques reproduisent deux défauts connus. Aucun nouvel essai de modèle ni coût HF.

[Méthode, données et limites](./guards/README.md)

![Contrôles ciblés · 21/48 → 48/48](./guards/comparison.svg)

### Résultats locaux · Qwen4-35B-A3B · #22

![Périmètres fixes · Code #20 8/18 · Office #22 14/24](./progress.svg)

Le panel de code #21 couvre 34/195 tâches. Un tiret indique une mesure non comparable ou en attente. Le graphique conserve les 18 mêmes tâches de terminal et les 8 mêmes demandes Office, avec respectivement un et trois essais par demande. Les deux références proviennent de séries distinctes. Aucun rang officiel sur Harness Hub.

| Série | Code | PPTX | Word | Office | USD / fichier tenté | Office 70/30 |
|---|---:|---:|---:|---:|---:|---:|
| Base | 8/18 | 8/12 | 6/12 | 14/24 | 0.002398 | 96.95 |
| #20 | 8/18 | 7/12 | 6/12 | 13/24 | 0.002705 | 88.90 |
| #21 | — | 5/12 | 7/12 | 12/24 | 0.002154 | 90.00 |
| #22 | — | 8/12 | 6/12 | 14/24 | 0.002407 | 96.85 |

La référence du code est 67378cc et celle des documents est la série 2 standard. L’indice Office relatif additionne 70 × taux de réussite / meilleur taux et 30 × coût minimal / coût par essai. Il varie avec les séries incluses. Les contrôles natifs déterminent le score. Les PDF sont vérifiés séparément. Le temps local varie avec la charge. Une seule exécution de code par tâche ne permet pas de conclure à un gain général.

[Rectificatif sur la préparation des tests et historique des corrections](corrections.md)

### Itération 20

[Essais de code](round20.csv) · [Fichiers Office](../quality/round20/README.md)

35/195 tâches abordées. 12/26 essais de code réussis avec vérification locale, 11 diagnostics hors score et 1 incident technique. Coût des deux séries publiées, réserves incluses, 0.62064 USD. Tests annexes exclus.

Panel complet.

| Version | Réussites | Taux | Sorties vides | USD / essai | USD / réussite | s / essai | Appels / essai | Jetons / essai |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 8/18 | 44,4 % | 4 | 0,01302 | 0,02930 | 228,7 | 24,0 | 245 862 |
| #20 | 8/18 | 44,4 % | 5 | 0,01439 | 0,03237 | 248,2 | 24,4 | 274 477 |

Évolution sur les 18 tâches communes de code, +0.0 points. Gains sur cancel-async-tasks. Reculs sur largest-eigenval. Test exact de McNemar bilatéral, p = 1.000.

### Itération 21

[Essais de code](round21.csv) · [Fichiers Office](../quality/round21/README.md)

34/195 tâches abordées. 9/25 essais de code réussis avec vérification locale, 11 diagnostics hors score et 2 incidents techniques. Coût des deux séries publiées, réserves incluses, 0.54978 USD. Tests annexes exclus.

Panel incomplet. Tâches exclues des deux côtés pour incident technique, largest-eigenval. Pas de taux sur 18 pour ce candidat.

| Version | Réussites | Taux | Sorties vides | USD / essai | USD / réussite | s / essai | Appels / essai | Jetons / essai |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| #20 | 8/17 | 47,1 % | 5 | 0,01432 | 0,03042 | 246,7 | 23,1 | 260 176 |
| #21 | 7/17 | 41,2 % | 4 | 0,01237 | 0,03003 | 443,3 | 22,4 | 234 230 |

Évolution sur les 17 tâches communes de code, -5.9 points. Gains sur aucune tâche. Reculs sur sqlite-db-truncate. Test exact de McNemar bilatéral, p = 1.000.

### Itération 22 · Office

[Essais, coût et limites](../quality/round22/README.md). Aucune note sur les 18 tâches fixes dans cette ligne.

Recalculer le suivi avec `python -B publish_results.py` depuis ce dossier.

[Audit du barème documentaire](./../quality/audit/README.md)

[Itération 26 · retour des lignes modifiées](./edits/README.md)
<!-- /bird-progress -->

Une tâche correspond à une demande distincte. Un essai correspond à une exécution sur cette demande. Les redémarrages et les appels au modèle restent dans le même essai. Bird n’a pas de rang dans Harness Leaderboard 0.1.19.

## Versions évaluées et version distribuée

La [série 31](scope/README.md) reste distribuée à l’issue du [test de la série 32](six_tasks/README.md). Le nouveau candidat gagne un essai sur douze, mais sa consommation augmente et l’indice relatif baisse. Ses corrections de vérification ont été isolées et restent en évaluation. Le [plan de doublement](doubling.md) conserve un historique séparé des essais à trois répétitions.

La révision [5933523](https://github.com/dubrouarthur/Bird-Harness/tree/5933523e80c1addb174253170b4f7cbaa39570e2) ajoute le contrôle de progression sous supervision externe. Voir la [comparaison avec la version précédente](repetitions.md). Le client web garde ses protections habituelles. Les numéros de ligne sont produits dans les deux éditions depuis la série 26.

La révision [a22fd01](https://github.com/dubrouarthur/Bird-Harness/tree/a22fd017ac142fec4192d1ac3a0389e3611f6b77) isole le [retour d’édition](edits/README.md) du candidat 23 sans ajouter sa règle d’inférence Git. Les effets sur le classement ne sont pas établis.

La révision [4d6ab47](https://github.com/dubrouarthur/Bird-Harness/tree/4d6ab47f3f70affaa8507d8c44094a288bf68ee5) conserve les consignes et les outils de 1da7f30. Elle reprend la durée déclarée de l’itération 22 et l’option de vérification Git explicite. Les candidats 20 et [21](https://github.com/dubrouarthur/Bird-Harness/tree/2aa1d6956af362ad4e7b0d86b20b6e64d6e7781b) sont des expériences. Leurs mesures sont conservées même quand les résultats reculent.

[Limites observées chez les meilleurs harnais, 2 340 essais publics et test de sorties longues](limits.md)

## Ce que les essais ont changé

Le [candidat 20](https://github.com/dubrouarthur/Bird-Harness/tree/34121b67c39f3e5243f89580ce9c8f3da416a1d4) a ajouté un rappel sur les dernières commandes disponibles et une tentative supplémentaire après deux sorties vides à la limite du modèle. La troisième tentative échoue sur les trois cas concernés. Elle est retirée du candidat suivant. La baisse sur le panel fixe provient de `largest-eigenval`. Une exécution par tâche ne permet pas de l’attribuer à un changement précis.

Les extensions utilisent les mêmes limites. Les tests publics s’exécutent contre un instantané figé dans des conteneurs adaptés au mode hors ligne. Les images diffèrent des images officielles. La compilation de pMARS utilise des sources déjà présentes dans le conteneur. Les différences de dépendances peuvent influer sur les résultats. Les demandes DeepSWE servent uniquement à vérifier le transfert de changements Git. Leurs tests de base et nos sondes fonctionnelles ne donnent aucun point de classement.

## Comment comparer les modifications séparément

| Mesure locale | Avant | Candidat | Portée du test |
|---|---:|---:|---|
| Contenu et chemin du commit | 15/17 | 17/17 | Chemin et texte à vérifier fournis explicitement |
| Position ou indication de troncature après édition | 2/6 | 6/6 | Fragments numérotés et plafonnés à 800 caractères |
| Retour de texte voisin sur ces six cas | 2 | 0 | Deux refus d’édition |
| Exactitude du fichier après édition | 6/6 | 6/6 | Comparaison du contenu final |
| Commande de 60 s admissible dans les cas simulés | 0/4 | 4/4 | Tour de 420 s, démarrage après 144,6 à 275 s |

La prévisualisation des fragments reste expérimentale. Le test Git avec contrat donne au contrôleur une contrainte structurée. Sans celle-ci, 2 faux positifs persistent et le résultat est 15/17. Le scénario de branche divergente utilise un message de commit distinct pour éviter deux commits identiques dans la même seconde. Les essais de temps simulent une horloge et ne mesurent pas la latence du modèle. La durée réservée passe de 310 à 70 secondes pour la commande par défaut, marge incluse. Les délais explicitement demandés et les autres exécuteurs restent inchangés.

Ces mesures portent sur les outils. Une amélioration sur une de ces lignes ne vaut pas une tâche de programmation résolue. Les changements de consigne Office et de reprise sont évalués séparément. Les données de ces essais ne constituent pas une annonce de mise en production.

## Référence historique du 19 décembre 2026

Le [candidat testé](https://github.com/dubrouarthur/Bird-Harness/tree/67378cc01e65be763d7df1c9403cbc55dd5d99c7) a abordé **20 tâches distinctes sur 195** (10,3 %), dont 14 du pilote. Sur les 22 essais, 18 ont reçu une note locale et quatre servent à diagnostiquer la livraison Git sur deux tâches DeepSWE. Les 175 autres tâches restent à essayer. Aucun essai officiel de Bird ne figure dans ces chiffres.

![Sur les mêmes 18 tâches, Bird réussit 8 essais sur 18, Codex et Kimi Code 42 sur 54 chacun](terminal.svg)

Sur les dix échecs de Bird, quatre essais ont fini sans sortie du modèle, un a épuisé ses étapes et cinq ont donné une réponse qui échoue aux tests. Les 18 essais représentent 432 appels. Le coût estimé de ces 18 essais atteint 0,2344 USD, et celui des 22 essais atteint 0,3186 USD, réserves comprises. Les compteurs locaux diffèrent de ceux du proxy officiel.

Le fournisseur pearl-research sert Qwen4‑35B‑A3B annoncé en FP8, en effort élevé. Bird a disposé de 48 étapes, de 16 384 jetons de sortie par génération et de 1 200 secondes par essai. Les environnements Docker locaux utilisent des dépendances adaptées au mode hors ligne. Les tests Terminal-Bench sont lancés directement après gel des entrées. Les logiciels installés peuvent différer, notamment Rust et bc. Ces résultats ne permettent ni de conclure à un progrès sur la série précédente ni de classer Bird.

[Essais du candidat](trials.csv) · [Empreintes des fichiers](candidate-files.json) · [Autres variantes locales](other-local.csv) · [Recréer le graphique](plot.py)

Les changements ultérieurs de [fbb019d](https://github.com/dubrouarthur/Bird-Harness/commit/fbb019d) ont été testés sur les contrôles Git et Office ci-dessous. Les 22 essais avec modèle n’ont pas été rejoués sur cette révision.

## Périmètre du classement

| Périmètre | Terminal-Bench 2.1 | DeepSWE 1.1 | Tâches | Trajectoires par harnais et réglage |
|---|---:|---:|---:|---:|
| Test de démarrage | 3 | 3 | 6 | 6 |
| Pilote | 50 | 48 | 98 | 98 |
| Classement | 87 | 108 | 195 | 585 |

Le classement complet demande trois essais par tâche. Les deux bancs pèsent chacun la moitié de la performance agrégée. On ne peut donc pas estimer le score officiel en divisant simplement les réussites par 585. Le pilote comporte 15 tâches Go, 13 Python, 16 TypeScript, 2 JavaScript et 2 Rust sur DeepSWE. Les deux premiers essais de développement sur dépôts concernent uniquement Python.

[Configuration](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/config.py#L140) · [Manifestes](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/benchmarks.json) · [Index 0.1.19](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/index.json)

### Comparer aux 25 harnais

Chaque cellule des deux CSV indique le nombre de réussites sur trois essais publics avec Qwen4‑35B‑A3B‑FP8 en effort élevé. Les 50 fichiers sources sont contrôlés par les empreintes de l’index. Ils contiennent 14 625 verdicts notés. Le modèle Bird ne reçoit ni les réponses ni ces données de référence.

| Référence publique | [Terminal-Bench](qwen-terminal-bench-2.1.csv) | [DeepSWE](qwen-deep-swe.csv) | Moyenne des deux taux |
|---|---:|---:|---:|
| Claude Code | 165/261 | 196/324 | 61,86 % |
| OpenHands SDK | 173/261 | 184/324 | 61,54 % |
| DeepSeek Harness | 155/261 | 197/324 | 60,09 % |
| Codex | 180/261 | 144/324 | 56,70 % |

Les 25 harnais totalisent 4 076 réussites sur 6 525 essais Terminal-Bench et 4 211 sur 8 100 DeepSWE. Tomlkit est une tâche de développement relativement accessible aux références, avec 54/75. Elle ne représente pas les 108 tâches de DeepSWE.

## Suivi de la couverture

L’[inventaire](coverage.csv) reprend les tâches retenues par Harness Hub. Les étapes ci-dessous constituent notre plan interne et ne lancent aucun travail payant. Chaque étape conserve les tâches précédentes, donne la priorité aux tâches encore manquantes du pilote et réduit le déséquilibre de difficulté ou de langage. Le tri est déterministe et ne lit aucun résultat. Les tâches du premier lot sont déjà connues. Il faut figer le candidat avant toute nouvelle tâche et séparer les données de développement des contrôles inédits.

| Étape interne | Terminal-Bench | DeepSWE | Couverture prévue |
|---|---:|---:|---:|
| development | 18 | 2 | 20/195 |
| broader | 29 | 21 | 50/195 |
| pilot-plus | 56 | 48 | 104/195 |
| extended | 70 | 80 | 150/195 |
| full | 87 | 108 | 195/195 |

Le lot de 104 contient le pilote de 98 et six tâches de développement hors pilote. Depuis ce répertoire, exécuter les commandes suivantes pour lister les tâches et vérifier les résultats.

```sh
python -B expansion.py broader
python -B expansion.py pilot-plus
python -B expansion.py development --trials trials.csv
python -B -m unittest -q
```

Le contrôle renvoie 1 tant que la couverture notée est incomplète. Il refuse les doublons, les candidats mélangés et les tâches étrangères au lot. Un incident technique ne compte dans aucun taux. Un diagnostic local de transfert de commit est un essai entrepris, sans note comparable. Pour la dernière étape, le contrôle attend trois verdicts par tâche. Même un fichier complet de résultats locaux ne donne aucun classement officiel.

## Essais sur des dépôts réels

La base de Tomlkit est `dd05eebc8ed9e30fc6c223088a5a450cb54c1cab`. La base de Mobly est `ec052921917ef201e73cc8e275dc91c5706b345f`. Les demandes viennent de [DeepSWE](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/tasks). Les essais sont réalisés sur des clones locaux isolés. Seules les différences commitées sont transférées dans un second environnement propre. Les tests publics originaux sont restaurés. Des contrôles indépendants ont été écrits d’après la demande, sans accès aux tests de référence. Les images, le matériel et le vérificateur de Harness Hub ne sont pas reproduits. Les résultats restent hors score.

| Variante | Demande | Correctif non vide | Tests publics | Meilleur résultat fonctionnel par essai |
|---|---|---:|---:|---:|
| Base | Tomlkit | 0/3 | 964/964 sur une base inchangée | 0/12 |
| Contrôle Git et rappels | Tomlkit | 0/3 | 964/964 sur une base inchangée | 0/12 |
| Sauvegarde anticipée et commandes supplémentaires | Tomlkit | 2/3 | 964/964 pour chacun | 1/12 |
| Même variante | Mobly | 0/1 | 147/147 sur une base inchangée | 0/16 |

La troisième variante permet jusqu’à 48 commandes au lieu de 25 sur les dépôts propres où l’utilisateur demande explicitement un commit. La limite globale reste de 48 étapes. Le changement combine plusieurs mécanismes. Impossible d’attribuer l’effet à un seul. L’un des deux correctifs non vides laisse également des modifications locales. Aucun des dix essais n’a passé tous les contrôles de la fonctionnalité. [Relevé des transferts](swe-local.csv)

## Contrôles internes sans inférence

* [17 dépôts Git](git/README.md) et deux versions du contrôle de livraison.
* [39 fichiers Office](office/README.md) couvrant données, références, tableaux, graphiques et visibilité.
* [48 essais de création sur huit demandes](../quality/README.md) constituent une expérience différente. Les contrôles sans modèle ne s’ajoutent jamais à ces 48 essais.

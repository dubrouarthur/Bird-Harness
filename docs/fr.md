![Bird Harness. Exécuter le code en environnement isolé et examiner chaque modification.](banner.svg)

**Bird Harness** modifie et teste une copie de votre code dans Docker. Examinez les changements avant de les appliquer. [English](../README.md) · [Terminal et VS Code](terminal.md) · [Résultats](../bench/campaign/random20/scores.md)

[Installer Bird 0.2.1](../install.sh) sur Linux, macOS ou WSL

```sh
curl -qfsSL --proto '=https' https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/install.sh | sh
```

[Nouveautés de la 0.2.1](release-0.2.1.md) · Le contrôleur H166 relie chaque action de projet à son résultat. Bird conserve la gestion des autorisations et de l’exécution.

Essayez `bird demo` hors ligne, sans Docker ni clé. Si nécessaire, lancez `export PATH="$HOME/.local/bin:$PATH"`. Pour discuter, démarrez Docker puis tapez `bird`. L’inférence peut être facturée. [Premiers pas](#installer-la-commande)

Pour une demande sur plusieurs lignes, tapez `/paste`, puis `/send` pour envoyer ou `/cancel` pour annuler. Pour [reprendre un travail](terminal.md#reopen-an-export), lancez `bird resume`, choisissez un export et vérifiez les fichiers avant d’envoyer une nouvelle demande.

### Bird en 18 secondes

[![Lancer Bird hors ligne, examiner une modification et contrôler un classeur avec un graphique natif](bird-demo.gif)](https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/docs/bird-demo.mp4)

[Voir la vidéo MP4](https://raw.githubusercontent.com/dubrouarthur/Bird-Harness/main/docs/bird-demo.mp4) · Sorties réelles de `bird demo` et `bird check sales.xlsx --sheet Sales --charts 1` avec la 0.1.7, hors ligne. Le montage adapte le rythme de lecture et ajoute un aperçu du classeur d’exemple.

[Déployer un agent Bird Studio sur Vercel](../examples/studio-vercel) · page autonome ou intégrée, protégée par un code visiteur.

### H166.2 · DeepSWE 1.1 · Qwen4-35B-A3B

Premiers essais, effort élevé, Pearl, réseau en boucle locale.

| Vérification indépendante | SDK H166 de recherche | H166.2 CLI |
|---|---:|---:|
| FastAPI | **137/137 · 3134/3134** | **137/137 · 3134/3134** |
| Bandit | 69/69 · 281/282 | 66/69 · 282/282 |
| Clack | **82/82 · 643/643** | 65/82 · 643/643 |
| Résolues | 2/3 | 1/3 |
| Appels · inférence en USD | 335 · $0,3334 | 544 · $0,2188 |

Nouveaux tests · tests existants. Les deux séries doivent réussir intégralement. 3/3 tâches sélectionnées notées dans les deux essais (2,78 % des 108). Coût hors hébergement. Ce diagnostic ciblé de la CLI ne donne ni rang officiel ni score du service en ligne.

Sur les deux tâches également notées pour H166.1 (FastAPI et Bandit), H166.2 résout 1/2 en 363 appels contre 0/2 en 304. Clack n’avait pas de verdict H166.1. FastAPI a demandé 243 appels à H166.2 contre 127 au SDK. Sur Clack, 11 contrôles restent ouverts à la fin du tour, dont 10 liés à une ancienne révision. Ces compteurs ne permettent pas d’attribuer la cause des échecs.

[Compteurs](../bench/campaign/random20/diagnostic1662.json) · [Job](https://huggingface.co/jobs/adubrou/6b2a6a0d1ba84414f28a8c96) · [Révision testée](https://github.com/dubrouarthur/Bird-Harness/commit/0b6c0c87dc39b41c4d9ddd01ee114465013437b8)

### DeepSWE 1.1 · Diagnostic de la CLI H166.1

| Premier essai sur les mêmes tâches | H166 expérimental SDK | CLI H166.1 |
|---|---:|---:|
| FastAPI · nouveaux tests / tests existants réussis | **137/137 · 3 134/3 134** | 127/137 · 3 134/3 134 |
| Bandit · nouveaux tests / tests existants réussis | 69/69 · 281/282 | 56/69 · 279/282 |
| Tâches résolues sur les deux tâches communes | **1/2** | 0/2 |
| Appels · inférence en USD | 242 · 0,2502 $ | 304 · 0,1054 $ |

Qwen4-35B-A3B, effort élevé, Pearl, réseau limité à la boucle locale. Clack a été interrompu pendant la préparation de la CLI, avant tout appel au modèle. Il est exclu des deux colonnes. Deux des trois tâches choisies ont reçu un verdict, soit 2 sur 108 dans DeepSWE. Les deux groupes de tests doivent réussir intégralement. Les coûts excluent l’hébergement. Les programmes d’exécution diffèrent, ce qui empêche d’isoler l’effet du contrôleur. Ce diagnostic ne donne ni score AskBird ni rang officiel.

[Compteurs vérifiés](../bench/campaign/random20/diagnostic1661.json) · [Job](https://huggingface.co/jobs/adubrou/6b2a2c801ba84414f28a3877) · [Révision testée](https://github.com/dubrouarthur/Bird-Harness/commit/b1cd5777266a4b5336af71a24e7e9e0f289d0f5b)

### H166 en cours d’évaluation · Qwen4-35B-A3B · effort élevé

Premiers essais via Pearl avec vérificateur indépendant. Seuls les essais notés entrent dans les totaux. La CLI et l’environnement de recherche diffèrent. Aucun rang officiel.

| Banc | Notées / tirées | Couverture | Résolues | Appels | Inférence USD |
|---|---:|---:|---:|---:|---:|
| DeepSWE 1.1 | 4/11 | 4/108 | **3/4** | 537 | 0.4422 |
| Terminal-Bench 2.1 | 6/9 | 6/87 | **6/6** | 239 | 0.1046 |

[DeepSWE · loopback](../bench/campaign/random20/snapshot166-ds11.json) · [Terminal · online](../bench/campaign/random20/snapshot166-tb9.json) · [SDK](https://github.com/dubrouarthur/Bird-Harness/tree/142e21e25a78531afe7a9837e33f32e70a381088)

### Expériences antérieures

<!-- bird-progress -->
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

![Révisions de Bird sur les 18 mêmes tâches Git · succès et appels au modèle](../bench/campaign/ovh159/git161-fr.svg)

**[H159 · DeepSWE 1.1 · Qwen4-35B-A3B](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159)** · 11/108 tâches tirées (10,19 %). 7/11 notées. 0/7 résolues parmi les essais notés. Version expérimentale. Aucun rang officiel. [Courbe](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/progress.svg) · [Détail](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/results.md) · [Même fournisseur](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/provider.md) · [Terminal H160](https://github.com/dubrouarthur/Bird-Harness/tree/main/bench/campaign/ovh159/diagnostic.md)

<details><summary>Séries précédentes et classements locaux</summary>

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

**OpenHands SDK arrive en tête de cet échantillon avec 72,8 %.** Coûts des essais notés, hors hébergement. Bird n’a pas de rang officiel. [Contrôles locaux H145 et analyse des actions publiques](../bench/campaign/random20/audit145.md).

[H147 · éditions successives](../bench/campaign/random20/audit147.md) · 24 → 18 actions sur trois cas simulés en local. Témoin groupé inchangé à 12. Aucun score Qwen déduit.

[Six échecs DeepSWE](../bench/campaign/random20/calls146-fr.svg) · 1 733 appels pour H139 et 814 pour OpenHands SDK. [Analyse des trajectoires et contrôles H146](../bench/campaign/random20/audit146.md). H146 reste sans verdict Qwen.

### DeepSWE 1.1 · Résultats expérimentaux

[H126 et H124](../bench/campaign/random20/audit126.md) · [720 trajectoires publiques](../bench/campaign/random20/study121.md) · [Portée des tests](../bench/campaign/random20/audit124.md) · [Mesures appariées](../bench/campaign/random20/pairs121.md)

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

![Mêmes tâches, premiers essais · H86 0/7 · H117 4/7 · H118 4/7 · H119 2/7 · H120 1/7 · H124 1/7](../bench/campaign/random20/paired119-fr.svg)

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

**H126 reste incomplète.** Seuls 2/20 premiers essais ont un verdict. [Interruption du fournisseur et tests H127–H128](../bench/campaign/random20/audit126.md). Bird n’a pas de rang officiel.

**[Comparatif sur les 11 tâches](../bench/campaign/random20/draw138-fr.svg)** · H119 en résout 4 en 3 288 appels, OpenHands SDK 10 en 1 336 appels. Jusqu’à H126, sur 14 lots, les essais interrompus représentent au moins 0,4702 USD d’inférence hors classement.

**[H139 · 19/20 tâches notées](../bench/campaign/random20/audit144.md)** · 1,3553 USD sur les essais notés et 0,1273 USD pour 330 appels avant une erreur 401. Total d’inférence observé de 1,4826 USD hors hébergement. L’interruption reste sans note. H140 à H146 ont des tests locaux uniquement. H117 reste stable.

![Bird et H117 sur les mêmes premiers essais](../bench/campaign/random20/progress141-fr.svg)

[Analyse H143](../bench/campaign/random20/audit143.md) · [Simulation des lectures H139](../bench/campaign/random20/audit139.md) · [Audit du code et des actions](../bench/campaign/random20/audit141.md)

Études locales précédentes · [Régressions et journaux](../bench/campaign/random20/audit131.md) · [Comparaison des lanceurs](../bench/campaign/random20/audit133.md) · [Lecture et édition](../bench/campaign/random20/audit135.md) · [Édition par ligne et mesure des tests](../bench/campaign/random20/audit137.md) · [Exécution des tests](../bench/campaign/random20/audit138.md)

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

[Étude des actions et comparaison des premiers essais](../bench/campaign/random20/trace118.md) · [H107 et H114](../bench/campaign/random20/matched118.svg)

[Verdicts par tâche et analyse de 165 trajectoires publiques](../bench/campaign/random20/coverage116.md). Comparer les versions uniquement à tâches identiques. Les montants excluent la location des machines.

### DeepSWE 1.1 · Expérience H114

Premiers essais notés **11/11** sur le tirage de 11/108 (10,2 %). H107 et H114 ont 9 tâches comparables. [Verdicts et exclusions](../bench/campaign/random20/diagnostic114.md). Les essais sans verdict et les reprises sont exclus.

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

[Livraison, appels et 25 témoins appariés](../bench/campaign/random20/audit110.md) · La seconde tentative Go échoue à 19/20 nouveaux tests après une première réussite. Bird 108 résout Python mais échoue sur Go et FastAPI. La reprise ofetch échoue avec 46/47 nouveaux tests et 13/13 anciens.

[Bird 111 · Expérience Go](../bench/campaign/random20/audit110.md) · 20/20 nouveaux tests sans continuité, 19/20 avec. Ces deux essais restent hors de la comparaison classée. [Erreurs et Bird 113](../bench/campaign/random20/errors113.md)

[H114 · Diagnostic et état des essais](../bench/campaign/random20/diagnostic114.md) · Lors de la reprise distincte d’eicrud, H113 a livré un correctif et réussi 10/14 nouveaux tests et 168/168 tests existants. La tâche reste en échec.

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

[Résultats, ex æquo et coûts](../bench/campaign/random20/paired88.md) · [Audit du code](../bench/campaign/random20/competitors88.md) · [Livraison et difficulté DeepSWE](../bench/campaign/random20/deepswe99.md) · [Rejeu des traces](../bench/campaign/random20/trajectories100.md)

![Scores par banc et évolution sur DeepSWE](../bench/campaign/random20/paired88.svg)

[Export du graphe Go](../bench/campaign/random20/go102.svg) · Nouveaux tests réussis · Bird 99 0/20 · Bird 100 19/20 · Bird 101 0/20 · Bird 102 17/20 · Bird 105 19/20 · Bird 106 19/20 · Bird 107 20/20 · Bird 108 19/20 · Bird 109 18/20 · Bird 114 19/20 · Bird 115 20/20 · Bird 116 19/20 · Bird 117 20/20 · Bird 118 20/20 · Bird 119 20/20 · Bird 120 17/20 · Bird 124 17/20 · Bird 139 20/20 · Bird 147 0/20. Premiers essais entièrement réussis 6/19.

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

## Bird 85 → 86 · Tests internes

**Bird 86 réussit 72/72 cas contre 64/72 pour la 85, avec moins d’appels au modèle (−17 %).** Un essai par version et par cas synthétique avec Qwen4‑35B‑A3B en effort élevé.

![Bird 85 → Bird 86. Cas vérifiés 64/72 → 72/72. Cas vérifiés sans opération refusée 64/72 → 70/72. Appels au modèle 276 → 229.](../bench/campaign/random20/feedback84/comparison86-fr.svg)

Le décompte strict exclut les 2 cas réussis par Bird 86 après un refus du banc de test. Les tests portent sur la recherche de valeurs, la modification de JSON et la correction de code Python. Bird 86 n’a pas de score sur Harness Hub.

[Méthode et coûts](../bench/campaign/random20/feedback84/) · [36 premiers cas](../bench/campaign/random20/feedback84/lookup86.csv) · [36 cas suivants](../bench/campaign/random20/feedback84/stress86.csv)

<details><summary>Voir Bird 82 à 86 et les gains par tâche</summary>

![Tests internes distincts. Bird 82–84 · 24/36 → 26/36 → 28/36. Bird 85–86 · 64/72 → 72/72.](../bench/campaign/random20/feedback84/versions-fr.svg)

Sur les huit réussites supplémentaires, sept viennent de la recherche et une de la modification de JSON.

</details>

### Bird 87 expérimentale · Git

[Bird 86 → 87](../bench/campaign/random20/feedback84/closing87.md) · **24/24 → 24/24** parcours terminés en 36 appels maximum. Après des lectures répétées, les appels passent de 222 à 187. En départ libre, de 176 à 181. Un exercice synthétique, 24 variantes. [Comparaison avec les leaders](../bench/campaign/random20/feedback84/leaders87.md). Aucun rang sur le Hub.

## Bird 79 · Comparaison locale avec Harness Hub

Bird 79 réussit **3/10** essais et se classe **24/26** face à 25 harnais publics sur les mêmes essais. Seuls 10 essais sur 60 ont été notés. Aucun rang officiel.

<details><summary>Résultats par banc et classement local</summary>

| Banc | Verdicts | Bird 79 | Rang local | Tâches avec 3 verdicts |
|---|---:|---:|---:|---:|
| Terminal-Bench 2.1 | 5/27 | 3/5 | 4/26 · 9 ex æquo | 0/87 |
| DeepSWE 1.1 | 5/33 | 0/5 | 25/26 · 2 ex æquo | 0/108 |

[10/60 essais notés](../bench/campaign/random20/sessions81.md) · Rang local moyen des deux bancs 24/26. Sur 10 essais communs, Bird 52 en réussit 3 et Bird 79 en réussit 3. Appels modèle 567 → 1847. 3 incidents exclus. Aucun rang officiel.

| Rang local | Harnais · essais communs | Score | Appels |
|---:|---|---:|---:|
| 1 | codex, openhands-sdk | 80% | 737–818 |
| 3 | goose, openclaw, qwen-code, reasonix | 70% | 665–778 |
| 24 | **Bird 79**, zcode | 30% | 975–1847 |

Dix premières tentatives, cinq par banc. Fourchette des appels par groupe d’ex æquo. Fournisseur différent pour Bird. Couverture de 10/195 tâches (5,13 %) et 10/585 essais (1,71 %).

</details>

[Résultats précédents](../bench/resultats.md)

</details>
<!-- /bird-progress -->

## Installer la commande

Prévoyez Python 3.12 à 3.14 sous Linux, macOS ou WSL. Pour essayer la démo sans installer de commande permanente, utilisez `uvx`.

```bash
uvx --from git+https://github.com/dubrouarthur/Bird-Harness.git@27b7e29db9c559f7388fc834a0404be6231fe048 bird demo
```

La démo compare une correction Python et repère un graphique manquant dans un classeur. Elle crée ses propres exemples et les supprime à la fin.

## Corriger un fichier en deux échanges

Démarrez Docker en mode conteneurs Linux. Dans le dossier du projet, ouvrez un terminal et tapez `bird`. Si l’image Python manque, Bird vous demande l’autorisation de la télécharger. Si aucune clé n’est configurée, saisissez à l’invite masquée un [jeton Hugging Face](https://huggingface.co/settings/tokens) autorisé à utiliser les fournisseurs d’inférence. Il sert uniquement pour la session.

**Les appels au modèle peuvent être facturés.** Le fournisseur reçoit les demandes, les noms des fichiers joints et les résultats des outils. Ces résultats peuvent contenir du code ou des données privées. Vérifiez vos fichiers avant de les joindre.

Si votre fichier `app.py` contient une fonction d’addition défectueuse, saisissez ces lignes une par une dans Bird. Attendez la réponse après chaque demande.

```text
/add app.py
/files
Corrige add(12, 30) pour que le résultat soit 42. Lance un test.
/diff --patch
Accepte aussi les nombres écrits sous forme de chaînes. Teste les deux cas.
/diff --patch
/quit
```

Les deux demandes utilisent la même sandbox. Chaque export crée un dossier `bird-output-*`. La commande `/diff --patch` compare le dernier export à vos fichiers de travail. Bird laisse les originaux intacts.

| Commande dans le terminal | Utilité |
|---|---|
| `bird setup` | Préparer Docker à l’avance |
| `bird doctor --sandbox` | Tester la copie des fichiers, Python et l’export sans appeler le modèle |
| `bird -a app.py "Ajoute des tests et exécute-les"` | Faire une seule demande et quitter |
| `bird diff bird-output-example --patch` | Examiner un export après la session en remplaçant le nom du dossier par celui affiché |

Avant la première demande, utilisez `/model` pour voir le modèle par défaut, `Qwen/Qwen4-35B-A3B:pearl-research`, ou `/model organisation/modèle:fournisseur` pour en changer. Utilisez `/clear` pour retirer toutes les pièces jointes. En cours de session, `/diff` résume les changements. Entrée sur une ligne vide termine la session.

Les outils fonctionnent sans réseau externe. Bird accepte **16 fichiers UTF-8, 512 Kio au total** et exporte jusqu’à **128 fichiers, 8 Mio au total** par réponse. Le conteneur dure au maximum 30 minutes. Une interruption peut empêcher l’export. [Limites et dépannage](terminal.md#runtime-boundaries)

## Vérifier un document Office en local

```bash
bird check ventes.xlsx --sheet Synthèse --sheet Détail --charts 2
bird check bilan.pptx --slides 7 --charts 1
bird check rapport.docx --tables 2
```

Le contrôle ouvre le fichier enregistré, jusqu’à 20 Mio, et renvoie du JSON sans envoi au fournisseur. Ces exemples vérifient deux feuilles et au moins deux graphiques natifs, exactement sept diapositives avec au moins un graphique natif, ou encore deux tableaux minimum dans le corps du document. La mise en page, les calculs et le sens des données restent à vérifier.

[Résultats Qwen4 et bureautique](../bench/resultats.md) · [Grille PowerPoint et Word](../bench/quality/README.md)

[Anciens pilotes](../bench/qwen.md) · [Trois modèles](../bench/pilot.md) · [Protocole](../bench/README.md) · [Travaux antérieurs](prior-art.md)

[Licence Apache 2.0](../LICENSE)

# Réduire la place prise par les anciennes lectures

[Résultats Qwen](scores.md) · [Agrégats](read-index.csv) · [444 paires d’envois](read-sends.csv) · [Diagnostic Git](delivery-comparison.md)

**Essai hors ligne 69 → 70.** À étapes imposées, le volume cumulé des messages recule de 11,97 % et le nombre local de jetons d'entrée de 7,20 %. Le dernier classement local sur les 16 tâches communes reste de 19,05 % pour Bird 52, 26e sur 26, face aux 67,99 % de DeepSeek Harness. Les deux prototypes n'ont aucun verdict supplémentaire de Harness Hub.

## Changement mesuré

Dans les longues inspections, un ancien résultat d'outil peut déjà avoir perdu le corps du fichier. Il conserve son nom, le nombre total de lignes et une invitation à relire. La 70 regroupe huit de ces paires consécutives dans un index pour l'envoi au modèle. Elle garde les trois dernières paires, les autres actions et le journal local. Les chemins complexes, lectures partielles, erreurs et avertissements interrompent le regroupement. La réduction concerne les travaux supervisés avec demande explicite de commit et le seuil de compactage continue de tenir compte de l'historique avant regroupement.

| Fenêtre et longueur de la demande | Envois | Résumés | Jetons 69 | Jetons 70 | Baisse | Références de fichiers conservées |
|---|---:|---:|---:|---:|---:|---:|
| 65 536, longue | 108 | 0 | 1 892 354 | 1 698 069 | 10,27 % | 5 650 |
| 16 384, longue | 110 | 2 | 1 194 816 | 1 141 010 | 4,50 % | 2 125 |
| 12 288, courte | 109 | 1 | 723 641 | 632 265 | 12,63 % | 2 895 |
| 12 288, longue | 117 | 9 | 970 809 | 966 110 | 0,48 % | 702 |
| 8 192, surchargée | 0 | 0 | 0 | 0 | — | 0 |
| **Total** | **444** | **12** | **4 781 620** | **4 437 454** | **7,20 %** | **11 372** |

Les 224 envois contenant un index comptent tous moins de jetons. Sur les 220 autres, 218 sont inchangés et deux ont un jeton de moins à taille identique après le commit. Ces deux écarts restent sans attribution. Les quatre cas exécutables se terminent avec le changement attendu dans Git dans les deux versions. Le cinquième est refusé avant le premier envoi dans les deux versions. Une longue demande dans une petite fenêtre laisse peu de lectures anciennes à regrouper.

## Comment lire ces chiffres

- Deux dépôts temporaires par scénario, sans réseau. Le transport simule les propositions et les résumés. Les opérations sur fichiers et Git sont réelles. Les scripts créent une branche, lisent 100 fichiers distincts de 28 lignes, portent une capacité de 10 à 12, exécutent un test, vérifient l'état Git, ajoutent le fichier puis le valident. Ces lectures consécutives favorisent le mécanisme testé.
- À chaque position on vérifie les mêmes étapes, la même demande initiale, les mêmes références dans le même ordre et les mêmes nombres de lignes déjà affichés. Les 11 372 occurrences incluent les répétitions d'un envoi à l'autre. 6 448 sont dans 806 groupes. Aucun appel sans réponse associée. Le CSV ne contient ni le texte des demandes ni les fichiers.
- Les octets mesurent la liste des messages en JSON UTF-8 compact, de 14 484 052 à 12 750 458. Les jetons incluent le gabarit et les définitions d'outils présentes. Calcul local sur [Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/96ea0a8503cae69ab63ba4710bce595e50d2998e/tokenizer-compat), version de compatibilité. Gabarit Git `b197b4ac286fe3d94b5958305738eb4467f7fd0c`, SHA-256 du tokenizer `acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e`. Les arguments des appels sont décodés en objets, le texte des blocs de génération est conservé, effort élevé, amorce de génération activée et aucun jeton spécial ajouté après rendu.
- Le gabarit de compatibilité a des limites documentées, notamment pour les séquences de contrôle. Il ne garantit pas les identifiants du tokenizer natif du fournisseur. Chaque envoi est compté en entier, préfixes répétés compris. La facturation, les caches du fournisseur, la latence, la qualité des réponses et la capacité du modèle à relire un fichier après indexation restent à mesurer. Les mesures sont corrélées au sein de chaque scénario.
- Empreintes des modules Python autonomes. 69 `0b385f918e32ac543f25bc740144afbd728815a5bf1878c511e57eabc257a9a6`, 70 `db16b38a19b1245beb4e0f191ebe3efeabf8692f62b75f836b9589c2c155c0a0`. Depuis `bench/campaign`, `python -m unittest random20.test_read_index random20.test_gap` vérifie les calculs publiés. Les prototypes ne sont pas activés sur le site.

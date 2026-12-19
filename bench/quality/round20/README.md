# Bird · itération 20 · Création de documents

Le barème natif valide **13 fichiers sur 24** (54,2 %). Sur les mêmes huit demandes, la précédente série standard en validait 14 (58,3 %). Un seul fichier sépare les deux résultats. Ce panel de développement ne démontre ni progrès ni régression générale.

La relecture selon les trois équivalences déjà publiées aboutit à **19/24** contre **21/24**. Elle reste hors du score principal. Les 24 fichiers ont passé le contrôle de paquet OOXML. LibreOffice a exporté 42 pages en 24 PDF. Les quatre contrôles automatisés de rendu passent pour chaque PDF. Ils portent sur les pages non vides, la pagination des briefs qui la fixent, des repères textuels et les limites de page. Ils ne mesurent ni l’esthétique, ni tous les chevauchements, ni la compatibilité avec Microsoft Office.

| Demande | Standard précédent | itération 20 | itération 20 après équivalences |
|---|---:|---:|---:|
| Présentation de résultats | 3/3 | 3/3 | 3/3 |
| Couverture maritime | 1/3 | 0/3 | 2/3 |
| Graphique de réparations | 1/3 | 2/3 | 2/3 |
| Réemploi | 3/3 | 2/3 | 2/3 |
| **PowerPoint** | **8/12** | **7/12** | **9/12** |
| Bilan des ateliers | 1/3 | 2/3 | 3/3 |
| Compte rendu bilingue | 0/3 | 0/3 | 3/3 |
| Continuité logistique | 2/3 | 1/3 | 1/3 |
| Recommandation d’achat | 3/3 | 3/3 | 3/3 |
| **Word** | **6/12** | **6/12** | **10/12** |

Deux des huit demandes passent à chacune des trois tentatives au barème natif. Six passent au moins une fois. Les tentatives terminées sur une limite sont conservées et notées sur le fichier réellement enregistré. Elles concernent les couvertures 1 et 3 et la procédure de continuité 2.

## Coût et délai observés

| Indicateur | Standard précédent | itération 20 |
|---|---:|---:|
| Coût d’inférence consigné, USD | 0,05755046 | 0,06491186 |
| USD par essai | 0,002398 | 0,002705 |
| USD par succès natif | 0,004111 | 0,004993 |
| Durée médiane de l’agent | 26,15 s | 46,91 s |
| Appels au modèle | 223 | 222 |
| Jetons d’entrée | 822 738 | 902 156 |
| Jetons de sortie | 139 300 | 160 495 |

Les deux lots utilisent Qwen4‑35B‑A3B via Pearl Research avec effort élevé, huit briefs identiques en français et en anglais, trois essais par brief et le même ordre de lancement. Les campagnes ont été exécutées séparément. Leurs plafonds financiers globaux diffèrent. Aucune mesure causale du temps de réponse ne se déduit de ces durées. Le coût comprend les montants consignés pour le modèle, hors calcul local et conversion PDF.

## Améliorations prioritaires

1. Rouvrir les documents Word enregistrés et vérifier que chaque titre contient uniquement l’intitulé demandé. Sur le premier essai de continuité, un corps de paragraphe rattaché à « Déclenchement » empêche aussi plusieurs contrôles dépendants de trouver la section. Huit voyants négatifs ne signifient donc pas huit contenus absents.
2. Contrôler le nombre de colonnes et les valeurs cellule par cellule. Le second essai contient trois lignes d’une seule cellule avec séparateurs « | », au lieu d’un tableau à deux colonnes. Le PDF garde les mots attendus et passe ses contrôles.
3. Distinguer couleur de remplissage et couleur des caractères dans les couvertures. Le troisième essai inverse les rôles prévus, avec des lettres bleu nuit sur rectangles blancs.
4. Vérifier la position native des étiquettes selon le type de graphique. Le second essai de réparations utilise le code XML `t` plutôt que `outEnd` pour des colonnes. Les quatre valeurs sont présentes dans le PDF.
5. Contrôler la typographie française des pourcentages avant livraison. Dans le premier essai de réemploi, « 75% » est numériquement correct. L’absence de l’espace demandé par le barème fait échouer trois contrôles liés. Tout assouplissement futur doit être évalué séparément et annoncé avant la prochaine campagne.

## Données et protocole

Les fichiers [trials.jsonl](trials.jsonl) et [checks.jsonl](checks.jsonl) suivent le format du panel Office 2. Les identifiants locaux « base » sont conservés. Si les données sont réunies avec celles d’une autre version, distinguer explicitement les versions avant agrégation. Le [rapport brut](report.json) contient un seul candidat, ce qui exclut le calcul d’un indice relatif. La [synthèse](summary.json) détaille les comparaisons descriptives. Voir la [note sur les équivalences](equivalences.md) et les [six changements](equivalences.json).

Le script interne de mesure a vérifié l’identité des barèmes avec les versions publiées, les empreintes des fichiers et le contrôle de sécurité avant conversion. Les 24 anciens fichiers natifs ont également été rouverts et leurs scores brut et secondaire reproduits. Pour les anciens PDF, la comparaison reprend les résultats archivés. Les nouveaux PDF et le profil LibreOfficeDev 26.8 ont été temporaires. Aucun document ni échange du modèle n’est inclus dans les mesures publiables. Aucun classement officiel Harness Hub ne découle de cet exercice.

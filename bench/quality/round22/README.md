# Bird · itération 22 · Création de documents

Le barème natif valide **14/24 (58,3 %)**. L’itération 22 gagne deux fichiers par rapport à l’itération 21 et retrouve le score natif de la série 2 (base). PowerPoint gagne trois réussites, Word en perd une par rapport à l’itération 21. Chaque série couvre les mêmes huit demandes en français et en anglais, avec trois essais par demande. Le résultat décrit ces fichiers. Il ne suffit pas pour classer les agents du marché.

## Fichiers natifs

Le candidat itération 22 reprend le moteur de référence 1da7f30. Quand une commande ne précise pas de délai, le planificateur tient compte du délai par défaut déclaré par le moteur d’exécution, soit 60 secondes au lieu du plafond de 300 secondes. La marge de sécurité reste de 10 secondes. Le temps réservé passe ainsi de 310 à 70 secondes pour ces commandes. Les délais explicitement demandés ne changent pas.

L’itération 21 comportait aussi des changements de consignes pour les documents. Le passage de l’itération 21 à l’itération 22 ne permet donc pas d’attribuer l’écart au seul réglage de temps. La série 2 (base) est antérieure au moteur 1da7f30. Il faudrait rejouer le moteur de référence et le candidat sous les mêmes charges en alternant leurs essais pour mieux isoler cet effet.

Les 24 essais ont produit un fichier, y compris les trois arrêtés à la limite du nombre d’étapes. Aucun ne s’est terminé en attente de reprise. L’itération 21 avait enregistré quatre arrêts en attente de reprise et deux fichiers absents.

Chaque essai compte une seule fois. La réussite exige de satisfaire tous les critères du fichier enregistré, y compris les propriétés éditables de Word et de PowerPoint.

| Série | PowerPoint | Word | Ensemble |
| --- | ---: | ---: | ---: |
| Série 2 (base) | 8/12 (66,7 %) | 6/12 (50,0 %) | 14/24 (58,3 %) |
| itération 20 | 7/12 (58,3 %) | 6/12 (50,0 %) | 13/24 (54,2 %) |
| itération 21 | 5/12 (41,7 %) | 7/12 (58,3 %) | 12/24 (50,0 %) |
| itération 22 | 8/12 (66,7 %) | 6/12 (50,0 %) | 14/24 (58,3 %) |

### Détail par demande

| Demande | Série 2 (base) | itération 20 | itération 21 | itération 22 |
| --- | ---: | ---: | ---: | ---: |
| Revue mensuelle | 3/3 | 3/3 | 1/3 | 3/3 |
| Couverture maritime | 1/3 | 0/3 | 0/3 | 0/3 |
| Graphique de réparations | 1/3 | 2/3 | 3/3 | 3/3 |
| Bilan du réemploi | 3/3 | 2/3 | 1/3 | 2/3 |
| Bilan des ateliers | 1/3 | 2/3 | 2/3 | 1/3 |
| Compte rendu bilingue | 0/3 | 0/3 | 1/3 | 1/3 |
| Continuité logistique | 2/3 | 1/3 | 2/3 | 2/3 |
| Décision d’achat | 3/3 | 3/3 | 2/3 | 2/3 |

## Écarts observés

Sur PowerPoint, les trois présentations de résultats et les trois graphiques sont conformes. Les trois couvertures maritimes échouent. Deux ne respectent pas le contrôle des couleurs. La troisième échoue sur le format, les limites de la diapositive et les alignements. Le bilan du réemploi échoue une fois sur la transcription et l’organisation de la dernière page.

Sur Word, la relecture valide quatre fichiers supplémentaires grâce aux deux règles de formulation. Deux échecs persistent, l’un dans la structure de la procédure et l’autre dans la restitution des données des devis. Plusieurs critères peuvent dépendre du même titre ou tableau. Le nombre de critères défaillants ne correspond donc pas au nombre de défauts indépendants.

## Relecture des équivalences déjà définies

Les trois règles de relecture reconnaissent une formulation française du nombre de présents, un montant en anglais précédé du code EUR et un rectangle éditable aux dimensions exactes du fond de diapositive si le texte respecte les couleurs demandées. Elles sont appliquées aux mêmes fichiers après la notation native. Le tableau principal reste inchangé. Les [changements par essai](equivalences.json) sont conservés à part.

| Série | PowerPoint | Word | Ensemble |
| --- | ---: | ---: | ---: |
| Série 2 (base) | 10/12 (83,3 %) | 11/12 (91,7 %) | 21/24 (87,5 %) |
| itération 20 | 9/12 (75,0 %) | 10/12 (83,3 %) | 19/24 (79,2 %) |
| itération 21 | 5/12 (41,7 %) | 9/12 (75,0 %) | 14/24 (58,3 %) |
| itération 22 | 8/12 (66,7 %) | 10/12 (83,3 %) | 18/24 (75,0 %) |

## Contrôles de rendu

Le dénominateur reste de 24 essais, y compris les fichiers manquants. Les tentatives sans document ne produisent aucun PDF et ne sont pas validées. Le champ « sha256 » est alors nul.

LibreOffice a converti les 24 paquets Office validés de l’itération 22 en PDF, soit 42 pages. **24/24** satisfont les quatre contrôles automatisés. Les contrôles portent sur les pages non vides, la pagination lorsque le brief la fixe, les repères textuels et les limites de page. La série 2 (base) et l’itération 20 avaient obtenu 24/24 chacune. L’itération 21 avait obtenu 22/24. Des repères visibles dans le PDF ne prouvent ni le caractère éditable d’une cellule, ni l’absence de chevauchements, ni la qualité esthétique.

## Fiabilité, coût et durée

| Indicateur | Série 2 (base) | itération 20 | itération 21 | itération 22 |
| --- | ---: | ---: | ---: | ---: |
| Demandes réussies trois fois sur trois | 3/8 | 2/8 | 1/8 | 2/8 |
| Demandes réussies au moins une fois | 7/8 | 6/8 | 7/8 | 7/8 |
| Coût d’inférence consigné en USD | 0,05755046 | 0,06491186 | 0,05170385 | 0,05776299 |
| USD par tentative | 0,002398 | 0,002705 | 0,002154 | 0,002407 |
| USD par réussite native | 0,004111 | 0,004993 | 0,004309 | 0,004126 |
| Durée médiane de l’agent | 26,15 s | 46,91 s | 101,57 s | 41,49 s |
| Appels au modèle | 223 | 222 | 199 | 225 |
| Jetons d’entrée | 822 738 | 902 156 | 660 181 | 891 048 |
| Jetons de sortie | 139 300 | 160 495 | 128 872 | 139 220 |

Les coûts couvrent l’inférence. Le calcul local et la conversion PDF sont exclus. Les lots ont été exécutés successivement et les délais peuvent varier avec la charge. Une sortie présente à la fin du budget est évaluée sur son contenu, comme les autres fichiers.

## Protocole et données

Qwen4‑35B‑A3B via Pearl Research, effort élevé. Le plafond par génération est de 8 192 jetons, avec 16 étapes et 420 secondes au maximum par essai. Trois travailleurs créent les documents dans des conteneurs hors réseau. Les séries itération 21 et itération 22 partagent les mêmes paramètres et l’ordre de lancement des essais. Les contrôles sont indépendants du modèle. La série 2 (base) est la référence standard antérieure. La variante expérimentale avec instruction de critique supplémentaire reste hors de la comparaison. Les fichiers natifs de la référence ont été rouverts sous le même barème publié. Les résultats des anciens PDF sont archivés.

[Mesures par tentative](trials.jsonl) · [Critères et empreintes des fichiers](checks.jsonl) · [Manifeste](manifest.json) · [Synthèse](summary.json) · [Rapport individuel](report.json)

Les identifiants locaux « base » sont conservés dans les JSONL. Les lots doivent recevoir des noms distincts avant toute agrégation. Le rapport individuel contient une seule configuration, ce qui exclut le calcul d’un indice relatif. Cette expérience de développement reste indépendante du classement Harness Hub.

Le manifeste gelé de la série 2 (base) a pour empreinte SHA‑256 `56ae99db918d1abf0775607d9cbd8881228b8f636c5e9c35c21cce6aa31418c6`.

Le manifeste gelé de l’itération 22 a pour empreinte SHA‑256 `da5bf347de75197ac65a61dbabcde26a2e202ce3eba33c40af9d88b8a399ac4e`.

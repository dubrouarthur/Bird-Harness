# Bird · itération 21 · Création de documents

Le barème natif valide **12/24 (50,0 %)**. L’écart atteint −4,2 points par rapport à l’itération 20 et −8,3 points par rapport à la série 2 (base). Chaque série couvre les mêmes huit demandes en français et en anglais, avec trois essais par demande. Le résultat décrit ces fichiers. Il ne suffit pas pour classer les agents du marché.

## Fichiers natifs

L’itération 21 renforce les consignes de sauvegarde et de relecture page par page, notamment les styles, les nombres, l’ordre de lecture et les données de graphique. Cette série ne permet pas d’isoler l’effet de cette consigne des autres modifications du harnais.

Le journal compte 4 arrêts en attente de reprise. Sur l’ensemble des tentatives, 2 ne livrent aucun paquet Office exploitable. Les fichiers effectivement présents restent évalués même après un arrêt.

Chaque essai compte une seule fois. La réussite exige de satisfaire tous les critères du fichier enregistré, y compris les propriétés éditables de Word et de PowerPoint.

| Série | PowerPoint | Word | Ensemble |
| --- | ---: | ---: | ---: |
| Série 2 (base) | 8/12 (66,7 %) | 6/12 (50,0 %) | 14/24 (58,3 %) |
| itération 20 | 7/12 (58,3 %) | 6/12 (50,0 %) | 13/24 (54,2 %) |
| itération 21 | 5/12 (41,7 %) | 7/12 (58,3 %) | 12/24 (50,0 %) |

### Détail par demande

| Demande | Série 2 (base) | itération 20 | itération 21 |
| --- | ---: | ---: | ---: |
| Revue mensuelle | 3/3 | 3/3 | 1/3 |
| Couverture maritime | 1/3 | 0/3 | 0/3 |
| Graphique de réparations | 1/3 | 2/3 | 3/3 |
| Bilan du réemploi | 3/3 | 2/3 | 1/3 |
| Bilan des ateliers | 1/3 | 2/3 | 2/3 |
| Compte rendu bilingue | 0/3 | 0/3 | 1/3 |
| Continuité logistique | 2/3 | 1/3 | 2/3 |
| Décision d’achat | 3/3 | 3/3 | 2/3 |

## Examen des écarts

Les essais 1 et 2 du bilan du réemploi se sont arrêtés sans livrer de PowerPoint. Les deux autres arrêts avec le statut « continue » ont laissé des fichiers exploitables. Ils passent le barème natif pour la procédure de continuité et le graphique des réparations.

Les trois couvertures maritimes ont des caractères bleu nuit sur des rectangles blancs. La demande exigeait des lettres blanches sur fond bleu nuit. Dans la troisième procédure de continuité, le premier titre contient aussi la phrase du paragraphe suivant. Plusieurs contrôles dépendent de ce même titre et échouent ensemble.

Certains échecs tiennent à la forme du texte. Le bilan « 36 étaient présents » échoue malgré un calcul juste. La recommandation « Select the Cobalt bid » donne le bon choix et le bon total, mais la règle attend les mots « Select Cobalt » à la suite. Ces observations ne modifient aucun score.

## Relecture des équivalences déjà définies

Les trois règles de relecture reconnaissent une formulation française du nombre de présents, un montant en anglais précédé du code EUR et un rectangle éditable aux dimensions exactes du fond de diapositive si le texte respecte les couleurs demandées. Elles sont appliquées aux mêmes fichiers après la notation native. Le tableau principal reste inchangé. Les [changements par essai](equivalences.json) sont conservés à part.

| Série | PowerPoint | Word | Ensemble |
| --- | ---: | ---: | ---: |
| Série 2 (base) | 10/12 (83,3 %) | 11/12 (91,7 %) | 21/24 (87,5 %) |
| itération 20 | 9/12 (75,0 %) | 10/12 (83,3 %) | 19/24 (79,2 %) |
| itération 21 | 5/12 (41,7 %) | 9/12 (75,0 %) | 14/24 (58,3 %) |

## Contrôles de rendu

Le dénominateur reste de 24 essais, y compris les fichiers manquants. Les tentatives sans document ne produisent aucun PDF et ne sont pas validées. Le champ « sha256 » est alors nul.

LibreOffice a converti les 22 paquets Office validés de l’itération 21 en PDF, soit 36 pages. **22/24** satisfont les quatre contrôles automatisés. Les contrôles portent sur les pages non vides, la pagination lorsque le brief la fixe, les repères textuels et les limites de page. Parmi les fichiers effectivement convertis, 22/22 passent. Les deux séries précédentes avaient obtenu 24/24 chacune. Des repères visibles dans le PDF ne prouvent ni le caractère éditable d’une cellule, ni l’absence de chevauchements, ni la qualité esthétique.

## Fiabilité, coût et durée

| Indicateur | Série 2 (base) | itération 20 | itération 21 |
| --- | ---: | ---: | ---: |
| Demandes réussies trois fois sur trois | 3/8 | 2/8 | 1/8 |
| Demandes réussies au moins une fois | 7/8 | 6/8 | 7/8 |
| Coût d’inférence consigné en USD | 0,05755046 | 0,06491186 | 0,05170385 |
| USD par tentative | 0,002398 | 0,002705 | 0,002154 |
| USD par réussite native | 0,004111 | 0,004993 | 0,004309 |
| Durée médiane de l’agent | 26,15 s | 46,91 s | 101,57 s |
| Appels au modèle | 223 | 222 | 199 |
| Jetons d’entrée | 822 738 | 902 156 | 660 181 |
| Jetons de sortie | 139 300 | 160 495 | 128 872 |

Les coûts couvrent l’inférence. Le calcul local et la conversion PDF sont exclus. Les lots ont été exécutés successivement et les délais peuvent varier avec la charge. Une sortie présente à la fin du budget est évaluée sur son contenu, comme les autres fichiers.

## Protocole et données

Qwen4‑35B‑A3B via Pearl Research, effort élevé. Le plafond par génération est de 8 192 jetons, avec 16 étapes et 420 secondes au maximum par essai. Les documents sont créés dans des conteneurs hors réseau. Les contrôles sont indépendants du modèle. La série 2 (base) est la référence standard antérieure. La variante expérimentale avec instruction de critique supplémentaire reste hors de la comparaison. Les fichiers natifs de la référence ont été rouverts sous le même barème publié. Les résultats des anciens PDF sont archivés.

[Mesures par tentative](trials.jsonl) · [Critères et empreintes des fichiers](checks.jsonl) · [Manifeste](manifest.json) · [Synthèse](summary.json) · [Rapport individuel](report.json)

Les identifiants locaux « base » sont conservés dans les JSONL. Les lots doivent recevoir des noms distincts avant toute agrégation. Le rapport individuel contient une seule configuration, ce qui exclut le calcul d’un indice relatif. Cette expérience de développement reste indépendante du classement Harness Hub.

Le manifeste gelé de la série 2 (base) a pour empreinte SHA‑256 `56ae99db918d1abf0775607d9cbd8881228b8f636c5e9c35c21cce6aa31418c6`.

Le manifeste gelé de l’itération 21 a pour empreinte SHA‑256 `01f890853c4e18cc234156c51207b8b08a69f1005f7e9f0489b7f259b51d24a1`.

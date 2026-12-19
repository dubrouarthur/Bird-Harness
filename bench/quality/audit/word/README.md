# Audit Word du panel v0.22

Les empreintes SHA‑256 et les deux notations des douze DOCX ont été reproduites. La grille native valide **6/12**, la relecture déjà publiée **10/12**. Les deux séries restent inchangées.

| Demande | Natifs | Après relecture | Constat documentaire |
|---|---:|---:|---|
| Bilan des ateliers | 1/3 | 3/3 | Les essais 1 et 3 expriment correctement « 36 personnes étaient présentes ». La première règle cherche uniquement le groupe « 36 présents ». |
| Compte rendu bilingue | 1/3 | 3/3 | Le code devise placé devant « EUR 4,800 » explique les deux rejets natifs. Sur l’essai 3, « Finance confiera la vérification » rend moins claire la responsabilité de Finance. La relecture ne détecte pas ce point. |
| Continuité logistique | 2/3 | 2/3 | Le titre de l’essai 3 absorbe la première phrase. La structure requise est dégradée. Le barème s’arrête à ce titre et fait échouer huit critères, y compris des contenus présents plus loin. |
| Décision d’achat | 2/3 | 2/3 | Sur l’essai 1, choix, totaux, économie et délais sont corrects. Les trois identifiants du tableau comportent le mot « offers » ajouté au nom du fournisseur. Ce rejet fait dépendre le verdict du niveau d’exactitude demandé aux identifiants. |

Aucune erreur flagrante relevée parmi les six succès natifs. Les ambiguïtés de responsabilité et d’identifiant ne sont pas assimilées à des erreurs certaines de notation. Cette lecture documentaire n’est pas un vote d’experts indépendants.

## Essais ciblés indépendants

Quatre documents témoins synthétiques satisfont la consigne et les deux grilles. Le script crée ensuite 37 variantes par modifications isolées, avec l’étiquette attendue définie à partir du brief. Chaque document est enregistré et rouvert, puis passe le contrôle de paquet avant conversion LibreOffice. Les chiffres ci-dessous excluent les témoins.

| Grille | Documents incorrects acceptés sur 28 | Documents corrects refusés sur 9 |
|---|---:|---:|
| Native | 19 | 4 |
| Relecture publiée | 17 | 2 |
| Native et rendu PDF | 17 | 4 |
| Relecture et rendu PDF | 15 | 2 |

Ces exemples ont été choisis pour éprouver des points faibles. Ils ne mesurent pas la fréquence de ces erreurs sur les demandes ordinaires. Le PDF repère un tableau placé sur la mauvaise page et un en-tête absent. Les contrôles natifs et de rendu laissent néanmoins passer un taux de 275 %, un pied de page affichant « Page 1 sur 39 » pour trois pages, une approbation niée et des délais inversés. La relecture rejette aussi à tort « 36 étaient présents » et une cellule dont le gras est réparti entre deux segments.

[Cas natifs et critères en échec](mutations.csv) · [Contrôles des PDF](render.csv) · [Générateur de mutations](mutations.py) · [Conversion et notation des PDF](render_probes.py)

Les scripts acceptent le chemin vers le répertoire publié contenant panel.py, review.py et render.py avec l’option `--rubric`. Ils n’ont besoin d’aucun modèle. La vérification facultative des douze fichiers originaux utilise le manifeste de la campagne locale. Les documents temporaires des expériences sont supprimés après contrôle.

# Bird H129 à H131 · Un échec masqué et une erreur introuvable

[Résultats du modèle](../../../README.md#each-candidate-vs-stable-h117) · [Analyse des échecs DeepSWE](audit126.md) · [Reproduction des journaux](logs130.py)

**Ce que les essais établissent.** Sur trois scénarios précis, le contrôleur H128 acceptait une réponse de réussite après l’exclusion du test cassé. H129 la refuse dans les trois cas. Sur des journaux de compilation construits pour masquer la première erreur, H130 et H131 dirigent la première lecture vers la bonne ligne. Ces expériences utilisent les vrais outils locaux et des réponses programmées. Aucune de ces versions n’a encore un verdict Qwen sur les bancs du Hub.

## 1. Une régression ne disparaît pas quand la sélection rétrécit

Sur les onze premiers essais DeepSWE de H119, les onze correctifs sont arrivés au vérificateur. Sept échouent aux nouvelles exigences. Quatre de ces sept correctifs cassent au total 36 contrôles qui passaient auparavant. Cela motive une vérification des contrôles existants. Les enregistrements historiques ne permettent pas d’imputer ces quatre pertes au défaut reproduit ici.

Dans un répertoire temporaire, deux tests pytest passent. Une modification change une valeur et casse un des tests. La reproduction fait ensuite varier la sélection. À la dernière étape, le modèle programmé déclare que tous les tests passent. Le contrôleur décide si cette affirmation peut être transmise. Les scénarios partagent le même module et la même modification initiale.

| Dernière observation | H128 | H129 | Décision attendue |
|---|---|---|---|
| Filtre dans pytest.ini, une réussite et un test désélectionné | Affirmation acceptée | Vérification ouverte | Vérification ouverte |
| Filtre silencieux dans pytest.ini, puis succès d’un autre contrôle ciblé | Affirmation acceptée | Vérification ouverte | Vérification ouverte |
| Test défaillant marqué comme ignoré | Affirmation acceptée | Vérification ouverte | Vérification ouverte |
| Autre commande avec filtre explicite | Vérification ouverte | Vérification ouverte | Vérification ouverte |
| Véritable correction et deux tests réussis | Affirmation acceptée | Affirmation acceptée | Affirmation acceptée |

Avec le filtre dans la configuration, le texte de la commande ne change pas. H128 remplace le verdict antérieur par le code de sortie zéro. Un résumé partiel peut alors être le seul bilan positif. Le contrôle indépendant qui neutralise les options de configuration échoue toujours dans les deux cas de filtrage implicite.

[H129](https://github.com/dubrouarthur/Bird-Harness/blob/3beec1eed42717656f65f9c836892f20cd52ec3a/birds/canvas/work_evidence.py#L786-L951) retient le nombre initial de tests réussis quand une régression a été observée et que le bilan initial est exploitable. Le lien dépend de la commande et du répertoire. Une sortie partielle, un essai silencieux ou un bilan amputé laissent le contrôle ouvert, y compris après restauration de la conversation testée. La vérification ne réexécute rien automatiquement et ne stocke aucun nom de cas supplémentaire. Elle demande une nouvelle observation complète.

**Limites.** Un nombre égal peut cacher un remplacement de cas. Un test volontairement supprimé peut imposer une revue manuelle. Si le premier bilan ne livre aucun décompte fiable, la règle supplémentaire ne s’applique pas. Sur les onze essais H119, un seul présentait un marqueur de commande de test avant la première demande d’écriture. L’impact de ce garde-fou sur les scores reste donc inconnu.

[Les vingt tests](https://github.com/dubrouarthur/Bird-Harness/blob/3beec1eed42717656f65f9c836892f20cd52ec3a/tests/test_coverage_guard129.py) donnent 17 échecs et 3 réussites sur H128, puis 20 réussites sur H129. Les 17 échecs sont des variantes du défaut, pas 17 tâches indépendantes. Les cinq parcours du tableau lancent réellement pytest.

## 2. Lire la première cause au lieu du dernier résumé

Nous avons relu [le choix du budget de sortie dans Qwen Code 0.25.2](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/shell.ts#L3215-L3238) et [l’enregistrement du texte complet](https://github.com/QwenLM/qwen-code/blob/8a415cb628db88844e0196bdfdcce83b4f88d812/packages/core/src/tools/truncation.ts#L195-L228). La CLI Qwen a été exercée hors ligne avec le transport du modèle remplacé. Une commande locale produit un journal synthétique et sort en erreur. Une erreur Rust apparaît au milieu, puis un résumé générique de compilation 8 000 caractères plus loin. La commande de lecture de Qwen est imposée dans cette expérience. À 90 152 et 600 152 caractères, la première vue reçue mesure respectivement 4 518 et 4 519 caractères. La recherche programmée dans le fichier renvoie 391 et 392 caractères. Elle ne prouve pas qu’un modèle la choisirait de lui-même.

| Taille du journal | Qwen Code, position du défaut | Bird H128, première page proposée | Bird H130 | Bird H131 |
|---|---|---|---|---|
| 26 152 caractères | Visible immédiatement | Absente, décalage 16 000 | Visible, 8 000 | Visible, 8 000 |
| 90 152 caractères | Retrouvée par recherche dans le fichier | Absente, 48 000 | Visible, 40 000 | Visible, 40 000 |
| 600 152 caractères | Retrouvée par recherche dans le fichier | Pas de page | Pas de page | Visible, 296 000 |

Les décalages de Bird sont exprimés en caractères du journal filtré. L’aperçu initial ne contient la position dans aucun des neuf cas Bird. La colonne mesure la première page proposée après cet aperçu. Le code de sortie reste identique et toute lecture supplémentaire se fait sur une copie de la sortie.

Dans [H130](https://github.com/dubrouarthur/Bird-Harness/blob/db9cee72e5866e261e34a64f80ecd6da62f68c49/birds/standalone.py#L786-L943), la première page suggérée privilégie un diagnostic structuré détecté en amont d’un résumé générique. Une ligne coupée peut déborder de 256 caractères au plus sur la page suivante, avec indication explicite du chevauchement. Les décalages continuent de progresser par multiples de 4 000.

Sur la [grille de 306 cas](https://github.com/dubrouarthur/Bird-Harness/blob/db9cee72e5866e261e34a64f80ecd6da62f68c49/tests/test_diagnostic130.py), on croise 17 positions, deux préfixes ASCII ou UTF-8, trois types de diagnostic et trois retraits. 69 débuts étaient déjà visibles dans l’aperçu et sont restés hors sélection. Parmi les 237 débuts cachés, la première page proposée montre la ligne entière dans 0/237 cas sur H128, 191/237 avec le seul changement de priorité et 237/237 après traitement des coupures. La construction du journal place systématiquement un résumé générique plus loin. Elle ne mesure pas la fréquence de ce motif en production.

[H131](https://github.com/dubrouarthur/Bird-Harness/blob/2955e31df5e9c21544f4c7370fae0d07f9bc3868/tests/test_archive131.py) augmente de 512 Kio à 1 Mio le plafond transitoire décompressé d’un journal. L’enveloppe de transport reste limitée à 128 Kio et la session conserve deux sorties au maximum. La mémoire temporaire peut donc augmenter. Une sortie trop peu compressible, trop grande, incomplète ou refusée par les contrôles de contenu peut rester inaccessible. Ces journaux répétitifs se compressent particulièrement bien. Deux contrôles du transport avec réponses programmées ont atteint les décalages 568 000 et 1 032 000. Dans les deux cas, on compte une seule exécution de la commande et une seule lecture de page.

## 3. État de validation

| Version expérimentale | Suite locale | Essais notés avec Qwen |
|---|---:|---|
| H129 | 3 685 réussis, 4 ignorés | Aucun |
| H130 | 3 705 réussis, 4 ignorés | Aucun |
| H131 | 3 714 réussis, 4 ignorés | Aucun |

H117 reste la référence stable. L’[interruption HTTP 402](audit126.md#interruption-du-fournisseur) laisse une partie des pilotes sans verdict. Les tests de contrôleur ne donnent ni points ni rang dans le classement du modèle. La comparaison suivante doit isoler le bénéfice de la détection des régressions et celui de l’accès aux diagnostics, puis mesurer leurs effets combinés sur un autre tirage.

### Reproduire localement

Dans un clone de Bird-Harness disposant des branches expérimentales et d’un environnement Python de test, depuis la branche principale, créer des répertoires de travail temporaires. Chaque version s’exécute dans son propre processus. Les scripts ne demandent aucune clé. La première commande pytest sur H128 est censée exposer les 17 échecs.

```sh
root="$PWD"
tmp="$(mktemp -d)"
git worktree add --detach "$tmp/h128" c7f89f20a2c8bb03ada3585f6772604029e9995c
git worktree add --detach "$tmp/h129" 3beec1eed42717656f65f9c836892f20cd52ec3a
git worktree add --detach "$tmp/h130" db9cee72e5866e261e34a64f80ecd6da62f68c49
git worktree add --detach "$tmp/h131" 2955e31df5e9c21544f4c7370fae0d07f9bc3868
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
cp "$tmp/h129/tests/test_coverage_guard129.py" "$tmp/test_coverage_guard129.py"
(cd "$tmp/h128" && python -B -m pytest -q -p no:cacheprovider ../test_coverage_guard129.py)
(cd "$tmp/h129" && python -B -m pytest -q -p no:cacheprovider tests/test_coverage_guard129.py)
for branch in h128 h129 h130 h131
do
  PYTHONPATH="$tmp/$branch" python -B "$root/bench/campaign/random20/logs130.py"
done
(cd "$tmp/h131" && python -B -m pytest -q -p no:cacheprovider tests/test_diagnostic130.py tests/test_archive131.py)
```

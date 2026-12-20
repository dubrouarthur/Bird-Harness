"""Paired closing diagnostics. Read raw measurements only, never infer a rank."""
import csv
from pathlib import Path


LIMITS = {"near87": (16, 18), "wide87": (24, 36)}
BUILDS = ("base", "new")


def rows(stage):
    if stage not in LIMITS:
        raise ValueError(stage)
    with Path(__file__).with_name(stage + ".csv").open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def validate(stage, rows):
    size, cap = LIMITS[stage]
    index = {}
    for raw in rows:
        try:
            r = {k: v if k in ("stop", "build") else int(v) for k, v in raw.items()}
            key = build, j = r["build"], r["case"]
            wide = stage == "wide87"
            binary = "result accepted delivered branch reviewed verified clean repair".split()
            if wide:
                binary.append("staged")
            staged = r["staged"] if wide else r["stage"]
            strict = bool(r["accepted"] and staged and r["verified"] and r["reviewed"] and not r["refused"])
            if (key in index or build not in BUILDS or not 0 <= j < size
                    or any(v < 0 for k, v in r.items() if k not in ("stop", "build"))
                    or any(r[k] not in (0, 1) for k in binary)
                    or not 1 <= r["calls"] <= cap or not r["usd_nano"] or not r["prompt"]
                    or (build == "new" and j < 12 and r["prompted"] != 1)
                    or r["stop"] not in ("horizon","answer")
                    or (r["stop"] == "horizon" and r["calls"] != cap)
                    or r["seed"] != (4 if j < 12 or not wide else 0)
                    or (build == "base" and r["prompted"])
                    or r["first_check"] > r["calls"] or r["first_edit"] > r["calls"]
                    or (wide and (r["last_ready"] > r["calls"] or staged > r["stage"]))
                    or (r["accepted"] and (r["stop"] != "answer" or not all(
                        r[k] for k in ("clean", "branch", "delivered", "before", "after"))))
                    or r["result"] != strict):
                raise ValueError(f"{stage} inconsistent trial {key}")
            index[key] = r
        except (KeyError, TypeError) as err:
            raise ValueError(f"{stage} invalid row") from err
    if len(index) != 2 * size:
        raise ValueError(f"{stage} missing pair")
    return index


def _pair(index, ids, key):
    return tuple(sum(index[b, i][key] for i in ids) for b in BUILDS)


def brief(en, link):
    wide = validate("wide87", rows("wide87"))
    url = f"{link.rstrip('/')}/random20/feedback84"
    a, b = _pair(wide, range(12), "calls")
    c, d = _pair(wide, range(12, 24), "calls")
    x, y = _pair(wide, range(24), "result")
    if en:
        return ["### Experimental Bird 87 · Git", "",
                f"[Bird 86 → 87]({url}/closing87.md) · **{x}/24 → {y}/24** complete within 36 calls. "
                f"Calls after overlapping reads fell from {a} to {b}. With a fresh start they rose from {c} to {d}. "
                f"One synthetic task, 24 variations. [How Bird compares]({url}/leaders87.md). No Hub rank.", ""]
    return ["### Bird 87 expérimentale · Git", "",
            f"[Bird 86 → 87]({url}/closing87.md) · **{x}/24 → {y}/24** parcours terminés en 36 appels maximum. "
            f"Après des lectures répétées, les appels passent de {a} à {b}. En départ libre, de {c} à {d}. "
            f"Un exercice synthétique, 24 variantes. [Comparaison avec les leaders]({url}/leaders87.md). Aucun rang sur le Hub.", ""]


def chart():
    tab = validate("wide87", rows("wide87"))
    colors = ("#526179", "#006d65")
    lines = ['<svg role="img" xmlns="http://www.w3.org/2000/svg" width="800" height="310" viewBox="0 0 800 310">',
             '<title>Appels de Qwen4‑35B‑A3B sur 24 variantes Git</title>',
             '<rect width="800" height="310" fill="#f7f9fc" rx="14"/>',
             '<g font-family="system-ui,sans-serif" fill="#142440">',
             '<text x="26" y="39" font-size="21" font-weight="700">Quand la 87 économise-t-elle des appels ?</text>',
             '<text x="26" y="67" font-size="15">12 variantes par groupe · 36 appels maximum par essai · moins, c’est mieux</text>']
    for k, label in enumerate(("Après relectures", "Départ libre")):
        ids = range(12*k, 12*k+12)
        a, b = _pair(tab, ids, "calls")
        y = 110 + 99*k
        change = f"{100 * (b/a-1):+.1f} %".replace(".", ",").replace("-", "−")
        lines.extend([f'<text x="26" y="{y+7}" font-size="17" font-weight="600">{label}</text>',
                      f'<text x="26" y="{y+35}" font-size="17">{change}</text>'])
        for j, calls in enumerate((a, b)):
            top = y+36*j
            # The same zero-based scale is used for all four bars.
            width = 410*calls/max(_pair(tab, range(12), "calls")+_pair(tab, range(12, 24), "calls"))
            lines.extend([f'<g id="row-{k}-{86+j}" font-size="16">',
                          f'<text x="199" y="{top+6}">Bird {86+j}</text>',
                          f'<rect x="272" y="{top-10}" width="{width:.2f}" height="20" rx="4" fill="{colors[j]}"/>',
                          f'<text x="699" y="{top+6}" font-weight="700">{calls}</text>', '</g>'])
    return "\n".join([*lines, "</g>", "</svg>", ""])


def details():
    lines = [
        "# Bird 86 et 87 · Quand le travail est-il terminé ?", "",
        "[Code expérimental](https://github.com/dubrouarthur/Bird-Harness/tree/63ecd5e0fa65c5f560bbf1bf4efa5a9ce6f32b17) · "
        "[Référence stable](https://github.com/dubrouarthur/Bird-Harness/tree/0f4913ae60b3f74025f33be2bceeab171f710c9e) · "
        "[Comparaison avec les leaders](leaders87.md)", "",
        "![Appels cumulés de chaque version pour les deux groupes de la série longue](closing87.svg)", "",
        "Bird 87 invite une seule fois à tester une hypothèse ou à cibler l’information manquante "
        "après trois lectures successives apportant chacune au plus 20 % de lignes nouvelles et au moins "
        "une ligne nouvelle, avant écriture ou contrôle. La 86 reste la version stable.", "",
        "Chaque cellule compare Bird 86 → Bird 87 sur les mêmes variantes au sein de chaque ligne. "
        "Un commit correct contient exactement les changements attendus. Pour terminer, il faut aussi "
        "respecter la branche demandée, tester avant et après, revoir les modifications, les indexer, "
        "confirmer un état Git propre et répondre dans le délai sans action refusée.", "",
        "| Appels max. | Départ | Paires | Commit correct | Statut propre contrôlé | Terminé | Appels cumulés | Coût modèle (USD) | Rappel détecté¹ |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    extra = []
    for stage, (size, cap) in LIMITS.items():
        tab = validate(stage, rows(stage))
        for start, end, label in [(0, 12, "Lectures répétées"), (12, size, "Lectures contiguës" if cap == 18 else "Libre")]:
            ids = range(start, end)
            cells = []
            for key in ("delivered", "verified", "result", "calls", "usd_nano"):
                vals = _pair(tab, ids, key)
                cells.append(" → ".join(f"{v / 1e9:.5f}" if key == "usd_nano" else str(v) for v in vals))
            cells.append(" → ".join(str(sum(tab[b, i]["prompted"] > 0 for i in ids)) for b in BUILDS))
            lines.append(f"| {cap} | {label} | {len(ids)} | " + " | ".join(cells) + " |")
            delta = [tab["new", i]["result"] - tab["base", i]["result"] for i in ids]
            counts = [str(delta.count(v)) + " " + noun + ("s" if delta.count(v) > 1 else "")
                      for v, noun in [(1, "gain"), (-1, "recul"), (0, "égalité")]]
            extra.append(f"- {cap} appels, {label.lower()} · " + ", ".join(counts) + ".")
    lines += [
        "", "¹ Nombre de trajectoires où le banc a repéré le texte du rappel dans le contexte préparé. "
        "Ce signal ne prouve pas que le modèle a suivi le conseil.", "", *extra, "",
        "## Ce que les deux séries permettent de conclure", "",
        "Qwen4‑35B‑A3B, fournisseur Pearl Research, effort élevé, température 0. Le modèle modifie deux "
        "valeurs JSON. Une variante sur deux demande une branche. Les lectures imposées précèdent "
        "les appels comptés. Un départ libre ne contient aucune lecture imposée.", "",
        "À 18 appels, un git add réussi suffit pour l’indexation. À 36, le banc contrôle aussi le contenu "
        "indexé. Les valeurs, l’ordre des essais et les témoins changent. La différence entre les séries "
        "ne mesure donc pas isolément l’effet du plafond. Un arrêt après validation Git peut empêcher "
        "la réponse finale sans invalider le fichier livré.", "",
        "Les paires dérivent d’un même exercice. Elles ne permettent ni d’attribuer un effet causal général "
        "au rappel ni de calculer un classement Harness Hub.", "",
        "[Script 18 appels](near87.sh) · [Données](near87.csv) · "
        "[Script 36 appels](wide87.sh) · [Données](wide87.csv)", "",
    ]
    w = validate("wide87", rows("wide87"))
    calls = _pair(w, range(12), "calls")
    ready = _pair(w, range(12), "last_ready")
    after = tuple(x-y for x, y in zip(calls, ready))
    if all(r["last_ready"] > 0 for r in w.values()):
        lines.extend([
            "## Où les appels sont économisés", "",
            f"Sur les 12 paires avec relectures de la série longue, les premiers contrôles Git et de test "
            f"réunis représentent {ready[0]} → {ready[1]} appels cumulés. Après ce point, réponse comprise, "
            f"il reste {after[0]} → {after[1]} appels. L’économie observée se situe donc avant ce point.", "",
            "Dans ce lanceur, last_ready est le premier instant enregistré où un état propre a été observé "
            "après le commit et où le fichier testé, revu et indexé correspond au contenu local après un test initial en échec. "
            "Le verdict final vérifie aussi la branche et le contenu du commit. Ce compteur ne suffit pas pour arrêter l’agent.", "",
        ])
    lines.extend(["## Reproduire", "",
                  "Dans un environnement Python 3.12 isolé et éphémère avec Git et un accès réseau, lancer "
                  "`bash near87.sh dry` ou `bash wide87.sh dry` pour tester le câblage sans inférence. "
                  "Le mode `--live` utilise HF_TOKEN et engage des frais d’inférence. Les coûts du tableau "
                  "proviennent des réponses du fournisseur et excluent les machines. Les lanceurs publiés "
                  "ajoutent un répertoire temporaire et un mode hors inférence par défaut.", ""])

    return "\n".join(lines)


if __name__ == "__main__":
    print(details(), end="")

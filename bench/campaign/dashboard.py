"""Generate bilingual dashboard fragments from receipts. No hosted services."""
import csv
import io
from pathlib import Path

from ovh159 import ds161, ds162, local162, ovh161, results as git159, view161, view162
from ovh154 import summary as ovh154_summary
from ovh155 import summary as ovh155_summary
from ovh157 import deepswe as ds157, diagnose as diag157, summary as ovh157_summary
from random20 import chart119, chart146, graph102, map138, paired88, progress141
from random20 import live79, progression, results
from random20.feedback84 import closing87, report as feedback
from round35 import expanded, report
from round34 import report as previous
from trends import fixed_score, score_svg

ROOT = Path(__file__).parent


def panels():
    first = report.read(report.HERE / "trials.csv")
    extra = report.HERE / "stage2.csv"
    if not extra.exists():
        return report.validate(first), "report"
    second = report.read(extra)
    return expanded.validate(first, second), "expanded"


def generate():
    data = io.StringIO()
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(["series", "passed", "graded", "local_usd", "index_70_30", "indicative_position"])
    for row in fixed_score.rows():
        index = row["score"]
        writer.writerow([row["label"], row["wins"], 9, f"{row['usd']:.9f}",
                         "" if index is None else f"{index:.4f}", row["rank"]])
    files = {"trends/fixed_score.csv": data.getvalue()}
    files["ovh159/ds162.md"] = ds162.report(ds162.parse(ds162.SOURCE.read_bytes())) + "\n"
    files["ovh159/local162.md"] = local162.report(local162.load()) + "\n"
    files["ovh159/contrast162.md"] = view162.contrast()
    trials161 = view161.load()
    files["ovh159/ovh161.md"] = ovh161.report(trials161)
    files["ovh159/ds161.md"] = ds161.report(ds161.parse(ds161.SOURCE.read_bytes())) + "\n"
    files["ovh159/progress.svg"] = git159.chart()
    files["ovh159/results.md"] = git159.report()
    files["ovh157/comparison.svg"] = ovh157_summary.chart(ovh157_summary.frozen())
    files["ovh157/deepswe.md"] = ds157.render()
    files["ovh157/results.md"] = diag157.render()
    files["ovh155/comparison.svg"] = ovh155_summary.chart(ovh155_summary.frozen())
    files["ovh154/calls.svg"] = ovh154_summary.graph(ovh154_summary.frozen())
    files["random20/feedback84/closing87.md"] = closing87.details()
    files["random20/feedback84/closing87.svg"] = closing87.chart()
    files["random20/paired88.md"] = paired88.details()
    files["random20/paired88.svg"] = paired88.chart()
    files["random20/go102.svg"] = graph102.render()
    files["random20/scores.md"] = results.report()
    for en, code in ((True, "en"), (False, "fr")):
        files[f"ovh159/git161-{code}.svg"] = view161.chart(en, trials161)
        files[f"random20/draw138-{code}.svg"] = map138.render(en)
        files[f"random20/calls146-{code}.svg"] = chart146.render(en)
        files[f"random20/progress141-{code}.svg"] = progress141.render(en)
        if paired := chart119.render(en):
            files[f"random20/paired119-{code}.svg"] = paired
        files[f"random20/feedback84/versions-{code}.svg"] = feedback.version_chart(en)
        files[f"random20/feedback84/comparison86-{code}.svg"] = feedback.lookup_chart(en)
        files[f"random20/progression-{code}.svg"] = progression.render(en)
        files[f"trends/score-{code}.svg"] = score_svg.render(en)
    extra = report.HERE / "stage2.csv"
    if extra.exists():
        parts = (report.read(report.HERE / "trials.csv"), report.read(extra))
        files["round35/expanded.md"] = expanded.report(*parts)
        files["round35/expanded.svg"] = expanded.chart(*parts)
    return files


def research_links(en):
    """Keep earlier Git and Python comparisons accessible without mixing sample sizes."""
    root = ovh157_summary.URL.rsplit("/", 1)[0]
    label = ("DeepSWE · matched calls and failed deliveries" if en else "DeepSWE · appels et échecs de livraison")
    previous = ("Earlier Git trials" if en else "Essais Git précédents")
    return [f"[{label}]({root}/ovh157/deepswe.md) · [{previous}]({root}/ovh155) · [Python]({root}/ovh154)"]


def readme(en, link):
    """Keep earlier campaigns in the benchmark reports linked from the two landing pages."""
    bench = Path(link).parent.as_posix()
    history = f"[Earlier results]({bench}/README.md)" if en else f"[Résultats précédents]({bench}/resultats.md)"
    label = "Previous panels and local rankings" if en else "Séries précédentes et classements locaux"
    return [view162.brief(en), "", view161.image(en, link), "", git159.brief(en), "",
            f"<details><summary>{label}</summary>", "", ovh157_summary.brief(en), "", *research_links(en),
            "", *paired88.brief(en, link), *feedback.overview(en, link), *feedback.history(en, link),
            *closing87.brief(en, link), *live79.brief(en, link, compact=True), history, "", "</details>"]


def dashboard(en, link):
    tr = lambda a, b: a if en else b
    def number(x, places):
        text = f"{x:.{places}f}"
        return text if en else text.replace(".", ",")
    arms, artifact = panels()
    count = len(arms[0]) // 3
    lines = [view162.brief(en), "", view161.image(en, link), "", git159.brief(en), "", ovh157_summary.brief(en), "", *research_links(en), ""] + paired88.brief(en, link) + results.table(en, link)
    lines += [tr("### Development pilot · same tasks for both versions",
                 "### Pilote de développement · mêmes tâches pour les deux versions"), "",
              tr("| Bird | Terminal coverage | Full coverage | Passed | Score | Calls | Inference USD |",
                 "| Bird | Part du terminal | Part du total | Réussis | Score | Appels | Inférence USD |"),
              "|---|---:|---:|---:|---:|---:|---:|"]
    reserves = []
    for label, arm in zip(("0.1.3", "0.1.4"), arms, strict=True):
        wins = previous.wins(arm)
        paid, held, _ = previous.costs(arm)
        if held:
            reserves.append(f"{label} · {number(held,2)} USD")
        lines.append(f"| {label} | {count}/87 · {number(100*count/87,2)} % | "
                     f"{count}/195 · {number(100*count/195,2)} % | {wins}/{len(arm)} | "
                     f"{number(100*wins/len(arm),1)} % | {report.total(arm, 'calls')} | {number(paid,5)} |")
    if reserves:
        lines += ["", tr("Only settled usage is shown. Unconfirmed reservations for requests at timeout",
                        "Seuls les montants confirmés sont affichés. Réserves sur les requêtes à l’échéance")
                  + " · " + ", ".join(reserves) + ". " + tr("Cost rankings are pending.", "Classements de coût suspendus.")]
    lines += ["", tr(f"[Task scores and positions]({link}/round35/{artifact}.md) · Three attempts per task. The pilot and random draw are separate.",
                     f"[Détails et positions]({link}/round35/{artifact}.md) · Trois essais par tâche. Le pilote et le tirage aléatoire sont distincts."), "",
              tr("### Evolution on three shared tasks", "### Évolution sur trois tâches communes"), "",
              f"![{tr('Scores and positions', 'Scores et positions')}]({link}/trends/score-{tr('en','fr')}.svg)", "",
              tr("Nine local trials per point. We selected the three tasks common to every series shown. The 70/30 index uses the same 25 public controls. Output limits changed in #34. Missing scores stay blank.",
                 "Neuf essais locaux par point. La sélection reprend les trois tâches communes aux séries représentées. L’indice 70/30 utilise les mêmes 25 références publiques. Les limites de sortie ont changé en série 34. Les indices manquants restent vides."),
              "", tr(f"[All iterations]({link}/trends/history.md) · [Data]({link}/trends/fixed_score.csv) · [Office results]({link}/trends/README.md) · [Harness Hub comparison]({link}/twelve/leaderboard.md)",
                     f"[Toutes les itérations]({link}/trends/history.md) · [Données]({link}/trends/fixed_score.csv) · [Résultats Office]({link}/trends/README.md) · [Comparaison Harness Hub]({link}/twelve/leaderboard.md)"), ""]
    return lines

"""Generate the short and detailed Qwen tables from one frozen reference and the local trials."""
import csv
import hashlib
from pathlib import Path
from statistics import median

from . import summary as panel

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parents[1] / "harness-hub-0.1.19.csv"
SHA = "b136f955ae96d22f043b973e27a44b9a4fe39c21f8aee6e0d159a8051f04944f"
DISPLAY = dict(zip(
    "claude-code openhands-sdk deepseek-harness grok-build qwen-code zcode kimi-code fx goose openclaw hermes mini-swe-agent bionic antigravity copilot-cli cline oh-my-pi opencode oppi codex reasonix pi crush minimax-code mistral-vibe".split(),
    ("Claude Code", "OpenHands SDK", "DeepSeek Harness", "Grok Build", "Qwen Code", "ZCode", "Kimi Code",
     "fx", "goose", "OpenClaw", "Hermes Agent", "mini-swe-agent", "Bionic", "Antigravity", "Copilot CLI", "Cline",
     "Oh My Pi", "OpenCode", "oppi", "Codex", "Reasonix", "pi", "Crush", "MiniMax Code", "Mistral Vibe"),
    strict=True))


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def reference():
    if hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest() != SHA:
        raise ValueError("Validate the new Harness Hub release before changing the comparison")
    rows = [r for r in read(SNAPSHOT) if r["model"] == "Qwen/Qwen4-35B-A3B-FP8" and r["effort"] == "high"]
    subset = read(HERE / "references/counts.csv")
    if len(rows) != len(subset) or len(rows) != 25 or any(int(r["n_scored"]) != 585 for r in rows):
        raise ValueError("Incomplete Qwen panel")
    pool = {r["harness"]: r for r in rows}
    local = {r["harness"]: r for r in subset}
    if set(pool) != set(local) or set(local) != set(DISPLAY):
        raise ValueError("Inconsistent harness names")
    for r in subset:
        if sum(int(r[t]) for t in panel.TASKS) != int(r["total"]) or any(int(r[t]) not in range(4) for t in panel.TASKS):
            raise ValueError("Reference panel changed")
    return pool, local


def pct(r, k):
    return f"{100 * float(r[k]):.2f}%"


def leaders(pool, key, *, cheapest=False):
    best = (min if cheapest else max)(float(r[key]) for r in pool.values())
    return ", ".join(sorted(DISPLAY[h] for h, row in pool.items() if float(row[key]) == best)), best


def positioning(trials):
    """Descriptive insertion among public point estimates. Do not mix samples or bills."""
    from collections import Counter
    from decimal import Decimal as D
    from next24 import compare

    controls = compare.public_slices()[0]
    expected = {(r["task"], int(r["attempt"])) for r in compare.local33()}
    if (len(trials) != len(expected) or {(r["task"], int(r["attempt"])) for r in trials} != expected
            or len({(r["candidate"], r["protocol"]) for r in trials}) != 1
            or any(r["verdict"] not in ("pass", "fail") or r["model"] != "Qwen4-35B-A3B"
                   or r["effort"] != "high" for r in trials)):
        raise ValueError("A local position requires one entire matched terminal panel")
    n = len(trials)
    wins = Counter(r["task"] for r in trials if r["verdict"] == "pass")
    _, cost = compare.sensitivity(trials)
    if cost <= 0 or not wins:
        raise ValueError("Cannot display cost per solved trial")
    ours = dict(passes=sum(wins.values()), pass_all3=D(sum(v == 3 for v in wins.values())) / len(panel.TASKS),
                hlb_usd_per_trial=cost / n, hlb_usd_per_pass=cost / sum(wins.values()),
                calls_per_trial=D(sum(int(r["calls"]) for r in trials)) / n,
                agent_s_per_trial=sum(D(r["seconds"]) for r in trials) / n)
    entries = dict(controls, bird=ours)
    high = max(r["passes"] for r in entries.values())
    low = min(r["hlb_usd_per_trial"] for r in entries.values())
    for r in entries.values():
        r["relative"] = 70 * D(r["passes"]) / high + 30 * low / r["hlb_usd_per_trial"]
    result = {}
    for key, value in ours.items():
        direction = 1 if key in ("passes", "pass_all3", "relative") else -1
        best = direction * max(direction * r[key] for r in controls.values())
        leaders = sorted(DISPLAY[h] for h, row in controls.items() if row[key] == best)
        ahead = sum(direction * (r[key] - value) > 0 for r in controls.values())
        tied = sum(r[key] == value for r in controls.values())
        result[key] = (value, best, ", ".join(leaders), ahead + 1, tied)
    return result


def scorecard(en, link, trials, series):
    lang = lambda eng, fr: eng if en else fr
    table = positioning(trials)
    lines = [lang(f"| 12 terminal tasks | Bird #{series} · local | Position¹ | Best of 25 · Harbor |",
                  f"| 12 tâches de terminal | Bird {series} · local | Position¹ | Meilleure des 25 références · Harbor |"),
             "|---|---:|---:|---|"]
    for key, label, decimals, suffix in [
        ("passes", lang("Resolution", "Résolution"), 0, "/36"),
        ("pass_all3", lang("All 3 attempts passed", "Trois réussites sur trois"), 1, " %"),
        ("relative", lang("Overall 70/30²", "Global 70/30²"), 2, ""),
        ("hlb_usd_per_trial", lang("USD per trial²", "USD par essai²"), 5, ""),
        ("hlb_usd_per_pass", lang("USD per solve²", "USD par réussite²"), 5, ""),
        ("calls_per_trial", lang("Calls per trial", "Appels par essai"), 1, ""),
        ("agent_s_per_trial", lang("Seconds per trial³", "Secondes par essai³"), 1, ""),
    ]:
        value, best, names, order, ties = table[key]
        def show(x):
            z = f"{(100*x if suffix == ' %' else x):.{decimals}f}" + suffix
            return z if en else z.replace(".", ",")
        place = ("=" if ties else "") + f"{order}/26"
        lines.append(f"| {label} | **{show(value)}** | {place} | {show(best)} · {names} |")
    lines += ["", lang("¹ Bird inserted among 25 public results on the same tasks. = means an exact tie. Descriptive order only. Different runners and stopping rules. **No official Bird rank.**",
                       "¹ Position indicative de Bird parmi 25 résultats publics sur les mêmes tâches. = signale une égalité exacte. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel pour Bird.**"), "",
              lang(f"² [Estimated at board prices]({link}/next24/comparison.md) using local token counts. The 70/30 index is normalized on these 26 observations. ³ Times use different clocks and machines. No speed advantage can be inferred.",
                   f"² [Simulation aux tarifs du classement]({link}/next24/comparison.md) sur les volumes de Bird. L’indice 70/30 est normalisé sur ces 26 observations. ³ Les machines et le chronométrage diffèrent. Aucun avantage de vitesse démontré."), ""]
    return lines


def detailed(trials):
    pool, local = reference()
    panel.check(trials, panel.TASKS, panel.CANDIDATE)
    passes = sum(r["verdict"] == "pass" for r in trials)
    lines = ["# Qwen4‑35B‑A3B · résultats détaillés", "",
             *paired_update(False, ".."),
             "## Classement Harness Hub 0.1.19", "",
             "Relevé vérifié le 19 décembre 2026. Qwen4‑35B‑A3B‑FP8 en effort élevé, 87 tâches Terminal-Bench et 108 DeepSWE, trois essais chacune. La macro donne le même poids aux deux bancs. Le rang et les égalités proviennent de Harness Hub. Les 18 harnais du premier groupe sont triés par valeur observée. Le score global 70/30 intègre aussi le coût.", "",
             "| Rang macro | Harnais | Macro | IC à 95 % | TB 2.1 | DeepSWE | 3 sur 3 | USD/essai | Global 70/30 |",
             "|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    lines.append("| — | **Bird** | **Non évalué sur les 195 tâches** | — | — | — | — | — | — |")
    for h in sorted(pool, key=lambda x: (int(pool[x]["rank"]), -float(pool[x]["macro"]))):
        r = pool[h]
        lines.append(f"| {r['rank']} | {DISPLAY[h]} | {pct(r, 'macro')} | {pct(r,'ci_low')}–{pct(r,'ci_high')} | "
                     f"{pct(r,'terminal-bench-2.1')} | {pct(r,'deep-swe')} | {pct(r,'pass_all3')} | "
                     f"{float(r['cost_per_trial']):.5f} | {float(r['overall']):.2f} |")
    lines += ["", "[Classement officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard) · [Données complètes](../../harness-hub-0.1.19.csv) · [Méthode](../../ranking.md)", "",
              "## Les mêmes douze tâches de terminal", "",
              f"**Bird 33 en local obtient {passes}/36.** Les 25 harnais ont effectué ces mêmes tâches sous Harbor. Leurs notes sur ce sous-ensemble proviennent des 900 essais publics notés, hors deux erreurs d’infrastructure. Bird utilise un exécuteur, un compteur et des règles d’arrêt différents. Il reste hors du classement officiel.", "",
              "| Tâche | Bird 33, local | Copilot CLI | mini-swe-agent | Claude Code | Médiane des 25 |",
              "|---|---:|---:|---:|---:|---:|"]
    for task in panel.TASKS:
        wins = sum(r["verdict"] == "pass" for r in trials if r["task"] == task)
        values = [wins, *(local[h][task] for h in ("copilot-cli", "mini-swe-agent", "claude-code")),
                  median(int(r[task]) for r in local.values())]
        lines.append(f"| `{task}` | " + " | ".join(f"{p}/3" for p in values) + " |")
    totals = [passes, *(local[h]["total"] for h in ("copilot-cli", "mini-swe-agent", "claude-code")),
              median(int(r["total"]) for r in local.values())]
    lines += ["| **Total** | " + " | ".join(f"**{p}/36**" for p in totals) + " |", "",
              "La médiane du total est calculée sur les totaux de chaque harnais. Elle peut différer de la somme des médianes par tâche.", "",
              "[36 essais de Bird](trials.csv) · [Résultats des 25 harnais par tâche](references/counts.csv) · [Coûts, appels et durées](references/resources.md) · [Évolution de Bird](README.md)", ""]
    lines += ["## Position indicative de Bird sur le terminal", "", *scorecard(False, "..", trials, 33)]
    return "\n".join(lines)


def paired_update(en, link):
    """Use only the common, fully observed trials. Keep unlike panels separate."""
    lang = lambda eng, fr: eng if en else fr
    from round34 import report as comparison
    from next24 import compare

    updates = []
    pilot = HERE.parent / "round35/trials.csv"
    if pilot.exists():
        from round35 import report
        arms = report.validate(read(pilot))
        score = " → ".join(f"{comparison.wins(arm)}/12" for arm in arms)
        calls = " → ".join(str(report.total(arm, "calls")) for arm in arms)
        cost = " → ".join(f"{comparison.costs(arm)[0]:.4f}" for arm in arms)
        detail = f"{link}/round35/report.md"
        if en:
            updates += [f"**Stable → Bird 35 · {score}.** Four tasks × three attempts per version. "
                        f"{calls} calls, {cost} USD in total per arm. [Local pilot and positions]({detail}).", ""]
        else:
            updates += [f"**Stable → Bird 35 · {score}.** Quatre tâches × trois essais par version. "
                        f"{calls} appels, {cost.replace('.', ',')} USD au total par version. [Pilote et positions]({detail}).", ""]
        controls, _ = compare.inputs()
        measurements = comparison.positions(controls, list(report.LIMITS), *arms)[2:]
        updates += [lang("| Local pilot · 4 tasks | Stable | Position | Bird 35 | Position | Best public result |",
                         "| Pilote local · 4 tâches | Stable | Position | Bird 35 | Position | Meilleur résultat public |"),
                    "|---|---:|---:|---:|---:|---|"]
        labels = ["Passes out of 12", "Tasks at 3/3", "Simulated USD/trial", "Simulated USD/solve",
                  "Simulated 70/30", "Calls/trial", "Seconds/trial"]
        for row, title in zip(measurements, labels, strict=True):
            cells = [x.strip() for x in row.strip("|").split("|")]
            if en:
                cells[0] = title
                for i in [1, 3, 5]:
                    value, sep, names = cells[i].partition(" · ")
                    cells[i] = value.replace(",", ".") + sep + names
            updates.append("| " + " | ".join(cells) + " |")
        updates += ["", lang("Each Bird version is compared separately with 25 public results. = indicates a tie. Different runners and stopping rules. **No official Bird rank.**",
                             "Chaque version de Bird est comparée séparément à 25 résultats publics. = indique une égalité. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel de Bird.**"), ""]
        updates += [lang(
            f"[9 Office exports]({link}/round35/office/README.md) · [16 injected recovery faults]({link}/round35/concurrency/README.md) · [Git and retry experiments]({link}/round35/followup.md). Scored separately.",
            f"[9 exports Office]({link}/round35/office/README.md) · [16 défauts de reprise simulés]({link}/round35/concurrency/README.md) · [Expériences Git et nouvelles tentatives]({link}/round35/followup.md). Évaluations distinctes."), ""]
    archive = HERE.parent / "round34/trials.csv"
    if not archive.exists():
        return updates
    rows = read(archive)
    comparison.validate(rows)
    previous = comparison.bucket([dict(r, verdict="interrupted") if r["stop"] == "budget" else r
                                  for r in compare.local33()])
    current = comparison.bucket(rows)
    data, groups = compare.inputs()
    names = comparison.paired(previous, current, groups[compare.prices.TB])
    if not names:
        raise ValueError("No complete comparison")
    arms = [[r for task in names for r in comparison.trio(pool, task)] for pool in (previous, current)]
    code = [r for r in rows if r["panel"] == comparison.REPO and r["verdict"] in comparison.SCORED]
    check = f"{comparison.wins(code)}/{len(code)}"
    score = " → ".join(f"{comparison.wins(arm)}/{len(arm)}" for arm in arms)
    calls = " → ".join(str(sum(int(r["calls"]) for r in arm)) for arm in arms)
    title = f"**Bird 33 → 34 · {score}**"
    detail = f"{link}/round34/report.md"
    if en:
        updates += [f"{title} on {len(names)} shared terminal tasks, {calls} calls. "
                    f"Local repository checks {check}. Candidate withheld. [Results, comparison and exclusions]({detail}).", ""]
    else:
        updates += [f"{title} sur {len(names)} tâches communes au terminal, {calls} appels. "
                    f"Contrôles locaux sur dépôts {check}. Candidat écarté. [Résultats, positions et exclusions]({detail}).", ""]
    return updates


def short(en, link, a, b, added, total):
    pool, local = reference()
    macro, rate = leaders(pool, "macro")
    overall, index = leaders(pool, "overall")
    cheap, cost = leaders(pool, "cost_per_trial", cheapest=True)
    names, best = leaders(local, "total")
    wins = total["passes"]
    delta = wins - int(best)
    n = sum(int(r["rank"]) == 1 for r in pool.values())
    lang = lambda eng, fr: eng if en else fr
    num = lambda x, d=2: f"{float(x):.{d}f}".replace(".", "." if en else ",")
    gap = lang(f"{abs(delta)} fewer passes", f"{abs(delta)} réussites de moins") if delta < 0 else (
        lang("same count", "même total") if not delta else lang(f"{delta} more passes", f"{delta} réussites de plus"))
    rows = ["## Qwen4‑35B‑A3B · " + lang("Leaderboard and results", "Classement et résultats"), "",
            *paired_update(en, link),
            lang(f"**Bird #33 · {wins}/36 locally ({num(100*wins/36,1)}%).** {names} each scored {int(best)}/36 on the same 12 Terminal-Bench tasks under Harbor. Bird recorded {gap}. Local bill **{num(float(total['usd'])/total['trials'],5)} USD/trial**.",
                 f"**Bird 33 · {wins}/36 en local ({num(100*wins/36,1)} %).** {names} obtiennent chacun {int(best)}/36 sur les mêmes 12 tâches Terminal-Bench sous Harbor. Bird totalise {gap}. Facture locale de **{num(float(total['usd'])/total['trials'],5)} USD par essai**."), "",
            *scorecard(en, link, read(HERE / "trials.csv"), 33),
            lang(f"[What would it take to lead?]({link}/round34/frontier.md) At Bird #33’s simulated unit cost, 32/36 would lead on this slice. At 30/36, aim below $0.00504 per trial. [21 Git delivery fixtures]({link}/round34/delivery/README.md) test the grader separately.",
                 f"[Quelle cible pour passer devant ?]({link}/round34/frontier.md) Avec le coût simulé de Bird 33, il faudrait 32/36 sur ce panel. Avec 30/36, viser moins de 0,00504 USD par essai. [21 scénarios Git synthétiques]({link}/round34/delivery/README.md) vérifient le correcteur séparément."), "",
            lang(f"[Experiment 35 · finding missing tests]({link}/round35/contrast/README.md) Two inputs separate three pairs of competing patches on synthetic fixtures. No model score.",
                 f"[Expérience 35 · trouver les tests manquants]({link}/round35/contrast/README.md) Deux entrées distinguent trois paires de correctifs sur des cas synthétiques. Aucun score modèle."), "",
            lang("<details><summary>Full Harness Hub · 195 tasks</summary>", "<details><summary>Classement complet Harness Hub · 195 tâches</summary>"), "",
            lang("| Harness Hub · 195 tasks | Bird | Best observed value | Harness |", "| Harness Hub · 195 tâches | Bird | Meilleure valeur observée | Harnais |"),
            "|---|---|---:|---|",
            f"| {lang('Resolution', 'Résolution')} | {lang('Unranked', 'Non classé')} | {num(100*rate)} % | {macro} |",
            f"| {lang('Overall', 'Global')} 70/30 | {lang('Unranked', 'Non classé')} | {num(index)} | {overall} |",
            f"| {lang('Cost per trial', 'Coût par essai')} | {lang('Not measured', 'Non mesuré')} | {num(cost,5)} USD | {cheap} |", "",
            lang(f"High effort · 585 trials per harness · {n} harnesses tied in the first resolution group · 0.1.19.",
                 f"Effort élevé · 585 essais par harnais · {n} ex æquo dans le premier groupe de résolution · 0.1.19."), "",
            "</details>", "",
            lang("| Bird · local trials | Passed | Total USD | Seconds/trial |", "| Bird · essais locaux | Réussis | Total USD | Secondes/essai |"),
            "|---|---:|---:|---:|"]
    for r, label in ((a, lang("#32 · original six", "32 · six communes")), (b, lang("#33 · same six", "33 · six communes")),
                     (added, lang("#33 · six additions", "33 · six ajouts")), (total, lang("**#33 · all twelve**", "**33 · douze tâches**"))):
        rows.append(f"| {label} | {r['passes']}/{r['trials']} | {num(r['usd'],5)} | {num(r['seconds_per_trial'],1)} |")
    rows += ["", lang("**Expanded reference · 24 tasks.** OpenHands SDK led this development subset with 56/72 across Terminal-Bench and DeepSWE. Bird has no comparable 72-trial result.",
                     "**Panel élargi à 24 tâches.** OpenHands SDK obtient le meilleur total observé sur cette sélection Terminal-Bench et DeepSWE avec 56/72. Bird n’a pas encore de résultat comparable sur 72 essais."), ""]
    rows += [lang("CLI 0.1.6 flags regressions after edits and scopes an anonymous Git identity to explicit local commits in isolated repositories. Series 35 measures 0.1.4. No ranking is inferred for 0.1.6.",
                      "La CLI 0.1.6 signale les régressions après modification et limite l’identité Git temporaire aux commits demandés dans les dépôts isolés. La série 35 évalue la 0.1.4. La 0.1.6 reste sans classement."), "",
             " · ".join(f"[{title}]({link}/{url})" for title, url in [
                 (lang("25 harnesses and task scores", "25 harnais et scores par tâche"), "twelve/leaderboard.md"),
                 (lang("Trends by benchmark", "Courbes par benchmark"), "trends/README.md"),
                 (lang("24 tasks and 25 harnesses", "24 tâches et 25 harnais"), "next24/comparison.md"),
                 (lang("Iteration 34", "Itération 34"), "diagnostics34/README.md"),
                 (lang("Costs and method", "Coûts et méthode"), "twelve/README.md"),
                 (lang("36 attempts", "36 essais"), "twelve/trials.csv"),
                 (lang("Git fix", "Correction Git"), "git-review/README.md"),
                 (lang("History and Office", "Historique et bureautique"), "README.md")]), ""]
    return rows

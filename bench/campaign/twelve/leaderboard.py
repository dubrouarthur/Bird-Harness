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


def detailed(trials):
    pool, local = reference()
    panel.check(trials, panel.TASKS, panel.CANDIDATE)
    passes = sum(r["verdict"] == "pass" for r in trials)
    lines = ["# Qwen4‑35B‑A3B · résultats détaillés", "",
             "## Classement Harness Hub 0.1.19", "",
             "Relevé vérifié le 19 décembre 2026. Qwen4‑35B‑A3B‑FP8 en effort élevé, 87 tâches Terminal-Bench et 108 DeepSWE, trois essais chacune. La macro donne le même poids aux deux bancs. Le rang et les égalités proviennent de Harness Hub. Les 18 harnais du premier groupe sont triés par valeur observée. Le score global 70/30 intègre aussi le coût.", "",
             "| Rang macro | Harnais | Macro | IC à 95 % | TB 2.1 | DeepSWE | 3 sur 3 | USD/essai | Global 70/30 |",
             "|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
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
    return "\n".join(lines)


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
            lang(f"**Bird #33 · {wins}/36 locally ({num(100*wins/36,1)}%).** {names} each scored {int(best)}/36 on the same 12 Terminal-Bench tasks under Harbor. Bird recorded {gap}. Different environments and stop rules. **No official Bird rank.**",
                 f"**Bird 33 · {wins}/36 en local ({num(100*wins/36,1)} %).** {names} obtiennent chacun {int(best)}/36 sur les mêmes 12 tâches Terminal-Bench sous Harbor. Bird totalise {gap}. Les environnements et les règles d’arrêt diffèrent. **Bird reste hors classement officiel.**"), "",
            lang("| Harness Hub · 195 tasks | Best observed value | Harness |", "| Harness Hub · 195 tâches | Meilleure valeur observée | Harnais |"),
            "|---|---:|---|",
            f"| {lang('Resolution', 'Résolution')} | {num(100*rate)} % | {macro} |",
            f"| {lang('Overall', 'Global')} 70/30 | {num(index)} | {overall} |",
            f"| {lang('Cost per trial', 'Coût par essai')} | {num(cost,5)} USD | {cheap} |", "",
            lang(f"High effort · 585 trials per harness · {n} harnesses tied in the first resolution group · 0.1.19.",
                 f"Effort élevé · 585 essais par harnais · {n} ex æquo dans le premier groupe de résolution · 0.1.19."), "",
            lang("| Bird · local trials | Passed | Total USD | Seconds/trial |", "| Bird · essais locaux | Réussis | Total USD | Secondes/essai |"),
            "|---|---:|---:|---:|"]
    for r, label in ((a, lang("#32 · original six", "32 · six communes")), (b, lang("#33 · same six", "33 · six communes")),
                     (added, lang("#33 · six additions", "33 · six ajouts")), (total, lang("**#33 · all twelve**", "**33 · douze tâches**"))):
        rows.append(f"| {label} | {r['passes']}/{r['trials']} | {num(r['usd'],5)} | {num(r['seconds_per_trial'],1)} |")
    rows += ["", lang("**Expanded reference · 24 tasks.** OpenHands SDK led this development subset with 56/72 across Terminal-Bench and DeepSWE. Bird has no comparable 72-trial result.",
                     "**Panel élargi à 24 tâches.** OpenHands SDK obtient le meilleur total observé sur cette sélection Terminal-Bench et DeepSWE avec 56/72. Bird n’a pas encore de résultat comparable sur 72 essais."), ""]
    rows += [lang("Candidate #33 lost ground on the original six tasks. The distributed code keeps #31 with an independently tested Git fix.",
                      "Le candidat 33 recule sur les six tâches communes. La version distribuée conserve la série 31 avec une correction Git testée séparément."), "",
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

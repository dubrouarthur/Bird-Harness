# Qwen4‑35B‑A3B · résultats détaillés

**Stable → Bird 35 · 8/12 → 10/12.** Quatre tâches × trois essais par version. 421 → 264 appels, 0,2011 → 0,1305 USD au total par version. [Pilote et positions](../round35/report.md).

| Pilote local · 4 tâches | Stable | Position | Bird 35 | Position | Meilleur résultat public |
|---|---:|---:|---:|---:|---|
| Réussites sur 12 | 8 | =24/26 | 10 | =8/26 | 12 · Copilot CLI, ZCode, mini-swe-agent |
| Tâches à 3/3 | 25,0 % | =24/26 | 75,0 % | =4/26 | 100,0 % · Copilot CLI, ZCode, mini-swe-agent |
| USD simulés/essai | 0,00512 | 25/26 | 0,00326 | 18/26 | 0,00163 · pi |
| USD simulés/réussite | 0,00768 | 26/26 | 0,00391 | 17/26 | 0,00177 · pi |
| Indice simulé 70/30 | 56,19 | 26/26 | 73,29 | 15/26 | 94,17 · pi |
| Appels/essai | 35,1 | 26/26 | 22,0 | 25/26 | 8,9 · Crush |
| Secondes/essai | 219,0 | 10/26 | 143,0 | 2/26 | 142,7 · oppi |

Chaque version de Bird est comparée séparément à 25 résultats publics. = indique une égalité. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel de Bird.**

[9 exports Office](../round35/office/README.md) · [16 défauts de reprise simulés](../round35/concurrency/README.md) · [Expériences Git et nouvelles tentatives](../round35/followup.md). Évaluations distinctes.

**Bird 33 → 34 · 23/27 → 22/27** sur 9 tâches communes au terminal, 694 → 1190 appels. Contrôles locaux sur dépôts 0/8. Candidat écarté. [Résultats, positions et exclusions](../round34/report.md).

## Classement Harness Hub 0.1.19

Relevé vérifié le 19 décembre 2026. Qwen4‑35B‑A3B‑FP8 en effort élevé, 87 tâches Terminal-Bench et 108 DeepSWE, trois essais chacune. La macro donne le même poids aux deux bancs. Le rang et les égalités proviennent de Harness Hub. Les 18 harnais du premier groupe sont triés par valeur observée. Le score global 70/30 intègre aussi le coût.

| Rang macro | Harnais | Macro | IC à 95 % | TB 2.1 | DeepSWE | 3 sur 3 | USD/essai | Global 70/30 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| — | **Bird** | **Non évalué sur les 195 tâches** | — | — | — | — | — | — |
| 1 | Claude Code | 61.86% | 55.13%–68.58% | 63.22% | 60.49% | 44.73% | 0.05272 | 81.07 |
| 1 | OpenHands SDK | 61.54% | 54.84%–68.24% | 66.28% | 56.79% | 36.89% | 0.03498 | 86.32 |
| 1 | DeepSeek Harness | 60.09% | 53.31%–66.88% | 59.39% | 60.80% | 37.93% | 0.05065 | 79.53 |
| 1 | Grok Build | 59.94% | 53.15%–66.72% | 60.92% | 58.95% | 38.51% | 0.05383 | 78.67 |
| 1 | Qwen Code | 59.62% | 52.84%–66.40% | 62.45% | 56.79% | 35.50% | 0.04265 | 81.15 |
| 1 | ZCode | 59.24% | 52.45%–66.03% | 61.69% | 56.79% | 37.80% | 0.04180 | 81.00 |
| 1 | Kimi Code | 59.22% | 52.53%–65.91% | 67.82% | 50.62% | 39.40% | 0.03218 | 85.15 |
| 1 | fx | 58.91% | 52.22%–65.60% | 67.82% | 50.00% | 31.78% | 0.03405 | 83.80 |
| 1 | goose | 58.54% | 51.76%–65.31% | 63.98% | 53.09% | 36.88% | 0.02322 | 91.37 |
| 1 | OpenClaw | 58.40% | 51.58%–65.22% | 59.39% | 57.41% | 36.65% | 0.02979 | 85.68 |
| 1 | Hermes Agent | 58.31% | 51.51%–65.12% | 61.69% | 54.94% | 35.15% | 0.04501 | 78.95 |
| 1 | mini-swe-agent | 58.30% | 51.54%–65.06% | 64.75% | 51.85% | 37.10% | 0.02153 | 93.08 |
| 1 | Bionic | 57.95% | 51.21%–64.69% | 65.90% | 50.00% | 32.71% | 0.02784 | 86.54 |
| 1 | Antigravity | 57.38% | 50.59%–64.17% | 63.22% | 51.54% | 32.26% | 0.04597 | 77.63 |
| 1 | Copilot CLI | 57.25% | 50.58%–63.92% | 68.20% | 46.30% | 34.08% | 0.02838 | 85.34 |
| 1 | Cline | 57.22% | 50.49%–63.94% | 66.28% | 48.15% | 34.32% | 0.02644 | 86.81 |
| 1 | Oh My Pi | 57.05% | 50.20%–63.90% | 58.24% | 55.86% | 34.00% | 0.05019 | 76.19 |
| 1 | Codex | 56.70% | 50.06%–63.35% | 68.97% | 44.44% | 31.32% | 0.04658 | 76.70 |
| 19 | OpenCode | 57.00% | 50.18%–63.83% | 60.92% | 53.09% | 38.60% | 0.04333 | 77.97 |
| 19 | oppi | 56.88% | 50.11%–63.64% | 64.37% | 49.38% | 29.84% | 0.02639 | 86.48 |
| 19 | Reasonix | 56.03% | 49.25%–62.81% | 63.60% | 48.46% | 32.36% | 0.06833 | 71.95 |
| 19 | pi | 53.60% | 46.81%–60.39% | 62.45% | 44.75% | 35.95% | 0.01945 | 90.66 |
| 23 | Crush | 51.30% | 44.47%–58.13% | 59.39% | 43.21% | 29.71% | 0.03010 | 77.44 |
| 23 | MiniMax Code | 50.27% | 43.40%–57.13% | 56.70% | 43.83% | 28.22% | 0.02958 | 76.61 |
| 23 | Mistral Vibe | 48.11% | 41.22%–55.00% | 44.06% | 52.16% | 28.50% | 0.03286 | 72.20 |

[Classement officiel](https://huggingface.co/spaces/harness-hub/harness-leaderboard) · [Données complètes](../../harness-hub-0.1.19.csv) · [Méthode](../../ranking.md)

## Les mêmes douze tâches de terminal

**Bird 33 en local obtient 24/36.** Les 25 harnais ont effectué ces mêmes tâches sous Harbor. Leurs notes sur ce sous-ensemble proviennent des 900 essais publics notés, hors deux erreurs d’infrastructure. Bird utilise un exécuteur, un compteur et des règles d’arrêt différents. Il reste hors du classement officiel.

| Tâche | Bird 33, local | Copilot CLI | mini-swe-agent | Claude Code | Médiane des 25 |
|---|---:|---:|---:|---:|---:|
| `cancel-async-tasks` | 2/3 | 3/3 | 3/3 | 2/3 | 2/3 |
| `constraints-scheduling` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `sparql-university` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `sqlite-db-truncate` | 1/3 | 3/3 | 3/3 | 1/3 | 2/3 |
| `regex-log` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `log-summary-date-ranges` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| `raman-fitting` | 0/3 | 0/3 | 1/3 | 0/3 | 0/3 |
| `merge-diff-arc-agi-task` | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 |
| `regex-chess` | 0/3 | 0/3 | 2/3 | 1/3 | 1/3 |
| `overfull-hbox` | 1/3 | 3/3 | 2/3 | 0/3 | 2/3 |
| `largest-eigenval` | 2/3 | 2/3 | 1/3 | 0/3 | 1/3 |
| `polyglot-c-py` | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| **Total** | **24/36** | **29/36** | **29/36** | **22/36** | **25/36** |

La médiane du total est calculée sur les totaux de chaque harnais. Elle peut différer de la somme des médianes par tâche.

[36 essais de Bird](trials.csv) · [Résultats des 25 harnais par tâche](references/counts.csv) · [Coûts, appels et durées](references/resources.md) · [Évolution de Bird](README.md)

## Position indicative de Bird sur le terminal

| 12 tâches de terminal | Bird 33 · local | Position¹ | Meilleure des 25 références · Harbor |
|---|---:|---:|---|
| Résolution | **24/36** | =14/26 | 29/36 · Copilot CLI, mini-swe-agent |
| Trois réussites sur trois | **50,0 %** | =11/26 | 75,0 % · Copilot CLI |
| Global 70/30² | **71,09** | 13/26 | 88,58 · Copilot CLI |
| USD par essai² | **0,00623** | 8/26 | 0,00273 · Mistral Vibe |
| USD par réussite² | **0,00934** | 7/26 | 0,00546 · Mistral Vibe |
| Appels par essai | **31,2** | 26/26 | 12,1 · Mistral Vibe |
| Secondes par essai³ | **274,0** | 1/26 | 328,2 · Copilot CLI |

¹ Position indicative de Bird parmi 25 résultats publics sur les mêmes tâches. = signale une égalité exacte. Exécuteurs et règles d’arrêt différents. **Aucun rang officiel pour Bird.**

² [Simulation aux tarifs du classement](../next24/comparison.md) sur les volumes de Bird. L’indice 70/30 est normalisé sur ces 26 observations. ³ Les machines et le chronométrage diffèrent. Aucun avantage de vitesse démontré.

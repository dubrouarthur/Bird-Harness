# Bird 79 · Qwen4‑35B‑A3B · point intermédiaire

[Protocole](experiments.md) · [Tirage](schedule.csv) · [Verdicts](graded79.csv) · [Tests et jetons](checks79.csv) · [Références](controls79.csv)

**3 verdicts sur 60** au dernier relevé du 20 décembre 2026. Le tirage couvre 20/195 tâches (10,26 %). Une tâche complète exige trois verdicts. L’ordre de fin des files parallèles peut favoriser les tâches courtes. Les essais sans verdict restent hors calcul.

| Tâche · tentative | Bird 52 | Bird 79 | Tests | Appels 52 → 79 | Temps 79 | Inférence 79 | Réussites Hub |
|---|---|---|---:|---:|---:|---:|---:|
| bn-fit-modify · 1 | pass | **pass** | 9/9 | 16 → 44 | 178.6 s | 0.01121 USD | 15/25 |
| adaptive-rejection-sampler · 1 | pass | **fail** | 7/9 | 32 → 79 | 801.4 s | 0.06615 USD | 10/25 |
| sqlite-utils-safe-import-checkpoints · 1 | fail | **fail** | 59/60 · 1038/1038 | 32 → 351 | 1251.6 s | 0.12822 USD | 16/25 |

Chaque essai exige la réussite de la tâche entière. Les colonnes de tests DeepSWE suivent l’ordre des corrections et des non-régressions. Les coûts Bird couvrent les appels d’inférence des essais notés, y compris les échecs. Hébergement exclu. Le coût et la durée du Hub dépendent d’un autre dispositif de mesure.

## Terminal-Bench 2.1

| Rang local | Harnais | Réussites | Moyenne par tâche | Appels moyens |
|---:|---|---:|---:|---:|
| 1 | bionic | 2/2 | 100.00 % | 54.0 |
| 1 | codex | 2/2 | 100.00 % | 25.5 |
| 1 | openclaw | 2/2 | 100.00 % | 12.0 |
| 1 | openhands-sdk | 2/2 | 100.00 % | 22.0 |
| 5 | **Bird 79** | 1/2 | 50.00 % | 61.5 |
| 5 | antigravity | 1/2 | 50.00 % | 47.5 |
| 5 | claude-code | 1/2 | 50.00 % | 9.5 |
| 5 | cline | 1/2 | 50.00 % | 47.5 |
| 5 | copilot-cli | 1/2 | 50.00 % | 19.5 |
| 5 | crush | 1/2 | 50.00 % | 12.0 |
| 5 | deepseek-harness | 1/2 | 50.00 % | 24.5 |
| 5 | fx | 1/2 | 50.00 % | 10.0 |
| 5 | goose | 1/2 | 50.00 % | 38.5 |
| 5 | grok-build | 1/2 | 50.00 % | 33.5 |
| 5 | hermes | 1/2 | 50.00 % | 30.0 |
| 5 | mini-swe-agent | 1/2 | 50.00 % | 21.0 |
| 5 | minimax-code | 1/2 | 50.00 % | 7.0 |
| 5 | opencode | 1/2 | 50.00 % | 24.0 |
| 5 | pi | 1/2 | 50.00 % | 16.5 |
| 5 | qwen-code | 1/2 | 50.00 % | 9.0 |
| 5 | reasonix | 1/2 | 50.00 % | 22.5 |
| 5 | zcode | 1/2 | 50.00 % | 14.0 |
| 23 | kimi-code | 0/2 | 0.00 % | 20.5 |
| 23 | mistral-vibe | 0/2 | 0.00 % | 10.5 |
| 23 | oh-my-pi | 0/2 | 0.00 % | 9.5 |
| 23 | oppi | 0/2 | 0.00 % | 36.5 |

## DeepSWE 1.1

| Rang local | Harnais | Réussites | Moyenne par tâche | Appels moyens |
|---:|---|---:|---:|---:|
| 1 | antigravity | 1/1 | 100.00 % | 96.0 |
| 1 | claude-code | 1/1 | 100.00 % | 120.0 |
| 1 | codex | 1/1 | 100.00 % | 161.0 |
| 1 | crush | 1/1 | 100.00 % | 98.0 |
| 1 | fx | 1/1 | 100.00 % | 154.0 |
| 1 | goose | 1/1 | 100.00 % | 123.0 |
| 1 | grok-build | 1/1 | 100.00 % | 145.0 |
| 1 | hermes | 1/1 | 100.00 % | 119.0 |
| 1 | kimi-code | 1/1 | 100.00 % | 102.0 |
| 1 | mini-swe-agent | 1/1 | 100.00 % | 96.0 |
| 1 | mistral-vibe | 1/1 | 100.00 % | 128.0 |
| 1 | openclaw | 1/1 | 100.00 % | 109.0 |
| 1 | opencode | 1/1 | 100.00 % | 128.0 |
| 1 | openhands-sdk | 1/1 | 100.00 % | 131.0 |
| 1 | qwen-code | 1/1 | 100.00 % | 117.0 |
| 1 | reasonix | 1/1 | 100.00 % | 120.0 |
| 17 | **Bird 79** | 0/1 | 0.00 % | 351.0 |
| 17 | bionic | 0/1 | 0.00 % | 95.0 |
| 17 | cline | 0/1 | 0.00 % | 90.0 |
| 17 | copilot-cli | 0/1 | 0.00 % | 72.0 |
| 17 | deepseek-harness | 0/1 | 0.00 % | 125.0 |
| 17 | minimax-code | 0/1 | 0.00 % | 10.0 |
| 17 | oh-my-pi | 0/1 | 0.00 % | 101.0 |
| 17 | oppi | 0/1 | 0.00 % | 85.0 |
| 17 | pi | 0/1 | 0.00 % | 100.0 |
| 17 | zcode | 0/1 | 0.00 % | 214.0 |

## Portée de la comparaison

[Candidat évalué](https://github.com/dubrouarthur/Bird-Harness/tree/fa3a400a324286d59678741eac8d86bc4fe69eb2) · [Harness Hub v0.1.20](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.20/20261220T075659Z). Chaque ligne reprend les numéros exacts de tentative notés pour Bird, sans identité de graine garantie. Le rang local compte les moyennes strictement supérieures. Les ex æquo sont arithmétiques. Le Hub utilise aussi des intervalles de confiance. Modèle Qwen4‑35B‑A3B, effort élevé. Bird passe par Pearl Research, le Hub par un serveur dédié. Le catalogue annonce FP8, sans preuve de révision identique. Ce relevé indépendant ne vaut ni classement officiel ni décision de déploiement.

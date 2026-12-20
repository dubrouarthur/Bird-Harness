# Paired trials · Bird 86 and 87

![Observed scores on matched tasks](paired88.svg)

Snapshot 20 December 2026 at 14:46 UTC. Only slots with two verifier verdicts enter the comparison. Every other recorded verdict is listed below. Longer runs can change the sample. This snapshot favors tasks that finish early and includes repeated trials. No official rank, inference price parity, or statistically significant advantage is claimed.

## Coverage and resolution

| Suite | Tasks | 3 verdicts each | Attempts | 86 passed | 87 passed | Best on these slots |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 4/87 (4.60%) | 3 | 10/261 | 10 | 6 | 75.0% · antigravity, bionic, cline, goose |
| DeepSWE 1.1 | 3/108 (2.78%) | 0 | 3/324 | 0 | 0 | 100.0% · fx, goose, openhands-sdk |
| All | 7/195 (3.59%) | 3 | 13/585 | 10 | 6 | 87.5% · goose |

| Version | Macro | Local position | Tied incl. Bird | Calls | Agent seconds | Model USD | USD/trial | USD/pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 50.0% | 13/26 | 2 | 873 | 3463.1 | 0.227591 | 0.01751 | 0.02276 |
| Bird 87 | 25.0% | 23/26 | 4 | 957 | 2705.4 | 0.220717 | 0.01698 | 0.03679 |

Time sums agent wall time across matched attempts. Cost sums provider usage including failed attempts in those pairs. Both exclude unmatched work, calibration, retries without receipts, hosting and grading. These are not account totals.

## Every recorded attempt

Cells show verdict and model calls. DeepSWE adds new tests passed and patch bytes. A dash is an unavailable verdict. The last column counts passes among the 25 public harnesses.

| Slot | Task | Try | Bird 86 | Bird 87 | Public passes |
|---:|---|---:|---|---|---:|
| 1 | bn-fit-modify | 1 | pass · 37 | fail · 56 | 15/25 |
| 2 | adaptive-rejection-sampler | 1 | pass · 101 | fail · 76 | 10/25 |
| 4 | koota-pair-relation-tracking | 1 | fail · 132 · 0/38 · 0 B | fail · 199 · 0/38 · 0 B | 12/25 |
| 5 | fix-ocaml-gc | 1 | — | fail · 106 | 5/25 |
| 6 | sqlite-with-gcov | 1 | pass · 18 | pass · 23 | 24/25 |
| 7 | bandit-structured-nosec-directives | 1 | fail · 48 · 0/69 · 0 B | — | 4/25 |
| 8 | configure-git-webserver | 1 | pass · 12 | pass · 20 | 6/25 |
| 9 | clack-async-autocomplete-options | 1 | fail · 41 · 0/82 · 0 B | — | 5/25 |
| 10 | sqlite-utils-safe-import-checkpoints | 1 | fail · 271 · 53/60 · 59337 B | fail · 167 · 0/60 · 0 B | 16/25 |
| 15 | fastapi-deprecation-response-headers | 1 | fail · 145 · 0/137 · 0 B | — | 17/25 |
| 17 | python-statemachine-state-data-scoping | 1 | fail · 122 · 0/72 · 0 B | fail · 259 · 0/72 · 0 B | 5/25 |
| 21 | bn-fit-modify | 2 | pass · 56 | pass · 67 | 18/25 |
| 26 | sqlite-with-gcov | 2 | pass · 19 | pass · 16 | 25/25 |
| 28 | configure-git-webserver | 2 | pass · 25 | pass · 18 | 4/25 |
| 41 | bn-fit-modify | 3 | pass · 27 | fail · 14 | 12/25 |
| 46 | sqlite-with-gcov | 3 | pass · 30 | pass · 27 | 25/25 |
| 48 | configure-git-webserver | 3 | pass · 23 | fail · 15 | 8/25 |

## Matched reference

The rank of each Bird revision is one plus the number of public scores strictly above it. Equal scores share a rank. These are exact ties, not the Hub's confidence brackets. We average the available attempts per task, then tasks within each suite, then the two suites equally. We do not extrapolate to missing tasks or compute an Overall index.

| Harness | Terminal | DeepSWE | Macro |
|---|---:|---:|---:|
| goose | 75.0% | 100.0% | 87.5% |
| openhands-sdk | 66.7% | 100.0% | 83.3% |
| fx | 58.3% | 100.0% | 79.2% |
| codex | 66.7% | 66.7% | 66.7% |
| openclaw | 66.7% | 66.7% | 66.7% |
| deepseek-harness | 50.0% | 66.7% | 58.3% |
| grok-build | 50.0% | 66.7% | 58.3% |
| kimi-code | 50.0% | 66.7% | 58.3% |
| opencode | 50.0% | 66.7% | 58.3% |
| antigravity | 75.0% | 33.3% | 54.2% |
| bionic | 75.0% | 33.3% | 54.2% |
| qwen-code | 41.7% | 66.7% | 54.2% |
| **Bird 86** | 100.0% | 0.0% | 50.0% |
| mini-swe-agent | 66.7% | 33.3% | 50.0% |
| crush | 58.3% | 33.3% | 45.8% |
| claude-code | 50.0% | 33.3% | 41.7% |
| reasonix | 50.0% | 33.3% | 41.7% |
| cline | 75.0% | 0.0% | 37.5% |
| hermes | 41.7% | 33.3% | 37.5% |
| mistral-vibe | 41.7% | 33.3% | 37.5% |
| zcode | 41.7% | 33.3% | 37.5% |
| oh-my-pi | 33.3% | 33.3% | 33.3% |
| minimax-code | 58.3% | 0.0% | 29.2% |
| **Bird 87** | 50.0% | 0.0% | 25.0% |
| copilot-cli | 50.0% | 0.0% | 25.0% |
| oppi | 50.0% | 0.0% | 25.0% |
| pi | 50.0% | 0.0% | 25.0% |

## Protocol

[Fixed sample](schedule.csv) · [Local receipts](receipts88.json) · [Public controls](controls79.csv) · [Hub v0.1.20 verification](feedback84/check_hub.py) · [Execution notes](competitors88.md)

Bird used Qwen/Qwen4-35B-A3B at Pearl Research, high effort. Public controls used Qwen/Qwen4-35B-A3B-FP8, high effort. The provider does not establish weight parity. We use a custom external controller and the released tasks and verifiers. The proxy, hardware, runtime and price basis differ. Run python -B release_check.py from bench/campaign to reproduce the reports.

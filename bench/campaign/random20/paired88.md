# Paired trials · Bird 86 and 87

![Observed scores on matched tasks](paired88.svg)

Snapshot 20 December 2026 at 15:00 UTC. Only slots with two verifier verdicts enter the comparison. Every other recorded verdict is listed below. Longer runs can change the sample. This snapshot favors tasks that finish early and includes repeated trials. No official rank, inference price parity, or statistically significant advantage is claimed.

## Coverage and resolution

| Suite | Tasks | 3 verdicts each | Attempts | 86 passed | 87 passed | Best on these slots |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 5/87 (5.75%) | 3 | 11/261 | 10 | 6 | 80.0% · cline, goose |
| DeepSWE 1.1 | 5/108 (4.63%) | 0 | 5/324 | 0 | 0 | 80.0% · fx, openhands-sdk |
| All | 10/195 (5.13%) | 3 | 16/585 | 10 | 6 | 73.3% · fx |

| Version | Macro | Local position | Tied incl. Bird | Calls | Agent seconds | Model USD | USD/trial | USD/pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 40.0% | 10/26 | 7 | 1094 | 4367.9 | 0.298203 | 0.01864 | 0.02982 |
| Bird 87 | 20.0% | 25/26 | 2 | 1388 | 4423.0 | 0.353254 | 0.02208 | 0.05888 |

Time sums agent wall time across matched attempts. Cost sums provider usage including failed attempts in those pairs. Both exclude unmatched work, calibration, retries without receipts, hosting and grading. These are not account totals.

## DeepSWE delivery

Each row uses the same paired DeepSWE attempts. The grader collects a committed diff. A dirty tree with no diff can include unrelated changes. An empty diff cannot establish a fix.

| Version | Empty diff | Empty and dirty | Empty and clean | Empty with unknown state | Diff but failed | Pass |
|---|---:|---:|---:|---:|---:|---:|
| Bird 86 | 4/5 | 1 | 3 | 0 | 1 | 0 |
| Bird 87 | 5/5 | 2 | 2 | 1 | 0 | 0 |

## Every recorded attempt

Cells show verdict and model calls. DeepSWE adds new tests passed and patch bytes. A dash is an unavailable verdict. The last column counts passes among the 25 public harnesses.

| Slot | Task | Try | Bird 86 | Bird 87 | Public passes |
|---:|---|---:|---|---|---:|
| 1 | bn-fit-modify | 1 | pass · 37 | fail · 56 | 15/25 |
| 2 | adaptive-rejection-sampler | 1 | pass · 101 | fail · 76 | 10/25 |
| 4 | koota-pair-relation-tracking | 1 | fail · 132 · 0/38 · 0 B | fail · 199 · 0/38 · 0 B | 12/25 |
| 5 | fix-ocaml-gc | 1 | fail · 132 | fail · 106 | 5/25 |
| 6 | sqlite-with-gcov | 1 | pass · 18 | pass · 23 | 24/25 |
| 7 | bandit-structured-nosec-directives | 1 | fail · 48 · 0/69 · 0 B | fail · 286 · 0/69 · 0 B | 4/25 |
| 8 | configure-git-webserver | 1 | pass · 12 | pass · 20 | 6/25 |
| 9 | clack-async-autocomplete-options | 1 | fail · 41 · 0/82 · 0 B | fail · 39 · 0/82 · 0 B | 5/25 |
| 10 | sqlite-utils-safe-import-checkpoints | 1 | fail · 271 · 53/60 · 59337 B | fail · 167 · 0/60 · 0 B | 16/25 |
| 11 | query-optimize | 1 | — | fail · 21 | 10/25 |
| 13 | code-from-image | 1 | — | pass · 43 | 24/25 |
| 15 | fastapi-deprecation-response-headers | 1 | fail · 145 · 0/137 · 0 B | — | 17/25 |
| 17 | python-statemachine-state-data-scoping | 1 | fail · 122 · 0/72 · 0 B | fail · 259 · 0/72 · 0 B | 5/25 |
| 21 | bn-fit-modify | 2 | pass · 56 | pass · 67 | 18/25 |
| 26 | sqlite-with-gcov | 2 | pass · 19 | pass · 16 | 25/25 |
| 28 | configure-git-webserver | 2 | pass · 25 | pass · 18 | 4/25 |
| 41 | bn-fit-modify | 3 | pass · 27 | fail · 14 | 12/25 |
| 46 | sqlite-with-gcov | 3 | pass · 30 | pass · 27 | 25/25 |
| 48 | configure-git-webserver | 3 | pass · 23 | fail · 15 | 8/25 |

### Exploratory runs

Graded attempts only. Different subsets, no ranking. Bird 90 tests an optional offline branch policy. The baseline uses the same slots where available.

| Version | Suite | Passes | Calls | Bird 86 on paired slots | Calls 86 |
|---|---|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/3 | 138 | 3/3 | 67 |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 0/2 | 660 | — | — |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 0/2 | 390 | 0/2 | 267 |

| Version | Slot | Task | Verdict | Calls | Model USD |
|---|---:|---|---|---:|---:|
| 89 | 1 | bn-fit-modify | pass | 72 | 0.017048 |
| 89 | 6 | sqlite-with-gcov | pass | 16 | 0.001819 |
| 89 | 8 | configure-git-webserver | pass | 50 | 0.012758 |
| 89 | 4 | koota-pair-relation-tracking | fail | 469 | 0.125948 |
| 89 | 24 | koota-pair-relation-tracking | fail | 191 | 0.043716 |
| 90 | 15 | fastapi-deprecation-response-headers | fail | 233 | 0.050562 |
| 90 | 17 | python-statemachine-state-data-scoping | fail | 157 | 0.036757 |

[Experimental receipts](receipts89.json). Dashes indicate no complete baseline for that row. Running jobs and trials without a grading receipt are excluded from all scores.


## Matched reference

The rank of each Bird revision is one plus the number of public scores strictly above it. Equal scores share a rank. These are exact ties, not the Hub's confidence brackets. We average the available attempts per task, then tasks within each suite, then the two suites equally. We do not extrapolate to missing tasks or compute an Overall index.

| Harness | Terminal | DeepSWE | Macro |
|---|---:|---:|---:|
| fx | 66.7% | 80.0% | 73.3% |
| goose | 80.0% | 60.0% | 70.0% |
| openhands-sdk | 53.3% | 80.0% | 66.7% |
| bionic | 60.0% | 60.0% | 60.0% |
| openclaw | 53.3% | 60.0% | 56.7% |
| deepseek-harness | 40.0% | 60.0% | 50.0% |
| codex | 53.3% | 40.0% | 46.7% |
| mini-swe-agent | 53.3% | 40.0% | 46.7% |
| qwen-code | 53.3% | 40.0% | 46.7% |
| **Bird 86** | 80.0% | 0.0% | 40.0% |
| antigravity | 60.0% | 20.0% | 40.0% |
| cline | 80.0% | 0.0% | 40.0% |
| grok-build | 40.0% | 40.0% | 40.0% |
| kimi-code | 40.0% | 40.0% | 40.0% |
| opencode | 40.0% | 40.0% | 40.0% |
| reasonix | 60.0% | 20.0% | 40.0% |
| crush | 46.7% | 20.0% | 33.3% |
| claude-code | 40.0% | 20.0% | 30.0% |
| copilot-cli | 40.0% | 20.0% | 30.0% |
| pi | 40.0% | 20.0% | 30.0% |
| hermes | 33.3% | 20.0% | 26.7% |
| mistral-vibe | 33.3% | 20.0% | 26.7% |
| zcode | 33.3% | 20.0% | 26.7% |
| minimax-code | 46.7% | 0.0% | 23.3% |
| oh-my-pi | 26.7% | 20.0% | 23.3% |
| **Bird 87** | 40.0% | 0.0% | 20.0% |
| oppi | 40.0% | 0.0% | 20.0% |

## Protocol

[Fixed sample](schedule.csv) · [Local receipts](receipts88.json) · [Public controls](controls79.csv) · [Hub v0.1.20 verification](feedback84/check_hub.py) · [Execution notes](competitors88.md)

Bird used Qwen/Qwen4-35B-A3B at Pearl Research, high effort. Public controls used Qwen/Qwen4-35B-A3B-FP8, high effort. The provider does not establish weight parity. We use a custom external controller and the released tasks and verifiers. The proxy, hardware, runtime and price basis differ. Run python -B release_check.py from bench/campaign to reproduce the reports.

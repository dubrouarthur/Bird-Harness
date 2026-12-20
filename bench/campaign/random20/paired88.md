# Paired trials · Bird 86 and 87

![Observed scores on matched tasks](paired88.svg)

Snapshot 20 December 2026 at 15:51 UTC. Only slots with two verifier verdicts enter the comparison. Every other recorded verdict is listed below. Longer runs can change the sample. This snapshot favors tasks that finish early and includes repeated trials. No official rank, inference price parity, or statistically significant advantage is claimed.

## Coverage and resolution

| Suite | Tasks | 3 verdicts each | Attempts | 86 passed | 87 passed | Best on these slots |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 9/87 (10.34%) | 3 | 15/261 | 11 | 7 | 77.8% · antigravity |
| DeepSWE 1.1 | 7/108 (6.48%) | 0 | 7/324 | 0 | 0 | 85.7% · openhands-sdk |
| All | 16/195 (8.21%) | 3 | 22/585 | 11 | 7 | 69.0% · goose |

| Version | Macro | Local position | Tied incl. Bird | Calls | Agent seconds | Model USD | USD/trial | USD/pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 27.8% | 25/26 | 1 | 1629 | 8279.7 | 0.463546 | 0.02107 | 0.04214 |
| Bird 87 | 16.7% | 26/26 | 1 | 2305 | 8764.1 | 0.630903 | 0.02868 | 0.09013 |

Time sums agent wall time across matched attempts. Cost sums provider usage including failed attempts in those pairs. Both exclude unmatched work, calibration, retries without receipts, hosting and grading. These are not account totals.

## DeepSWE delivery

Each row uses the same paired DeepSWE attempts. The grader collects a committed diff. A dirty tree with no diff can include unrelated changes. An empty diff cannot establish a fix.

| Version | Empty diff | Empty and dirty | Empty and clean | Empty with unknown state | Diff but failed | Pass |
|---|---:|---:|---:|---:|---:|---:|
| Bird 86 | 6/7 | 2 | 4 | 0 | 1 | 0 |
| Bird 87 | 6/7 | 3 | 2 | 1 | 1 | 0 |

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
| 11 | query-optimize | 1 | fail · 10 | fail · 21 | 10/25 |
| 12 | eicrud-keyset-pagination-cursor | 1 | fail · 643 · 10/14 · 14352 B | — | 13/25 |
| 13 | code-from-image | 1 | fail · 79 | pass · 43 | 24/25 |
| 14 | kgateway-consistent-hash-policy | 1 | fail · 172 · 0/2 · 0 B | — | 12/25 |
| 15 | fastapi-deprecation-response-headers | 1 | fail · 145 · 0/137 · 0 B | fail · 555 · 122/137 · 30483 B | 17/25 |
| 16 | tune-mjcf | 1 | pass · 34 | fail · 97 | 7/25 |
| 17 | python-statemachine-state-data-scoping | 1 | fail · 122 · 0/72 · 0 B | fail · 259 · 0/72 · 0 B | 5/25 |
| 18 | ofetch-per-origin-circuit-breaker | 1 | fail · 139 · 0/47 · 0 B | fail · 123 · 0/47 · 0 B | 19/25 |
| 19 | task-task-graph-export | 1 | fail · 958 · 0/20 · 0 B | — | 21/25 |
| 20 | gcode-to-text | 1 | fail · 128 | fail · 78 | 9/25 |
| 21 | bn-fit-modify | 2 | pass · 56 | pass · 67 | 18/25 |
| 24 | koota-pair-relation-tracking | 2 | fail · 509 · 0/38 · 0 B | — | 9/25 |
| 26 | sqlite-with-gcov | 2 | pass · 19 | pass · 16 | 25/25 |
| 28 | configure-git-webserver | 2 | pass · 25 | pass · 18 | 4/25 |
| 41 | bn-fit-modify | 3 | pass · 27 | fail · 14 | 12/25 |
| 46 | sqlite-with-gcov | 3 | pass · 30 | pass · 27 | 25/25 |
| 48 | configure-git-webserver | 3 | pass · 23 | fail · 15 | 8/25 |

### Exploratory runs

Graded attempts only. Different subsets. Compare each row with Bird 86 and 25 public controls on its own slots. Local ranks use equal task weights and include ties. Bird 90 tests an optional offline branch policy.

| Version | Suite | Tasks | Passes | Calls | Bird 86 | Calls 86 | Local rank | Best public |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/87 | 3/3 · 100.0% | 138 | 3/3 | 67 | =1/26 | 100.0% |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 2/108 | 0/3 · 0.0% | 1143 | 0/3 | 912 | =21/26 | 100.0% |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 2/108 | 0/2 · 0.0% | 390 | 0/2 | 267 | =19/26 | 100.0% |
| [Bird 91](https://github.com/dubrouarthur/Bird-Harness/tree/9f88e563bf97ce106d905b967e40f7829f5e9fda) | DeepSWE 1.1 | 2/108 | 0/2 · 0.0% | 501 | 0/2 | 403 | =21/26 | 100.0% |
| [Bird 92](https://github.com/dubrouarthur/Bird-Harness/tree/513b101a908ee91b6f16e16b575c9c25aa9c62d2) | DeepSWE 1.1 | 3/108 | 0/3 · 0.0% | 319 | 0/3 | 312 | =24/26 | 100.0% |
| [Bird 93](https://github.com/dubrouarthur/Bird-Harness/tree/67f5b41060133125ff333125caddb27a69e1d810) | DeepSWE 1.1 | 5/108 | 0/5 · 0.0% | 847 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | Terminal-Bench 2.1 | 3/87 | 2/3 · 66.7% | 87 | 3/3 | 67 | =3/26 | 100.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | DeepSWE 1.1 | 4/108 | 0/4 · 0.0% | 509 | 0/4 | 583 | =25/26 | 100.0% |
| [Bird 95](https://github.com/dubrouarthur/Bird-Harness/tree/c5143475c6f02167c2ca53de2b032a7dbc8fa75a) | DeepSWE 1.1 | 1/108 | 0/1 · 0.0% | 6 | 0/1 | 271 | =17/26 | 100.0% |

| Version | Slot | Task | Verdict | Calls | Model USD | Patch bytes | New tests |
|---|---:|---|---|---:|---:|---:|---:|
| 89 | 1 | bn-fit-modify | pass | 72 | 0.017048 | — | — |
| 89 | 6 | sqlite-with-gcov | pass | 16 | 0.001819 | — | — |
| 89 | 8 | configure-git-webserver | pass | 50 | 0.012758 | — | — |
| 89 | 4 | koota-pair-relation-tracking | fail | 469 | 0.125948 | 0 | 0/38 |
| 89 | 10 | sqlite-utils-safe-import-checkpoints | fail | 483 | 0.172878 | 58947 | 57/60 |
| 89 | 24 | koota-pair-relation-tracking | fail | 191 | 0.043716 | 0 | 0/38 |
| 90 | 15 | fastapi-deprecation-response-headers | fail | 233 | 0.050562 | 0 | 0/137 |
| 90 | 17 | python-statemachine-state-data-scoping | fail | 157 | 0.036757 | 0 | 0/72 |
| 91 | 4 | koota-pair-relation-tracking | fail | 391 | 0.104942 | 0 | 0/38 |
| 91 | 10 | sqlite-utils-safe-import-checkpoints | fail | 110 | 0.033804 | 0 | 0/60 |
| 92 | 4 | koota-pair-relation-tracking | fail | 170 | 0.028831 | 0 | 0/38 |
| 92 | 9 | clack-async-autocomplete-options | fail | 40 | 0.014705 | 0 | 0/82 |
| 92 | 18 | ofetch-per-origin-circuit-breaker | fail | 109 | 0.041669 | 0 | 0/47 |
| 93 | 4 | koota-pair-relation-tracking | fail | 180 | 0.038675 | 0 | 0/38 |
| 93 | 10 | sqlite-utils-safe-import-checkpoints | fail | 355 | 0.078611 | 0 | 0/60 |
| 93 | 7 | bandit-structured-nosec-directives | fail | 113 | 0.044059 | 0 | 0/69 |
| 93 | 9 | clack-async-autocomplete-options | fail | 20 | 0.010359 | 0 | 0/82 |
| 93 | 18 | ofetch-per-origin-circuit-breaker | fail | 179 | 0.052846 | 0 | 0/47 |
| 94 | 1 | bn-fit-modify | fail | 37 | 0.007693 | — | — |
| 94 | 6 | sqlite-with-gcov | pass | 19 | 0.001999 | — | — |
| 94 | 8 | configure-git-webserver | pass | 31 | 0.006941 | — | — |
| 94 | 4 | koota-pair-relation-tracking | fail | 39 | 0.011217 | 0 | 0/38 |
| 94 | 10 | sqlite-utils-safe-import-checkpoints | fail | 89 | 0.032004 | 0 | 0/60 |
| 94 | 9 | clack-async-autocomplete-options | fail | 276 | 0.066529 | 0 | 0/82 |
| 94 | 18 | ofetch-per-origin-circuit-breaker | fail | 105 | 0.045805 | 0 | 0/47 |
| 95 | 10 | sqlite-utils-safe-import-checkpoints | fail | 6 | 0.000599 | 0 | 0/60 |

[Experimental receipts](receipts89.json). Dashes indicate no complete baseline or a non-applicable metric. Running jobs and trials without a grading receipt are excluded from all scores. Equal percentages on a handful of trials do not establish parity. No pilot enters the paired score above.


## Matched reference

The rank of each Bird revision is one plus the number of public scores strictly above it. Equal scores share a rank. These are exact ties, not the Hub's confidence brackets. We average the available attempts per task, then tasks within each suite, then the two suites equally. We do not extrapolate to missing tasks or compute an Overall index.

| Harness | Terminal | DeepSWE | Macro |
|---|---:|---:|---:|
| goose | 66.7% | 71.4% | 69.0% |
| openhands-sdk | 51.9% | 85.7% | 68.8% |
| fx | 70.4% | 57.1% | 63.8% |
| antigravity | 77.8% | 42.9% | 60.3% |
| qwen-code | 74.1% | 42.9% | 58.5% |
| opencode | 55.6% | 57.1% | 56.3% |
| openclaw | 51.9% | 57.1% | 54.5% |
| deepseek-harness | 33.3% | 71.4% | 52.4% |
| reasonix | 55.6% | 42.9% | 49.2% |
| mini-swe-agent | 40.7% | 57.1% | 48.9% |
| cline | 66.7% | 28.6% | 47.6% |
| codex | 51.9% | 42.9% | 47.4% |
| oh-my-pi | 48.1% | 42.9% | 45.5% |
| grok-build | 33.3% | 57.1% | 45.2% |
| bionic | 44.4% | 42.9% | 43.7% |
| claude-code | 44.4% | 42.9% | 43.7% |
| kimi-code | 44.4% | 42.9% | 43.7% |
| crush | 48.1% | 28.6% | 38.4% |
| copilot-cli | 33.3% | 42.9% | 38.1% |
| oppi | 44.4% | 28.6% | 36.5% |
| pi | 44.4% | 28.6% | 36.5% |
| hermes | 40.7% | 28.6% | 34.7% |
| zcode | 40.7% | 28.6% | 34.7% |
| mistral-vibe | 18.5% | 42.9% | 30.7% |
| **Bird 86** | 55.6% | 0.0% | 27.8% |
| minimax-code | 48.1% | 0.0% | 24.1% |
| **Bird 87** | 33.3% | 0.0% | 16.7% |

## Protocol

[Fixed sample](schedule.csv) · [Local receipts](receipts88.json) · [Public controls](controls79.csv) · [Hub v0.1.20 verification](feedback84/check_hub.py) · [Execution notes](competitors88.md)

Bird used Qwen/Qwen4-35B-A3B at Pearl Research, high effort. Public controls used Qwen/Qwen4-35B-A3B-FP8, high effort. The provider does not establish weight parity. We use a custom external controller and the released tasks and verifiers. The proxy, hardware, runtime and price basis differ. Run python -B release_check.py from bench/campaign to reproduce the reports.

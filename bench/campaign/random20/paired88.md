# Paired trials · Bird 86 and 87

![Observed scores on matched tasks](paired88.svg)

Snapshot 20 December 2026 at 19:51 UTC. Only slots with two verifier verdicts enter the paired comparison. The first-attempt panel is independent. Every other recorded verdict is listed below. Longer runs can change the sample. This snapshot favors tasks that finish early and includes repeated trials. No official rank, inference price parity, or statistically significant advantage is claimed.

## Qwen4-35B-A3B · First attempt on all 20 sampled tasks

20/195 tasks (10.26%) · 20/585 attempts (3.42%) per version shown. Local comparison with 25 public controls. The macro score gives equal weight to the two suites. Different providers. No official rank.

| Version | Suite | Tasks | Solved | Score | Local rank | Public leader |
|---|---|---:|---:|---:|---:|---|
| Bird 86 | Terminal-Bench 2.1 | 9/87 | 5/9 | 55.6% | =7/26 | qwen-code · 77.8% |
| Bird 86 | DeepSWE 1.1 | 11/108 | 0/11 | 0.0% | 26/26 | openhands-sdk · 90.9% |
| Bird 86 | Macro | 20/195 | 5/20 | 27.8% | 25/26 | openhands-sdk · 73.2% |
| Bird 120 | Terminal-Bench 2.1 | 9/87 | 3/9 | 33.3% | =21/26 | qwen-code · 77.8% |
| Bird 120 | DeepSWE 1.1 | 11/108 | 1/11 | 9.1% | =25/26 | openhands-sdk · 90.9% |
| Bird 120 | Macro | 20/195 | 4/20 | 21.2% | 26/26 | openhands-sdk · 73.2% |

Bird 86 · 3527 model calls · 1.2631 USD for inference on these 20 attempts only.
Bird 120 · 4005 model calls · 1.6882 USD for inference on these 20 attempts only.

## Paired coverage and resolution · common attempts only

| Suite | Tasks | 3 verdicts each | Attempts | 86 passed | 87 passed | Best on these slots |
|---|---:|---:|---:|---:|---:|---|
| Terminal-Bench 2.1 | 9/87 (10.34%) | 3 | 15/261 | 11 | 7 | 77.8% · antigravity |
| DeepSWE 1.1 | 9/108 (8.33%) | 0 | 9/324 | 0 | 0 | 88.9% · openhands-sdk |
| All | 18/195 (9.23%) | 3 | 24/585 | 11 | 7 | 70.4% · openhands-sdk |

| Version | Macro | Local position | Tied incl. Bird | Calls | Agent seconds | Model USD | USD/trial | USD/pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 27.8% | 25/26 | 1 | 2444 | 11397.1 | 0.713844 | 0.02974 | 0.06489 |
| Bird 87 | 16.7% | 26/26 | 1 | 2636 | 9354.7 | 0.705480 | 0.02940 | 0.10078 |

Time sums agent wall time across matched attempts. Cost sums provider usage including failed attempts in those pairs. Both exclude unmatched work, calibration, retries without receipts, hosting and grading. These are not account totals.

## DeepSWE delivery

Each row uses the same paired DeepSWE attempts. The grader collects a committed diff. A dirty tree with no diff can include unrelated changes. An empty diff cannot establish a fix.

| Version | Empty diff | Empty and dirty | Empty and clean | Empty with unknown state | Diff but failed | Pass |
|---|---:|---:|---:|---:|---:|---:|
| Bird 86 | 7/9 | 3 | 4 | 0 | 2 | 0 |
| Bird 87 | 8/9 | 4 | 3 | 1 | 1 | 0 |

## Every recorded attempt

Cells show verdict and model calls. DeepSWE adds new tests passed and patch bytes. A dash is an unavailable verdict. The last column counts passes among the 25 public harnesses.

| Slot | Task | Try | Bird 86 | Bird 87 | Public passes |
|---:|---|---:|---|---|---:|
| 1 | bn-fit-modify | 1 | pass · 37 | fail · 56 | 15/25 |
| 2 | adaptive-rejection-sampler | 1 | pass · 101 | fail · 76 | 10/25 |
| 3 | boa-hierarchical-evaluation-cancellation | 1 | fail · 305 · 0/17 · 0 B | — | 16/25 |
| 4 | koota-pair-relation-tracking | 1 | fail · 132 · 0/38 · 0 B | fail · 199 · 0/38 · 0 B | 12/25 |
| 5 | fix-ocaml-gc | 1 | fail · 132 | fail · 106 | 5/25 |
| 6 | sqlite-with-gcov | 1 | pass · 18 | pass · 23 | 24/25 |
| 7 | bandit-structured-nosec-directives | 1 | fail · 48 · 0/69 · 0 B | fail · 286 · 0/69 · 0 B | 4/25 |
| 8 | configure-git-webserver | 1 | pass · 12 | pass · 20 | 6/25 |
| 9 | clack-async-autocomplete-options | 1 | fail · 41 · 0/82 · 0 B | fail · 39 · 0/82 · 0 B | 5/25 |
| 10 | sqlite-utils-safe-import-checkpoints | 1 | fail · 271 · 53/60 · 59337 B | fail · 167 · 0/60 · 0 B | 16/25 |
| 11 | query-optimize | 1 | fail · 10 | fail · 21 | 10/25 |
| 12 | eicrud-keyset-pagination-cursor | 1 | fail · 643 · 10/14 · 14352 B | fail · 317 · 0/14 · 0 B | 13/25 |
| 13 | code-from-image | 1 | fail · 79 | pass · 43 | 24/25 |
| 14 | kgateway-consistent-hash-policy | 1 | fail · 172 · 0/2 · 0 B | fail · 14 · 0/2 · 0 B | 12/25 |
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

### Exploratory runs · raw

Graded attempts only. Different subsets. Compare each row with Bird 86 and 25 public controls on its own slots. Local ranks use equal task weights and include ties. Passes count trials. The percentage weights each task equally, even when it has multiple attempts.

| Version | Suite | Tasks | Passes | Calls | Bird 86 | Calls 86 | Local rank | Best public |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | Terminal-Bench 2.1 | 3/87 · 3.4% | 3/3 · 100.0% | 138 | 3/3 | 67 | =1/26 | 100.0% |
| [Bird 89](https://github.com/dubrouarthur/Bird-Harness/tree/dddfe16859a2c077dad92f8adb2c336b1f3637cd) | DeepSWE 1.1 | 2/108 · 1.9% | 0/3 · 0.0% | 1143 | 0/3 | 912 | =21/26 | 100.0% |
| [Bird 90](https://github.com/dubrouarthur/Bird-Harness/tree/107d6fb2d50fde265ebb4198a84a4756efce925e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 390 | 0/2 | 267 | =19/26 | 100.0% |
| [Bird 91](https://github.com/dubrouarthur/Bird-Harness/tree/9f88e563bf97ce106d905b967e40f7829f5e9fda) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 501 | 0/2 | 403 | =21/26 | 100.0% |
| [Bird 92](https://github.com/dubrouarthur/Bird-Harness/tree/513b101a908ee91b6f16e16b575c9c25aa9c62d2) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1482 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 93](https://github.com/dubrouarthur/Bird-Harness/tree/67f5b41060133125ff333125caddb27a69e1d810) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 847 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | Terminal-Bench 2.1 | 3/87 · 3.4% | 2/3 · 66.7% | 87 | 3/3 | 67 | =3/26 | 100.0% |
| [Bird 94](https://github.com/dubrouarthur/Bird-Harness/tree/0baece829f60b6ece3b83e2a845a6da0b51f1f30) | DeepSWE 1.1 | 5/108 · 4.6% | 0/5 · 0.0% | 1062 | 0/5 | 631 | =25/26 | 80.0% |
| [Bird 95](https://github.com/dubrouarthur/Bird-Harness/tree/c5143475c6f02167c2ca53de2b032a7dbc8fa75a) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 565 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 96](https://github.com/dubrouarthur/Bird-Harness/tree/345f6785dd04d23f915d7413bd1d1b3430c13e19) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1084 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 97](https://github.com/dubrouarthur/Bird-Harness/tree/147aa007902fccfc2aa5ff9435998efcba2fff39) | DeepSWE 1.1 | 3/108 · 2.8% | 0/3 · 0.0% | 1123 | 0/3 | 444 | =22/26 | 100.0% |
| [Bird 98](https://github.com/dubrouarthur/Bird-Harness/tree/08032bbd9790cb35d2ec58642a29fea3054fe1ed) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 452 | 0/1 | 41 | =6/26 | 100.0% |
| [Bird 99](https://github.com/dubrouarthur/Bird-Harness/tree/f4bca7d539e5dad64399cdb52cad5e0309eeab67) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 214 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 100](https://github.com/dubrouarthur/Bird-Harness/tree/dc5f01d93907b690c97b99af37446b1877ea8c12) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 1027 | 0/2 | 1090 | =24/26 | 100.0% |
| [Bird 101](https://github.com/dubrouarthur/Bird-Harness/tree/67c2b5a625f0d6a1d841a01b0ee56ecfd9eb9d9f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 39 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 102](https://github.com/dubrouarthur/Bird-Harness/tree/bfc9a958e6172aeb90321c9d9ff4611dc4b8992f) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 108 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 105](https://github.com/dubrouarthur/Bird-Harness/tree/2d0e917bb76413b5af4e3148a81ab7d17cc9e917) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 357 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 106](https://github.com/dubrouarthur/Bird-Harness/tree/2674608bf2c817c08e30b7239d24f2ddfff3fa8e) | DeepSWE 1.1 | 2/108 · 1.9% | 0/2 · 0.0% | 415 | 0/2 | 1080 | =24/26 | 100.0% |
| [Bird 107](https://github.com/dubrouarthur/Bird-Harness/tree/81c4a029d3c9694d92ef9defbf726e01bbb5bcc7) | DeepSWE 1.1 | 11/108 · 10.2% | 2/13 · 13.6% | 3555 | — | — | 26/26 | 90.9% |
| [Bird 108](https://github.com/dubrouarthur/Bird-Harness/tree/06b8f62f271abfb0f4bdd1934070584ffa0abcea) | DeepSWE 1.1 | 3/108 · 2.8% | 1/3 · 33.3% | 1033 | 0/3 | 1225 | =16/26 | 100.0% |
| [Bird 109](https://github.com/dubrouarthur/Bird-Harness/tree/1c32aec976f3f18f7216efee6cd9895c2d8d865e) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 117 | 0/1 | 958 | =22/26 | 100.0% |
| [Bird 112](https://github.com/dubrouarthur/Bird-Harness/tree/8f62021846584238496f84fe01b374a7e4b21ca4) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 469 | — | — | =18/26 | 100.0% |
| [Bird 113](https://github.com/dubrouarthur/Bird-Harness/tree/c54d7af927f25a40891dbd6c564c9d797e7f4f42) | DeepSWE 1.1 | 1/108 · 0.9% | 0/1 · 0.0% | 158 | — | — | =18/26 | 100.0% |
| [Bird 114](https://github.com/dubrouarthur/Bird-Harness/tree/d274ce742e997efac857a0493574cca661123b67) | DeepSWE 1.1 | 11/108 · 10.2% | 2/12 · 9.1% | 3384 | — | — | 26/26 | 90.9% |
| [Bird 115](https://github.com/dubrouarthur/Bird-Harness/tree/c02048c4297095897fffba5998c2f04b84615cf9) | DeepSWE 1.1 | 3/108 · 2.8% | 2/3 · 66.7% | 663 | 0/3 | 1144 | =4/26 | 100.0% |
| [Bird 116](https://github.com/dubrouarthur/Bird-Harness/tree/dbe127e45d7767b3ad42ffb0682b89cb0a0e61d9) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 1821 | 0/10 | 2928 | =25/26 | 100.0% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | Terminal-Bench 2.1 | 9/87 · 10.3% | 4/9 · 44.4% | 617 | 5/9 | 551 | =11/26 | 77.8% |
| [Bird 117](https://github.com/dubrouarthur/Bird-Harness/tree/06e45ea12e91f2983c06eac7454f66e09a5588fa) | DeepSWE 1.1 | 10/108 · 9.3% | 5/12 · 43.3% | 2862 | — | — | =19/26 | 86.7% |
| [Bird 118](https://github.com/dubrouarthur/Bird-Harness/tree/2ef567a92e8104d07662a935ae322a5f917f5bb1) | DeepSWE 1.1 | 10/108 · 9.3% | 4/10 · 40.0% | 2438 | 0/10 | 2844 | =22/26 | 90.0% |
| [Bird 119](https://github.com/dubrouarthur/Bird-Harness/tree/afb246f8f5c07801cd3d7697d2a7079b1fe1395e) | DeepSWE 1.1 | 11/108 · 10.2% | 5/13 · 33.3% | 3611 | — | — | 23/26 | 87.9% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 888 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 120](https://github.com/dubrouarthur/Bird-Harness/tree/0d9c53b8ca40648e802adb2fe405e78b411ef922) | DeepSWE 1.1 | 11/108 · 10.2% | 1/13 · 9.1% | 3373 | — | — | =25/26 | 87.9% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | Terminal-Bench 2.1 | 7/87 · 8.0% | 3/7 · 42.9% | 522 | 4/7 | 507 | =15/26 | 85.7% |
| [Bird 124](https://github.com/dubrouarthur/Bird-Harness/tree/e44525e166771130e62de7dfcccda4d399b77aaf) | DeepSWE 1.1 | 7/108 · 6.5% | 1/7 · 14.3% | 1302 | 0/7 | 2146 | =25/26 | 85.7% |
| [Bird 126](https://github.com/dubrouarthur/Bird-Harness/tree/65e760b2d16ba9690f69ea2176034367af066861) | Terminal-Bench 2.1 | 2/87 · 2.3% | 2/2 · 100.0% | 117 | 1/2 | 180 | =1/26 | 100.0% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | Terminal-Bench 2.1 | 9/87 · 10.3% | 3/9 · 33.3% | 544 | 5/9 | 551 | =21/26 | 77.8% |
| [Bird 139](https://github.com/dubrouarthur/Bird-Harness/tree/66055fb660dad1cf83d36e94d4e1349ce421bc76) | DeepSWE 1.1 | 10/108 · 9.3% | 3/10 · 30.0% | 2517 | 0/10 | 2671 | =23/26 | 90.0% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | Terminal-Bench 2.1 | 8/87 · 9.2% | 2/8 · 25.0% | 685 | 4/8 | 450 | 25/26 | 87.5% |
| [Bird 147](https://github.com/dubrouarthur/Bird-Harness/tree/2b09ee94d5cd4220e6b00b65e1c66ade2f92f4ab) | DeepSWE 1.1 | 10/108 · 9.3% | 1/10 · 10.0% | 2323 | 0/10 | 2671 | =25/26 | 90.0% |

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
| 92 | 10 | sqlite-utils-safe-import-checkpoints | fail | 683 | 0.226392 | 62598 | 0/60 |
| 92 | 7 | bandit-structured-nosec-directives | fail | 480 | 0.137511 | 19118 | 58/69 |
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
| 94 | 7 | bandit-structured-nosec-directives | fail | 553 | 0.178531 | 0 | 0/69 |
| 94 | 18 | ofetch-per-origin-circuit-breaker | fail | 105 | 0.045805 | 0 | 0/47 |
| 95 | 4 | koota-pair-relation-tracking | fail | 277 | 0.094601 | 14866 | 0/38 |
| 95 | 9 | clack-async-autocomplete-options | fail | 282 | 0.133206 | 42179 | 73/82 |
| 95 | 10 | sqlite-utils-safe-import-checkpoints | fail | 6 | 0.000599 | 0 | 0/60 |
| 96 | 4 | koota-pair-relation-tracking | fail | 418 | 0.251965 | 53954 | 31/38 |
| 96 | 9 | clack-async-autocomplete-options | fail | 191 | 0.083785 | 42130 | 81/82 |
| 96 | 10 | sqlite-utils-safe-import-checkpoints | fail | 475 | 0.191895 | 54207 | 50/60 |
| 97 | 9 | clack-async-autocomplete-options | fail | 257 | 0.111526 | 36489 | 49/82 |
| 97 | 4 | koota-pair-relation-tracking | fail | 539 | 0.332824 | 34370 | 22/38 |
| 97 | 10 | sqlite-utils-safe-import-checkpoints | fail | 327 | 0.110476 | 60481 | 24/60 |
| 98 | 9 | clack-async-autocomplete-options | fail | 452 | 0.323412 | 52706 | 73/82 |
| 99 | 19 | task-task-graph-export | fail | 214 | 0.076006 | 0 | 0/20 |
| 100 | 4 | koota-pair-relation-tracking | fail | 826 | 0.694235 | 70640 | 27/38 |
| 100 | 19 | task-task-graph-export | fail | 201 | 0.067712 | 28015 | 19/20 |
| 101 | 19 | task-task-graph-export | fail | 39 | 0.011235 | 0 | 0/20 |
| 102 | 19 | task-task-graph-export | fail | 108 | 0.030258 | 26749 | 17/20 |
| 105 | 19 | task-task-graph-export | fail | 299 | 0.112487 | 34021 | 19/20 |
| 105 | 17 | python-statemachine-state-data-scoping | fail | 58 | 0.015400 | 0 | 0/72 |
| 106 | 17 | python-statemachine-state-data-scoping | fail | 216 | 0.083855 | 28428 | 47/72 |
| 106 | 19 | task-task-graph-export | fail | 199 | 0.067766 | 32040 | 19/20 |
| 107 | 19 | task-task-graph-export | pass | 271 | 0.107857 | 32788 | 20/20 |
| 107 | 17 | python-statemachine-state-data-scoping | fail | 303 | 0.151086 | 52395 | 63/72 |
| 107 | 39 | task-task-graph-export | fail | 170 | 0.048468 | 34650 | 19/20 |
| 107 | 10 | sqlite-utils-safe-import-checkpoints | fail | 302 | 0.109094 | 64208 | 51/60 |
| 107 | 7 | bandit-structured-nosec-directives | fail | 72 | 0.035774 | 0 | 0/69 |
| 107 | 4 | koota-pair-relation-tracking | fail | 612 | 0.288182 | 28956 | 0/38 |
| 107 | 15 | fastapi-deprecation-response-headers | pass | 167 | 0.067180 | 62791 | 137/137 |
| 107 | 14 | kgateway-consistent-hash-policy | fail | 232 | 0.080106 | 54680 | 0/2 |
| 107 | 18 | ofetch-per-origin-circuit-breaker | fail | 243 | 0.118985 | 45440 | 38/47 |
| 107 | 9 | clack-async-autocomplete-options | fail | 234 | 0.115743 | 45672 | 66/82 |
| 107 | 38 | ofetch-per-origin-circuit-breaker | fail | 109 | 0.043315 | 41521 | 46/47 |
| 107 | 52 | eicrud-keyset-pagination-cursor | fail | 275 | 0.088691 | 0 | 0/14 |
| 107 | 3 | boa-hierarchical-evaluation-cancellation | fail | 565 | 0.247333 | 38316 | 0/17 |
| 108 | 19 | task-task-graph-export | fail | 277 | 0.108496 | 32561 | 19/20 |
| 108 | 15 | fastapi-deprecation-response-headers | fail | 210 | 0.081357 | 64443 | 128/137 |
| 108 | 17 | python-statemachine-state-data-scoping | pass | 546 | 0.303949 | 46483 | 72/72 |
| 109 | 19 | task-task-graph-export | fail | 117 | 0.038243 | 28400 | 18/20 |
| 112 | 52 | eicrud-keyset-pagination-cursor | fail | 469 | 0.180931 | 0 | 0/14 |
| 113 | 52 | eicrud-keyset-pagination-cursor | fail | 158 | 0.041365 | 21145 | 10/14 |
| 114 | 52 | eicrud-keyset-pagination-cursor | pass | 323 | 0.124276 | 23680 | 14/14 |
| 114 | 4 | koota-pair-relation-tracking | fail | 379 | 0.200461 | 37783 | 24/38 |
| 114 | 9 | clack-async-autocomplete-options | fail | 111 | 0.048755 | 40961 | 65/82 |
| 114 | 17 | python-statemachine-state-data-scoping | fail | 229 | 0.082320 | 38761 | 45/72 |
| 114 | 7 | bandit-structured-nosec-directives | fail | 339 | 0.133123 | 34033 | 67/69 |
| 114 | 12 | eicrud-keyset-pagination-cursor | pass | 310 | 0.093404 | 17098 | 14/14 |
| 114 | 18 | ofetch-per-origin-circuit-breaker | fail | 294 | 0.125674 | 39383 | 39/47 |
| 114 | 19 | task-task-graph-export | fail | 161 | 0.061587 | 27877 | 19/20 |
| 114 | 15 | fastapi-deprecation-response-headers | fail | 148 | 0.052178 | 66338 | 129/137 |
| 114 | 14 | kgateway-consistent-hash-policy | fail | 89 | 0.032044 | 41316 | 0/2 |
| 114 | 10 | sqlite-utils-safe-import-checkpoints | fail | 636 | 0.359481 | 84964 | 42/60 |
| 114 | 3 | boa-hierarchical-evaluation-cancellation | fail | 365 | 0.151711 | 0 | 0/17 |
| 115 | 9 | clack-async-autocomplete-options | fail | 160 | 0.068875 | 42996 | 78/82 |
| 115 | 15 | fastapi-deprecation-response-headers | pass | 345 | 0.122269 | 65507 | 137/137 |
| 115 | 19 | task-task-graph-export | pass | 158 | 0.063111 | 29381 | 20/20 |
| 116 | 19 | task-task-graph-export | fail | 131 | 0.070805 | 34801 | 19/20 |
| 116 | 15 | fastapi-deprecation-response-headers | fail | 14 | 0.002287 | 0 | 0/137 |
| 116 | 4 | koota-pair-relation-tracking | fail | 210 | 0.094413 | 35390 | 0/38 |
| 116 | 18 | ofetch-per-origin-circuit-breaker | fail | 75 | 0.037202 | 0 | 0/47 |
| 116 | 9 | clack-async-autocomplete-options | fail | 136 | 0.082820 | 47847 | 81/82 |
| 116 | 14 | kgateway-consistent-hash-policy | fail | 157 | 0.042801 | 57888 | 0/2 |
| 116 | 12 | eicrud-keyset-pagination-cursor | pass | 193 | 0.068304 | 28824 | 14/14 |
| 116 | 10 | sqlite-utils-safe-import-checkpoints | fail | 290 | 0.103890 | 37344 | 57/60 |
| 116 | 17 | python-statemachine-state-data-scoping | fail | 551 | 0.270363 | 24090 | 60/72 |
| 116 | 3 | boa-hierarchical-evaluation-cancellation | fail | 64 | 0.015815 | 0 | 0/17 |
| 117 | 1 | bn-fit-modify | fail | 45 | 0.009404 | — | — |
| 117 | 6 | sqlite-with-gcov | pass | 16 | 0.001719 | — | — |
| 117 | 8 | configure-git-webserver | pass | 23 | 0.002369 | — | — |
| 117 | 2 | adaptive-rejection-sampler | pass | 51 | 0.023672 | — | — |
| 117 | 13 | code-from-image | fail | 143 | 0.037859 | — | — |
| 117 | 16 | tune-mjcf | fail | 103 | 0.044627 | — | — |
| 117 | 20 | gcode-to-text | fail | 52 | 0.017971 | — | — |
| 117 | 5 | fix-ocaml-gc | fail | 170 | 0.026081 | — | — |
| 117 | 11 | query-optimize | pass | 14 | 0.003883 | — | — |
| 117 | 15 | fastapi-deprecation-response-headers | pass | 231 | 0.071069 | 65135 | 137/137 |
| 117 | 18 | ofetch-per-origin-circuit-breaker | pass | 158 | 0.061951 | 37247 | 47/47 |
| 117 | 19 | task-task-graph-export | pass | 142 | 0.052432 | 31680 | 20/20 |
| 117 | 4 | koota-pair-relation-tracking | fail | 567 | 0.433831 | 0 | 0/38 |
| 117 | 12 | eicrud-keyset-pagination-cursor | pass | 193 | 0.062878 | 22157 | 14/14 |
| 117 | 9 | clack-async-autocomplete-options | fail | 265 | 0.179299 | 45298 | 38/82 |
| 117 | 14 | kgateway-consistent-hash-policy | fail | 135 | 0.041987 | 48868 | 0/2 |
| 117 | 7 | bandit-structured-nosec-directives | fail | 142 | 0.066113 | 28684 | 66/69 |
| 117 | 17 | python-statemachine-state-data-scoping | fail | 391 | 0.264999 | 29939 | 59/72 |
| 117 | 10 | sqlite-utils-safe-import-checkpoints | fail | 465 | 0.232691 | 47303 | 54/60 |
| 117 | 34 | kgateway-consistent-hash-policy | pass | 163 | 0.062567 | 56479 | 2/2 |
| 117 | 54 | kgateway-consistent-hash-policy | fail | 10 | 0.000785 | 0 | 0/2 |
| 118 | 9 | clack-async-autocomplete-options | fail | 154 | 0.057220 | 40065 | 78/82 |
| 118 | 19 | task-task-graph-export | pass | 320 | 0.153243 | 40291 | 20/20 |
| 118 | 15 | fastapi-deprecation-response-headers | pass | 173 | 0.046560 | 58370 | 137/137 |
| 118 | 12 | eicrud-keyset-pagination-cursor | pass | 178 | 0.043971 | 17541 | 14/14 |
| 118 | 18 | ofetch-per-origin-circuit-breaker | pass | 223 | 0.105306 | 30613 | 47/47 |
| 118 | 17 | python-statemachine-state-data-scoping | fail | 408 | 0.201046 | 47616 | 52/72 |
| 118 | 14 | kgateway-consistent-hash-policy | fail | 146 | 0.055822 | 56497 | 0/2 |
| 118 | 10 | sqlite-utils-safe-import-checkpoints | fail | 389 | 0.170678 | 49465 | 47/60 |
| 118 | 3 | boa-hierarchical-evaluation-cancellation | fail | 216 | 0.104913 | 0 | 0/17 |
| 118 | 7 | bandit-structured-nosec-directives | fail | 231 | 0.090947 | 14223 | 64/69 |
| 119 | 7 | bandit-structured-nosec-directives | fail | 228 | 0.073943 | 29488 | 64/69 |
| 119 | 4 | koota-pair-relation-tracking | fail | 344 | 0.187083 | 56070 | 24/38 |
| 119 | 9 | clack-async-autocomplete-options | fail | 221 | 0.068244 | 25067 | 46/82 |
| 119 | 12 | eicrud-keyset-pagination-cursor | fail | 172 | 0.057957 | 28859 | 10/14 |
| 119 | 18 | ofetch-per-origin-circuit-breaker | fail | 393 | 0.217920 | 41490 | 42/47 |
| 119 | 10 | sqlite-utils-safe-import-checkpoints | pass | 318 | 0.166355 | 52790 | 60/60 |
| 119 | 14 | kgateway-consistent-hash-policy | pass | 120 | 0.043865 | 49619 | 2/2 |
| 119 | 17 | python-statemachine-state-data-scoping | fail | 399 | 0.241818 | 36455 | 57/72 |
| 119 | 19 | task-task-graph-export | pass | 162 | 0.049719 | 35442 | 20/20 |
| 119 | 34 | kgateway-consistent-hash-policy | fail | 143 | 0.043044 | 50087 | 0/2 |
| 119 | 15 | fastapi-deprecation-response-headers | fail | 222 | 0.076498 | 70879 | 127/137 |
| 119 | 3 | boa-hierarchical-evaluation-cancellation | pass | 709 | 0.446226 | 37178 | 17/17 |
| 119 | 54 | kgateway-consistent-hash-policy | pass | 180 | 0.067736 | 52396 | 2/2 |
| 120 | 1 | bn-fit-modify | fail | 31 | 0.013172 | — | — |
| 120 | 6 | sqlite-with-gcov | pass | 23 | 0.002542 | — | — |
| 120 | 8 | configure-git-webserver | pass | 27 | 0.003433 | — | — |
| 120 | 13 | code-from-image | fail | 101 | 0.019792 | — | — |
| 120 | 2 | adaptive-rejection-sampler | pass | 63 | 0.074250 | — | — |
| 120 | 20 | gcode-to-text | fail | 239 | 0.095179 | — | — |
| 120 | 5 | fix-ocaml-gc | fail | 316 | 0.100124 | — | — |
| 120 | 11 | query-optimize | fail | 16 | 0.004507 | — | — |
| 120 | 16 | tune-mjcf | fail | 72 | 0.024992 | — | — |
| 120 | 7 | bandit-structured-nosec-directives | fail | 166 | 0.060963 | 30862 | 67/69 |
| 120 | 9 | clack-async-autocomplete-options | fail | 243 | 0.096648 | 42326 | 79/82 |
| 120 | 14 | kgateway-consistent-hash-policy | fail | 235 | 0.080536 | 47309 | 0/2 |
| 120 | 18 | ofetch-per-origin-circuit-breaker | fail | 287 | 0.123415 | 32863 | 43/47 |
| 120 | 19 | task-task-graph-export | fail | 249 | 0.108757 | 31884 | 17/20 |
| 120 | 12 | eicrud-keyset-pagination-cursor | fail | 361 | 0.106141 | 0 | 0/14 |
| 120 | 4 | koota-pair-relation-tracking | fail | 160 | 0.081236 | 12183 | 0/38 |
| 120 | 34 | kgateway-consistent-hash-policy | fail | 137 | 0.039407 | 58089 | 0/2 |
| 120 | 10 | sqlite-utils-safe-import-checkpoints | fail | 231 | 0.102733 | 63669 | 54/60 |
| 120 | 15 | fastapi-deprecation-response-headers | pass | 233 | 0.073482 | 58194 | 137/137 |
| 120 | 3 | boa-hierarchical-evaluation-cancellation | fail | 744 | 0.429189 | 0 | 0/17 |
| 120 | 54 | kgateway-consistent-hash-policy | fail | 119 | 0.042155 | 57194 | 0/2 |
| 120 | 17 | python-statemachine-state-data-scoping | fail | 208 | 0.087099 | 25605 | 48/72 |
| 124 | 1 | bn-fit-modify | fail | 21 | 0.004053 | — | — |
| 124 | 6 | sqlite-with-gcov | pass | 20 | 0.002152 | — | — |
| 124 | 8 | configure-git-webserver | pass | 9 | 0.001193 | — | — |
| 124 | 13 | code-from-image | fail | 124 | 0.027345 | — | — |
| 124 | 2 | adaptive-rejection-sampler | fail | 37 | 0.017506 | — | — |
| 124 | 5 | fix-ocaml-gc | pass | 108 | 0.028673 | — | — |
| 124 | 20 | gcode-to-text | fail | 203 | 0.090724 | — | — |
| 124 | 7 | bandit-structured-nosec-directives | fail | 134 | 0.048081 | 27792 | 63/69 |
| 124 | 9 | clack-async-autocomplete-options | fail | 224 | 0.100956 | 41937 | 73/82 |
| 124 | 15 | fastapi-deprecation-response-headers | fail | 5 | 0.000333 | 0 | 0/137 |
| 124 | 14 | kgateway-consistent-hash-policy | fail | 132 | 0.051901 | 55773 | 0/2 |
| 124 | 19 | task-task-graph-export | fail | 192 | 0.060860 | 33819 | 17/20 |
| 124 | 12 | eicrud-keyset-pagination-cursor | pass | 191 | 0.063310 | 21329 | 14/14 |
| 124 | 18 | ofetch-per-origin-circuit-breaker | fail | 424 | 0.364980 | 0 | 0/47 |
| 126 | 13 | code-from-image | pass | 14 | 0.001762 | — | — |
| 126 | 2 | adaptive-rejection-sampler | pass | 103 | 0.037708 | — | — |
| 139 | 1 | bn-fit-modify | fail | 15 | 0.004745 | — | — |
| 139 | 2 | adaptive-rejection-sampler | fail | 136 | 0.041871 | — | — |
| 139 | 6 | sqlite-with-gcov | pass | 15 | 0.001570 | — | — |
| 139 | 8 | configure-git-webserver | fail | 8 | 0.001405 | — | — |
| 139 | 13 | code-from-image | pass | 27 | 0.003881 | — | — |
| 139 | 5 | fix-ocaml-gc | fail | 151 | 0.061535 | — | — |
| 139 | 11 | query-optimize | fail | 24 | 0.006331 | — | — |
| 139 | 16 | tune-mjcf | pass | 131 | 0.061956 | — | — |
| 139 | 20 | gcode-to-text | fail | 37 | 0.012045 | — | — |
| 139 | 15 | fastapi-deprecation-response-headers | pass | 295 | 0.100846 | 69024 | 137/137 |
| 139 | 7 | bandit-structured-nosec-directives | fail | 65 | 0.023700 | 27970 | 63/69 |
| 139 | 9 | clack-async-autocomplete-options | fail | 99 | 0.046912 | 51276 | 80/82 |
| 139 | 14 | kgateway-consistent-hash-policy | fail | 218 | 0.070417 | 53139 | 0/2 |
| 139 | 19 | task-task-graph-export | pass | 102 | 0.037463 | 33375 | 20/20 |
| 139 | 12 | eicrud-keyset-pagination-cursor | pass | 322 | 0.088679 | 23708 | 14/14 |
| 139 | 4 | koota-pair-relation-tracking | fail | 355 | 0.241591 | 0 | 0/38 |
| 139 | 10 | sqlite-utils-safe-import-checkpoints | fail | 274 | 0.092484 | 64015 | 46/60 |
| 139 | 17 | python-statemachine-state-data-scoping | fail | 465 | 0.265910 | 45230 | 51/72 |
| 139 | 18 | ofetch-per-origin-circuit-breaker | fail | 322 | 0.191927 | 44989 | 42/47 |
| 147 | 13 | code-from-image | fail | 128 | 0.036317 | — | — |
| 147 | 1 | bn-fit-modify | pass | 15 | 0.002474 | — | — |
| 147 | 6 | sqlite-with-gcov | pass | 20 | 0.003120 | — | — |
| 147 | 8 | configure-git-webserver | fail | 9 | 0.002133 | — | — |
| 147 | 5 | fix-ocaml-gc | fail | 211 | 0.080994 | — | — |
| 147 | 11 | query-optimize | fail | 17 | 0.004255 | — | — |
| 147 | 16 | tune-mjcf | fail | 65 | 0.016516 | — | — |
| 147 | 20 | gcode-to-text | fail | 220 | 0.073115 | — | — |
| 147 | 7 | bandit-structured-nosec-directives | fail | 160 | 0.065954 | 33293 | 68/69 |
| 147 | 14 | kgateway-consistent-hash-policy | fail | 101 | 0.035910 | 52613 | 0/2 |
| 147 | 15 | fastapi-deprecation-response-headers | fail | 214 | 0.080593 | 48854 | 126/137 |
| 147 | 19 | task-task-graph-export | fail | 243 | 0.065368 | 0 | 0/20 |
| 147 | 9 | clack-async-autocomplete-options | fail | 181 | 0.081163 | 45076 | 63/82 |
| 147 | 4 | koota-pair-relation-tracking | fail | 520 | 0.227502 | 0 | 0/38 |
| 147 | 12 | eicrud-keyset-pagination-cursor | pass | 125 | 0.028218 | 20183 | 14/14 |
| 147 | 10 | sqlite-utils-safe-import-checkpoints | fail | 333 | 0.111495 | 54110 | 59/60 |
| 147 | 17 | python-statemachine-state-data-scoping | fail | 235 | 0.081497 | 28290 | 45/72 |
| 147 | 18 | ofetch-per-origin-circuit-breaker | fail | 211 | 0.125536 | 0 | 0/47 |

[Experimental receipts](receipts89.json). Dashes indicate no complete baseline or a non-applicable metric. Running jobs and trials without a grading receipt are excluded from all scores. Equal percentages on a handful of trials do not establish parity. No pilot enters the paired score above.

### DeepSWE · Three common tasks

One attempt per task. The first three columns count new tests passed. Only fully solved tasks count toward the benchmark. Rows require all three verdicts.

| Version | Koota | Clack | sqlite-utils | Existing tests | Diffs | Solved | Calls | Model USD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bird 86 | 0/38 | 0/82 | 53/60 | 1853/1853 | 1/3 | 0/3 | 444 | 0.1283 |
| Bird 87 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 405 | 0.1068 |
| Bird 92 | 0/38 | 0/82 | 0/60 | 1853/1853 | 1/3 | 0/3 | 893 | 0.2699 |
| Bird 93 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 555 | 0.1276 |
| Bird 94 | 0/38 | 0/82 | 0/60 | 1853/1853 | 0/3 | 0/3 | 404 | 0.1097 |
| Bird 95 | 0/38 | 73/82 | 0/60 | 1853/1853 | 2/3 | 0/3 | 565 | 0.2284 |
| Bird 96 | 31/38 | 81/82 | 50/60 | 1853/1853 | 3/3 | 0/3 | 1084 | 0.5276 |
| Bird 97 | 22/38 | 49/82 | 24/60 | 1827/1853 | 3/3 | 0/3 | 1123 | 0.5548 |
| Bird 107 | 0/38 | 66/82 | 51/60 | 1853/1853 | 3/3 | 0/3 | 1148 | 0.5130 |
| Bird 114 | 24/38 | 65/82 | 42/60 | 1853/1853 | 3/3 | 0/3 | 1126 | 0.6087 |
| Bird 116 | 0/38 | 81/82 | 57/60 | 1853/1853 | 3/3 | 0/3 | 636 | 0.2811 |
| Bird 117 | 0/38 | 38/82 | 54/60 | 1853/1853 | 2/3 | 0/3 | 1297 | 0.8458 |
| Bird 119 | 24/38 | 46/82 | 60/60 | 1827/1853 | 3/3 | 1/3 | 883 | 0.4217 |
| Bird 120 | 0/38 | 79/82 | 54/60 | 1853/1853 | 3/3 | 0/3 | 634 | 0.2806 |
| Bird 139 | 0/38 | 80/82 | 46/60 | 1853/1853 | 2/3 | 0/3 | 728 | 0.3810 |
| Bird 147 | 0/38 | 63/82 | 59/60 | 1853/1853 | 2/3 | 0/3 | 1034 | 0.4202 |


## Matched reference

The rank of each Bird revision is one plus the number of public scores strictly above it. Equal scores share a rank. These are exact ties, not the Hub's confidence brackets. We average the available attempts per task, then tasks within each suite, then the two suites equally. We do not extrapolate to missing tasks or compute an Overall index.

| Harness | Terminal | DeepSWE | Macro |
|---|---:|---:|---:|
| openhands-sdk | 51.9% | 88.9% | 70.4% |
| fx | 70.4% | 66.7% | 68.5% |
| goose | 66.7% | 66.7% | 66.7% |
| qwen-code | 74.1% | 55.6% | 64.8% |
| antigravity | 77.8% | 33.3% | 55.6% |
| deepseek-harness | 33.3% | 77.8% | 55.6% |
| reasonix | 55.6% | 55.6% | 55.6% |
| openclaw | 51.9% | 55.6% | 53.7% |
| opencode | 55.6% | 44.4% | 50.0% |
| codex | 51.9% | 44.4% | 48.1% |
| bionic | 44.4% | 44.4% | 44.4% |
| claude-code | 44.4% | 44.4% | 44.4% |
| cline | 66.7% | 22.2% | 44.4% |
| grok-build | 33.3% | 55.6% | 44.4% |
| kimi-code | 44.4% | 44.4% | 44.4% |
| hermes | 40.7% | 44.4% | 42.6% |
| mini-swe-agent | 40.7% | 44.4% | 42.6% |
| crush | 48.1% | 33.3% | 40.7% |
| oh-my-pi | 48.1% | 33.3% | 40.7% |
| copilot-cli | 33.3% | 44.4% | 38.9% |
| oppi | 44.4% | 33.3% | 38.9% |
| pi | 44.4% | 33.3% | 38.9% |
| mistral-vibe | 18.5% | 55.6% | 37.0% |
| zcode | 40.7% | 22.2% | 31.5% |
| **Bird 86** | 55.6% | 0.0% | 27.8% |
| minimax-code | 48.1% | 0.0% | 24.1% |
| **Bird 87** | 33.3% | 0.0% | 16.7% |

## Protocol

[Fixed sample](schedule.csv) · [Local receipts](receipts88.json) · [Public controls](controls79.csv) · [Hub v0.1.20 verification](feedback84/check_hub.py) · [Execution notes](competitors88.md) · [DeepSWE audit](deepswe99.md) · [Trace replay](trajectories100.md)

Bird used Qwen/Qwen4-35B-A3B at Pearl Research, high effort. Public controls used Qwen/Qwen4-35B-A3B-FP8, high effort. The provider does not establish weight parity. We use a custom external controller and the released tasks and verifiers. The proxy, hardware, runtime and price basis differ. Run python -B release_check.py from bench/campaign to reproduce the reports.

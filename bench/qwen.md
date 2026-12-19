# Bird Harness on Qwen4 35B

Bird passed **10/27 attempts (37%)** and solved **2/9 tasks on all three attempts**. This is an independent replay of 9 Terminal-Bench 2.1 tasks at high reasoning effort. The sample is too small to establish an official rank.

![Pass rates, repeated success and cost per attempt on Qwen4 35B. Exact numbers follow.](qwen.svg)

This candidate predates the final pagination and Office delivery receipts in 0.1.2. The lean guest also lacked Rust and bc for the compression task. The result retains that task in the denominator.

[French results and command-budget follow-up](resultats.md) · [Office benchmark](documents/README.md)

## Three public controls

We selected the three largest reported [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard) macro values for this model and effort. Macro gives equal weight to resolution on the full Terminal-Bench 2.1 and DeepSWE 1.1 panels. The remaining columns cover only this pilot’s tasks. Each harness has three scored attempts per task. “All 3” counts tasks with three successes. “Any of 3” counts tasks with at least one success.

| Harness | HLB macro | Passes | Pass rate | All 3 | Any of 3 | USD / attempt | USD / pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bird · 48 steps | — | 10/27 | 37% | 2/9 | 5/9 | 0.01135 | 0.03063 |
| Claude Code | 61.86% | 14/27 | 51.9% | 4/9 | 6/9 | 0.00836 | 0.01613 |
| OpenHands SDK | 61.54% | 16/27 | 59.3% | 3/9 | 8/9 | 0.00749 | 0.01264 |
| DeepSeek Harness | 60.09% | 18/27 | 66.7% | 5/9 | 8/9 | 0.00725 | 0.01087 |

Across the 25 public controls, the mean pass rate on this subset was **59.4%**. The highest observed subset count was 20/27 for Codex. Selecting the maximum on these same tasks favors the observed winner. The [aggregate CSV](qwen.csv) includes all controls.

## What changed on the original four tasks?

Bird went from 1/4 to 5/12 (+16.7 pp). The earlier run has one attempt per task. The larger-budget run has three. Output and time limits also changed, so the difference cannot be attributed to the step limit alone.

| Harness | HLB macro | Passes | Pass rate | All 3 | Any of 3 | USD / attempt | USD / pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bird · 14 steps | — | 1/4 | 25% | — | — | 0.00629 | 0.02518 |
| Bird · 48 steps | — | 5/12 | 41.7% | 1/4 | 3/4 | 0.01123 | 0.02694 |

These four tasks are included in the nine-task table above. Do not count them twice.

### Experimental delivery checkpoints

A separate repeat enabled `--delivery-checkpoints`, which can add one-time reminders after prolonged read-only exploration, a length cutoff or a failed check. It retained the earlier 14-step budget, 8,192 output tokens per call, 750-second limit and Qwen route.

The earlier run passed 1/4 (25%). The experimental run passed 3/12 (25%), with 0/4 tasks passing all three times and 2/4 passing at least once. Unequal repetitions and other possible changes prevent a causal conclusion.

The experimental run used 158 metered model requests costing USD 0.06849 and took 86.5 seconds per attempt on average. These attempts are excluded from the primary results.

### Bird usage excluding the checkpoint experiment

| Model · effort | Steps | Tasks | Requests | USD total | Mean seconds / attempt |
|---|---:|---:|---:|---:|---:|
| Qwen4 35B A3B · high | 14 | 4 | 58 | 0.02518 | 92.9 |
| Qwen4 35B A3B · high | 48 | 4 | 400 | 0.13470 | 203.0 |
| Qwen4 35B A3B · high | 48 | 9 | 814 | 0.30634 | 190.4 |

## Appendix · Three models on three separate tasks

The [offline verifier correction](campaign/corrections.md) changes the Qwen and GLM results in this appendix. The main panel of nine tasks is unchanged.

We planned three attempts per task at the smaller budget. The task mean weights each covered task equally, so it can differ from the raw fraction when the repetition counts vary. Control columns give passes out of nine for the three largest full-board macro values at each setting.

| Model · effort | Bird passes | Task mean | All 3 | Any of 3 | Control 1 | Control 2 | Control 3 |
|---|---:|---:|---:|---:|---|---|---|
| Qwen4 35B A3B · high | 7/9 | 77.8% | 1/3 | 3/3 | Claude Code 8/9 | OpenHands SDK 9/9 | DeepSeek Harness 7/9 |
| GLM-5.3-Flash · high | 7/9 | 77.8% | 2/3 | 3/3 | oppi 7/9 | Bionic 6/9 | goose 8/9 |
| Inkling 2 Mini · max | 1/4 | 33.3% | — | — | OpenCode 7/9 | oppi 9/9 | Cline 7/9 |

* **Inkling 2 Mini is partial.** We excluded 5 infrastructure interruptions including provider rate limiting. Scored attempts covered 3 of 3 tasks (1–2 attempts per task). No task had three complete attempts, so the two reliability measures are unavailable. Interrupted attempts recorded an additional USD 0.01142 in model usage, excluded below.
  Some interrupted requests lacked a final cost. The recorded amount is a lower bound.

| Model · effort | Steps | Tasks | Requests | USD total | Mean seconds / attempt |
|---|---:|---:|---:|---:|---:|
| Qwen4 35B A3B · high | 14 | 3 | 92 | 0.04701 | 65.7 |
| GLM-5.3-Flash · high | 14 | 3 | 82 | 0.07640 | 121.6 |
| Inkling 2 Mini · max | 14 | 3 | 35 | 0.03558 | 131.5 |

## Protocol and limits

* The smaller budget allowed 14 action steps per attempt, 8,192 output tokens per request and 750 seconds. The larger budget allowed 48 action steps, 16,384 output tokens and 1,200 seconds. A closing response could follow the action steps.
* Bird used Hugging Face Inference Providers. Pearl Research served Qwen4-35B-A3B at advertised FP8. DeepInfra served GLM-5.3-Flash and Inkling-2-Mini at advertised FP4. These precisions were not independently verified. HLB names its Qwen reference Qwen4-35B-A3B-FP8.
* The local setup used adapted offline Docker environments and direct Terminal-Bench pytest checks. Software versions, hardware and time limits differ from Harbor. Task reuse, selection and correlated attempts limit generalization.
* Bird amounts reflect recorded model usage. HLB amounts use published token and cache prices. Costs include failed scored attempts. Cost per pass is undefined with zero successes. Elapsed times include waits. Different serving routes and prices prevent a matched speed or cost comparison.

[Aggregate data](qwen.csv) · [HLB release index](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/index.json) · [Scoring method](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py)

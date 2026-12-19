# Bird Harness on four Terminal-Bench 2.1 tasks

Bird passed **3 of 12 attempts** across three model settings. Each setting used the same four tasks. One additional pass changes a single setting’s result by 25 percentage points. This independent pilot cannot establish an official rank or a reliable performance advantage.

![Passes per attempt for Bird and three public controls per model. The table gives the exact values.](pilot.svg)

## Results

The controls are the three highest published [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard) macro values for each model and effort in release 0.1.19. Macro averages resolution on Terminal-Bench 2.1 and DeepSWE 1.1. Selection uses the full-board measure, so a different harness can lead on the four-task subset. The controls are ordered by macro. The chart and panel column report **passes per attempt** on that subset. Bird has one attempt per task. Each control has three.

| Model · effort | Harness | Full HLB macro | Panel | Pass rate | USD / attempt |
|---|---|---:|---:|---:|---:|
| Qwen4 35B A3B · high | Bird | — | 1/4 | 25% | 0.00629 |
| Qwen4 35B A3B · high | Claude Code | 61.86% | 6/12 | 50% | 0.00885 |
| Qwen4 35B A3B · high | OpenHands SDK | 61.54% | 8/12 | 66.7% | 0.00887 |
| Qwen4 35B A3B · high | DeepSeek Harness | 60.09% | 8/12 | 66.7% | 0.00668 |
| GLM-5.3-Flash · high | Bird | — | 1/4 | 25% | 0.00927 |
| GLM-5.3-Flash · high | oppi | 70.45% | 12/12 | 100% | 0.07530 |
| GLM-5.3-Flash · high | Bionic | 68.95% | 11/12 | 91.7% | 0.08526 |
| GLM-5.3-Flash · high | goose | 67.72% | 11/12 | 91.7% | 0.05396 |
| Inkling 2 Mini · max | Bird | — | 1/4 | 25% | 0.00822 |
| Inkling 2 Mini · max | OpenCode | 48.31% | 5/12 | 41.7% | 0.00979 |
| Inkling 2 Mini · max | oppi | 47.66% | 4/12 | 33.3% | 0.01406 |
| Inkling 2 Mini · max | Cline | 47.30% | 4/12 | 33.3% | 0.00675 |

## Bird usage

Provider usage totaled **USD 0.09511** over **154 metered model requests**. The sum of recorded attempt durations was 1190.7 seconds. Durations include waits and can overlap if several attempts run concurrently.

| Model | HF Inference Provider | Advertised precision | Requests | USD total | Mean seconds / attempt |
|---|---|---|---:|---:|---:|
| Qwen4 35B A3B | Pearl Research | FP8 | 58 | 0.02518 | 92.9 |
| GLM-5.3-Flash | DeepInfra | FP4 | 51 | 0.03707 | 101.7 |
| Inkling 2 Mini | DeepInfra | FP4 | 45 | 0.03286 | 103.1 |

## Protocol and limits

* Each Bird attempt allowed 14 action steps plus a closing response, at most 8,192 output tokens per request and a nominal 750-second limit. Tools ran in an adapted offline Docker environment. The evaluator used the Terminal-Bench 2.1 pytest checks directly. The official Harbor images, software versions and hardware differ.
* The Qwen reference is Qwen4-35B-A3B-FP8. The GLM and Inkling reference routes can differ from Bird's routes. Advertised precision is unverified. Provider routing, caching, tool limits and hardware can affect outcomes and cost.
* Bird amounts reflect the provider's recorded model usage. HLB amounts use its published token price sheets and cache discounts. Both denominators include failed scored attempts. No matched cost or speed advantage can be inferred.
* These tasks have been used in prior pilots. The sample does not cover the full benchmarks. Single attempts cannot measure three-run reliability. Statistical ties on the full board can include additional controls.

[Aggregate data](pilot.csv) · [HLB release index](https://huggingface.co/buckets/harness-hub/harness-leaderboard/resolve/releases/v0.1.19/20261218T151346Z/index.json) · [Scoring method](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py)

# Bird and the Harness Leaderboard

This audit uses the [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard) by Joel Niklaus and Younes Belkada, release **0.1.19**, published 18 December 2026. All scores below are public reference measurements by the leaderboard authors. Bird has no entry in this release.

The accompanying [CSV](harness-hub-0.1.19.csv) contains 25 harnesses for each of seven model and reasoning settings, plus 25 rows for the published aggregate. Its source is the [public API](https://harness-hub-harness-leaderboard.hf.space/api/index), generated 19 December 2026 at 20:37:54 UTC. The [Qwen table](campaign/twelve/leaderboard.md) separates the full ranking from the 12-task comparison. The [frozen results](https://huggingface.co/buckets/harness-hub/harness-leaderboard/tree/releases/v0.1.19/20261218T151346Z) retain the individual reference verdicts. The [implementation](https://huggingface.co/spaces/harness-hub/harness-leaderboard/tree/b440a1d965b6a02f991521321de96a6c56d5c76d) is pinned at b440a1d965b6a02f991521321de96a6c56d5c76d.

## Targets for a controlled replication

| Model | Effort | Highest observed resolution | Macro (%) | 95% interval (%) | TB 2.1 (%) | DeepSWE 1.1 (%) | In first group | Bird · full HLB |
|---|---|---|---:|---:|---:|---:|---:| --- |
| All five models | All | oppi | 53.59 | 51.02–56.16 | 63.26 | 43.92 | 6 | Unranked |
| GLM-5.3-Flash | low | oppi | 61.68 | 55.07–68.28 | 70.88 | 52.47 | 12 | Unranked |
| GLM-5.3-Flash | high | oppi | 70.45 | 64.19–76.71 | 77.01 | 63.89 | 4 | Unranked |
| DeepSeek-V4.1-Flash | low | OpenCode | 71.65 | 65.42–77.87 | 76.63 | 66.67 | 15 | Unranked |
| DeepSeek-V4.1-Flash | high | oppi | 73.91 | 67.88–79.94 | 80.84 | 66.98 | 7 | Unranked |
| Flint | default | Bionic | 29.31 | 23.41–35.20 | 49.04 | 9.568 | 8 | Unranked |
| Inkling 2 Mini | max | OpenCode | 48.31 | 41.44–55.18 | 54.02 | 42.59 | 10 | Unranked |
| Qwen4-35B-A3B-FP8 | high | Claude Code | 61.86 | 55.13–68.58 | 63.22 | 60.49 | 18 | Unranked |

[Bird’s indicative position on 12 matched terminal tasks](campaign/twelve/leaderboard.md#position-indicative-de-bird-sur-le-terminal) is reported separately from the official 195-task ranking.

The aggregate first group includes oppi (53.59%), mini-swe-agent (52.47%), OpenCode (52.44%), Bionic (52.36%), Copilot CLI (52.29%) and DeepSeek Harness (51.69%). Scores use equal weight per model, then per effort within each model. Ripple-65B-Preview is deprecated because its results mixed protocol parsers. On Qwen alone, the highest individual benchmark rates are 68.97% for Codex on Terminal-Bench and 60.80% for DeepSeek Harness on DeepSWE. Claude Code reaches the best two-benchmark mean. Claude Code's 44.73% success on all three attempts illustrates how much single-trial reliability matters.

The separate **Overall** index weights relative performance at 70% and inverse relative cost at 30% by default in [scoring.py](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/scoring.py). The highest index is 97.4 for goose across models and 93.08 for mini-swe-agent on Qwen. Index values are points. Resolution is a proportion. Costs reflect the board's routes and metering conditions.

## Practical design comparisons

The board documents the [exact harness settings](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/docs/harness-settings.md). These observations motivate controlled experiments. A cross-sectional ranking cannot establish causation.

| Reference | Observed choice | Controlled Bird experiment |
|---|---|---|
| oppi 1.2.0+oppi.69332e8 | Four tools. Shell responses retain a head and a larger tail with the full output accessible. One context-overflow recovery attempt. | Compare bounded outputs with exact retrieval against head-only truncation. Log missing diagnostics and re-reads. |
| mini-swe-agent 2.4.6 | One shell tool, linear history, no compaction. | Compare tool count and payload overhead on short tasks. |
| OpenCode 2.2.6 | A summary preserves about 15,000 recent tokens. It also recovers on context overflow. | Measure re-reading and duplicate edits after a context cut. |
| OpenHands SDK 1.62.0 | Terminal, file editor, task tracker, native stuck detection and event condensation. | Separate attempted work from evidence of successful verification. |
| DeepSeek Harness 0.2.2-rc.1 | Large outputs trimmed before summarization and recent history retained. | Compare pre-summary pruning with a structured record of outstanding errors. |

A different experiment concerns **model training**. The [Qwen4 Pi adapter](https://huggingface.co/harness-hub/Qwen4-35B-A3B-pi-adapted/blob/a611deb0aa902252cea5898bdbef556713887fed/README.md) and [training report](https://huggingface.co/blog/qwen4-harness-adapters) describe a LoRA trained for several reasoning levels. At high effort, Terminal-Bench 2.1 moves from 67.2 to 68.6 percent, a difference of +1.4 points with a 95% interval from −4.3 to +6.8. Output tokens per solved attempt fall from 14.3k to 12.9k. That study used 86 graded Terminal-Bench tasks and a separate SWE-bench Pro hard-51 suite, with a 100-step limit. Report changes in weights separately from the fixed-weight leaderboard comparison.

## Reproducing the reference protocol

1. Freeze all code, provider routes, model revision, effort, context and output limits, task names, repeats and metrics before comparing verdicts. Keep evaluation tasks out of fitting and feature selection.
2. Follow the [pinned benchmark definitions](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/benchmarks.json). Use the exact full subset of 87 tasks from [Terminal-Bench 2.1](https://github.com/harbor-framework/terminal-bench-2-1/tree/d49e28f1e4ddd13d289e85a5f312a66750951932) and 108 tasks from [DeepSWE 1.1](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea). The Space and both source repositories declare Apache-2.0. Embedded projects and models have their own licensing terms.
3. The [worker](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/worker.py) builds Harbor job configurations with `harbor[hf-sandbox]==0.24.0`, Python 3.12+, pinned Git repository and commit, `path=tasks`, explicit `task_names`, a metering proxy, and one isolated sandbox per attempt. It uses task time limits, three scored attempts per task, no extra external step or cost cap. Terminal-Bench permits network access. DeepSWE now runs offline and grades committed changes in a clean environment. Some early DeepSWE attempts predate this change. The Qwen route uses dedicated HF endpoints, RTX PRO 6000, 1,048,576 context and 393,216 maximum output. Another inference provider may have different model weights, formatting, limits or sampling.
4. The board counts access to hidden tests, reference fixes or another model as failure. Follow [the board rules](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/README.md) and inspect flagged trajectories before reporting an official result. Do not fetch reference agent logs for development.
5. Compute the fraction of passes per task, mean per benchmark, then equal-weight mean across benchmarks. A full single-setting cell targets 585 scored attempts. Across seven settings the target is 4,095. Record failed trials and infrastructure exclusions separately. The board groups ties using paired task differences, resampled within benchmark 2,000 times with seed 20261020 and percentile 95% intervals. To claim superiority, compare against prespecified leaders under matching conditions and report uncertainty, multiple comparisons and all negative results.

### Reference and pilot commands

Run the commands below from `bench/` after freezing the candidate and all scored attempts. They retrieve score data only. The first requires release 0.1.19 to remain live. Both scripts require only the Python standard library. The second requires completed, frozen Bird verdicts in a CSV or TSV file with columns `task,attempt,verdict`. Number attempts consecutively from one, use `pass` or `fail`, and declare all four tasks from the pilot. Each of the 25 reference cells is read separately, checked against the frozen SHA-256 index, and reduced to pass counts. No single compressed archive or individual trajectory is needed.

```bash
python fetch_harness_hub.py current-reference.csv
python -m unittest -v test_compare_hlb
python compare_hlb.py scores.csv --freeze "$BIRD_REVISION" \
  --candidate "$MODEL_PROVIDER_EFFORT_AND_GRADER" \
  --model Qwen/Qwen4-35B-A3B-FP8 --effort high > comparison.json
```

The four tasks are cancel-async-tasks, constraints-scheduling, log-summary-date-ranges and regex-log. They form an exploratory Terminal-Bench subset. A score on these tasks alone carries no official rank, even if it exceeds all reference scores on those four tasks. The scripts do not start a paid evaluation or publish data.

The [upstream Terminal-Bench command](https://github.com/harbor-framework/terminal-bench-2-1/blob/d49e28f1e4ddd13d289e85a5f312a66750951932/README.md) uses five attempts on all 89 tasks. The [upstream DeepSWE command](https://github.com/datacurve-ai/deep-swe/blob/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea/README.md) uses Pier. Running either unmodified would yield a different protocol.

## Publishing a candidate

A standalone, stable release can be hosted on a public HF repository at a revision-pinned HTTPS URL containing the version. Include a digest and an applicable license. The [manifest validator](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community.py) accepts a release archive or binary, or a pinned npm or PyPI package with lock file. Configure the meter as the sole model endpoint, pass the board's task, model and effort, and save native ATIF to `<logs>/trajectory.json`. A community contribution is a separate Space pull request containing `community/<id>/manifest.json`, a local PNG or SVG logo no larger than 100,000 bytes, and any required lock files. See [the example manifest](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/community/pilot-reasonix/manifest.json) and [maintainer feedback](https://huggingface.co/spaces/harness-hub/harness-leaderboard/discussions/54). The submission process is evolving. Publishing the release alone grants no ranking.

The [community light configuration](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/community_light.json), version 2026-12-18b, specifies 87 Terminal-Bench and 50 DeepSWE tasks, one trial each on GLM low, DeepSeek low and Inkling 2 Mini on DeepInfra max, totaling 411. Its estimate of about USD 35 is neither a quote nor a spending limit. The [community portal](https://harness-hub-harness-leaderboard.hf.space/community) requires a merged manifest and bills the chosen namespace. The [promotion logic](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/community_eval.py) requires membership in the top tie group on the same tasks. Its USD 3,000 headroom check for contributor-funded full runs is a billing eligibility condition, not a price. Light results remain private and do not enter the official board.

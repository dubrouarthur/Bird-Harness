![Bird Harness. Run code in isolation. Review every change.](docs/banner.svg)

<!-- bird-progress -->
## Terminal-Bench 2.1 · Six local tasks · #27 → #32

Four repeated tasks with Qwen4-35B-A3B, high effort. 10/12 → 11/12. The cost rose from 0.10283 to 0.21588 USD. Two easier additions yielded 6/6, giving 17/18 overall. Local 70/30 index 93.64 → 84.29. The experimental candidate was held back. No official rank.

[Costs and method](bench/campaign/six_tasks/README.md) · [CSV 32](bench/campaign/six_tasks/trials.csv) · [Selection warnings in pytest, 8/36 → 36/36](bench/campaign/six_tasks/selection/README.md) · [6 → 12 → 195](bench/campaign/doubling.md)

![Six local tasks · Qwen4-35B-A3B](bench/campaign/six_tasks/progress.svg)

### Terminal-Bench 2.1 · paired pilot · #26 → #27

Qwen4-35B-A3B · 4 tasks × 3 attempts per version. 9/12 → 10/12 after correcting the verifier setup. Total cost 0.14005 → 0.10283 USD. No official rank.

[Costs and method](bench/campaign/repetitions.md) · [CSV 26](bench/campaign/three26.csv) · [CSV 27](bench/campaign/three27.csv) · [Long runs](bench/campaign/long-runs.md)

### Verifying the delivered revision · #30 → #31

21/66 → 66/66 on 22 scripts run with pytest, unittest and Node.js. Missed unresolved cases fell from 30 to 0. Both versions accepted all 21 valid outcomes. Test runs fell from 117 to 96. Final revision reads brought total worker calls from 237 to 240. Fixed responses, no inference or new HF spend.

[Protocol, data and limits](bench/campaign/scope/README.md)

![Verifying the delivered revision · 21/66 → 66/66](bench/campaign/scope/scope.svg)

### Completing Git requests · #29 → #30

Bird passed 8/34 → 34/34 scripted checks with real Git and Python. Requested commits went from 4/24 to 24/24. Neither version committed in the eight prohibited cases. Scripted turns rose from 236 to 260. All 66 earlier controls still pass. No new model run or HF spend.

[Cases, CSVs and reproduction](bench/campaign/delivery/README.md)

![Completing Git requests · 8/34 → 34/34](bench/campaign/delivery/delivery.svg)

### Test verdicts · #28 → #29

The same 66 development checks went from 56 to 66 correct decisions. The 18 additions cover eight recorded Jest and Vitest runs and ten constructed examples. No new Qwen score or HF spend.

[Recorded summaries, cases and limits](bench/campaign/guards/runners.md)

![Test verdicts · 8/18 → 18/18](bench/campaign/guards/runners.svg)

### Targeted checks · #27 → #28

Line selection improved from 12/30 to 30/30 and test verdicts from 9/18 to 18/18. These synthetic cases reproduce two known bugs. No new model run or HF spend.

[Method, raw data and limits](bench/campaign/guards/README.md)

![Targeted checks · 21/48 → 48/48](bench/campaign/guards/comparison.svg)

### Local results · Qwen4-35B-A3B · #22

![Fixed panels · Code #20 8/18 · Office #22 14/24](bench/campaign/progress.svg)

Code #21 covers 34/195 tasks. A dash means no comparable score. The chart keeps the same 18 terminal tasks and 8 Office briefs across rounds. One run per coding task, three per Office brief. No official Harness Hub rank. The two baselines come from separate experiments.

[Trials, cost and changes](bench/campaign/README.md) · [Code CSV](bench/campaign/round21.csv) · [Office](bench/campaign/../quality/round22/README.md)

[Document grading audit](bench/campaign/../quality/audit/README.md)

[Round 26 · numbered edit feedback](bench/campaign/edits/README.md)
<!-- /bird-progress -->

**[Français](docs/fr.md) · [Terminal & VS Code](docs/terminal.md) · [Pilot results](bench/pilot.md) · [Evaluation protocol](bench/README.md)**

**Bird Harness** is a command-line coding agent. Give it a task and selected files. It works on copies in a disposable Docker container, runs checks and exports the result to a new folder. You decide which changes to bring back to your project.

A failed test stays on Bird’s list of things to verify, even after the conversation is shortened. A successful `pwd` cannot clear that failure. After an edit, Bird can tell which checks belong to an older version.

## Get started

Install with [uv](https://docs.astral.sh/uv/) and Git. Bird requires Python 3.11 or newer. Use Linux, macOS or WSL for file attachments and comparisons.

```bash
uv tool install git+https://github.com/dubrouarthur/Bird-Harness.git@v0.1.2
bird --version
```

| What you want to do | Command | What it uses |
|---|---|---|
| Check your setup | `bird doctor --json` | Local settings and Docker |
| Give the agent a task | `bird start` | Docker and a model provider |
| Review the result | `bird diff bird-output-example` | Local files |
| Inspect changed lines | `bird diff bird-output-example --patch` | Local files and Git |
| Check an Office file | `bird check sales.xlsx --sheet Sales --charts 1` | Local files |

### Try a review without a model key

This Bash example creates a temporary folder with a source file and a sample export. It works without Docker or a Git repository.

```bash
(
  workdir=$(mktemp -d) && cd "$workdir" || exit 2
  mkdir bird-output-example
  printf '%s\n' 'print("hello")' > hello.py
  printf '%s\n' 'print("hello, world")' > bird-output-example/hello.py
  bird diff bird-output-example --patch
)
```

Bird reports one modified file and returns `1`. Exit `0` means identical files and `2` means the comparison failed. Bird checks only exported paths. It leaves the working files and Git index untouched.

### Ask Bird to write and test code

Enable Linux containers in Docker. In Bash, enter a Hugging Face token with Inference Providers access at the hidden prompt. Skip the prompt if `HF_TOKEN` is already set.

```bash
docker pull python:3.12-slim
read -rsp 'Hugging Face token > ' HF_TOKEN && export HF_TOKEN
printf '\n'
bird doctor
```

**Inference can incur charges.** The default route is `Qwen/Qwen4-35B-A3B:pearl-research`. The host sends your task, attached names and tool results to the provider. Those results may contain file contents. Review anything you share.

```bash
bird start "Build a CSV validator using Python's standard library. Test quoted commas and missing headers with unittest. Run the tests and report the results."
```

Run `bird start` with no task for an interactive prompt. For an existing project, run the next command from its root and substitute files you have reviewed.

```bash
bird start --attach src/parser.py --attach tests/test_parser.py \
  "Reproduce the failing test, fix the parser, add a regression case and rerun the suite."
```

`bird start` mounts no host project directory. It copies at most **16 UTF-8 files and 512 KiB total**. The worker has no external network. Bird exports up to **128 regular files and 8 MiB total** to a new `bird-output-*` folder. Use the actual folder name with `bird diff`. Review generated code before running it.

[Choose a model, use a task file, review changes in VS Code or diagnose a failed run →](docs/terminal.md)

## What counts as a verified result?

Consider a parser fix in the directory `src`. Each row describes a possible observation during one run.

| Action | What Bird can conclude |
|---|---|
| `python -m unittest` fails | That command in `src` still needs attention. |
| `pwd` succeeds | The directory is known. The test failure remains open. |
| The parser changes | Earlier results describe an older workspace revision. |
| The same suite succeeds on the current revision | Bird can retire that failure. |

The [check tracker](birds/canvas/work_evidence.py) keeps up to 12 recognized checks outside the transcript. The [control loop](birds/canvas/work.py) can ask for fresh evidence or rerun a narrow set of literal checks after an edit. A Python traceback or an unhandled Node.js exception can prompt a review even when the shell reports success. These diagnostics alone cannot authorize a replay.

The [provider adapter](birds/standalone.py) checks a native tool batch before execution. If its final call is truncated, the first call is withheld too. The model can then try a smaller request. This protection applies to malformed proposals. An error during execution can still leave earlier actions in place.

## Check the saved document

```bash
bird check report.xlsx --sheet Summary --sheet Data --charts 2
bird check pitch.pptx
bird check brief.docx
```

The local checker opens the saved file and prints JSON. It can detect missing content, worksheets and native chart series. It cannot certify layout, calculations or business accuracy. Files stay local. The [Office guide](docs/terminal.md#check-an-office-file) explains the limits and return codes.

## Qwen4 35B · code and documents

[![Nine Terminal-Bench tasks, three attempts each. Bird passed 10 out of 27.](bench/qwen.svg)](bench/qwen.md)

**10/27 code trials passed.** Bird solved two tasks on every attempt. The three top Qwen macro references passed 14, 16 and 18 of these 27 trials. Bird used a different sandbox. These pilot results cover a development snapshot before the final file and paging checks.

[Read the comparison, limits and cost table](bench/qwen.md) · [Test Office files and score three attempts per task](bench/documents/README.md)

## Pilot results

Bird passed **one of four Terminal-Bench 2.1 tasks on each of three models**. That is three passes in twelve attempts. The controls had three attempts per task, Bird had one, and the execution environments differed. Bird has no official rank in Harness Leaderboard 0.1.19.

[![Four-task pilot. Bird passed 1/4 with Qwen4 35B A3B, 1/4 with GLM-5.3-Flash and 1/4 with Inkling 2 Mini. Open the full table and caveats.](bench/pilot.svg)](bench/pilot.md)

[Results and costs](bench/pilot.md) · [Public reference scores](bench/ranking.md) · [Comparison protocol](bench/README.md) · [Prior work and method](docs/prior-art.md)

## Reproduce the checks

From a source checkout, run the tests and compare the loop’s decisions with selected checks disabled. Use a fresh output directory for each comparison. The commands below require no model inference.

```bash
uv run --extra test python -m pytest -q tests
python -B -m unittest discover -s bench -p 'test_*.py'
python -B -m unittest discover -s bench/community -p 'test_*.py'
uv run python bench/ablation.py --out local-decisions
```

The [community recipe](bench/community/README.md) covers the separate evaluation adapter. The `--isolated` flag assumes an existing disposable sandbox and a dummy metering key. It creates no OS isolation.

[Apache License 2.0](LICENSE)

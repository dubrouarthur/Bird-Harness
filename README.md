# Bird Harness

A coding loop that remembers which checks still need to pass. Bird records a test command, its working directory and the revision it checked. After an edit it can ask for a fresh result, or rerun a narrow set of literal commands in the same sandbox. An unrelated successful command cannot clear a tracked failure.

This is a release candidate. No official Harness Leaderboard score is claimed.

## Run a first task

Use Python 3.11 or newer and Docker with Linux containers. In a checkout of this repository, install Bird as a command with [uv](https://docs.astral.sh/uv/).

```bash
uv tool install .
docker pull python:3.12-slim
read -rsp 'Hugging Face token: ' HF_TOKEN && export HF_TOKEN
printf '\n'
bird doctor
bird start "Create a CSV validator, add unittest tests, and run them."
```

The interactive launcher is `bird start`. It uses Qwen4-35B-A3B through Hugging Face by default. Inference is billable. Select a different model with `--model`. No provider request is made by `bird doctor`.

Bird starts with an **empty**, temporary container and writes results to a new `bird-output-*` directory. Keep secrets out of requests and generated files. Tools see the sandbox. Model providers receive the prompt and tool observations. Review exported code before running it.

[IDE terminal setup, Docker limits and prepared workspaces](docs/terminal.md)

## Check a document locally

```bash
bird-check report.xlsx --sheet Summary --charts 2
bird-check pitch.pptx
bird-check brief.docx
```

The local checker opens the saved Office file. It looks for visible content and, for Excel, required sheets and chart series. It cannot certify numerical accuracy, layout, or the document's business meaning.

## How completion works

1. A four-tool adapter supports shell execution, reading, writing and exact edits in an isolated project.
2. The controller checks tool arguments and keeps failed results in a bounded table outside the conversation. A stale pass calls for new evidence. A failed or truncated call must not silently count as successful.
3. Before finishing, the agent can inspect the saved output and check a constraint. Completion still depends on the available time, steps and recognized commands.

The standalone package shares its decision loop and document checks with the application source. Transport, identity, persistence, the tool catalog and sandbox provisioning differ. No running Bird account is required.

## Audit

```bash
uv run --extra test python -m pytest -q tests
python -B -m unittest discover -s bench -p test_compare_hlb.py
python -B -m unittest discover -s bench/community -p test_build_manifest.py
uv run python bench/ablation.py --out local-decisions
```

[Benchmark and evaluation protocol](bench/README.md) · [Prior art](docs/prior-art.md) · [Community recipe](bench/community/README.md)

Use the direct `--isolated` adapter only inside an externally provisioned disposable evaluation worker using a metering proxy with a dummy key. It has no internal OS sandbox. The default launcher provisions a Docker worker separately from the model client. Avoid mounting any sensitive directory or forwarding credentials into workers.

Apache License 2.0

## Failure recovery

Bird treats a native call batch as one proposal. If a call is incomplete or ambiguous, the batch is discarded before any of its tools run. A provider refusal tied to a context limit can shorten the next reply while retaining completed edits. A Python traceback can trigger one request to verify the result even when a later shell command returned zero. This cue is advisory. It never grants automatic replay of a script. When the metered evaluator requests a trajectory, Bird records the last completed action before proceeding.

Version 0.1.1 also detects unhandled Node.js failures in direct script runs when the full stack and runtime footer are present. A subsequent successful command can otherwise mask the failure. Bird asks for a review once and never uses the diagnostic to replay code.

# Bird H165 · Mini reproduction

This standalone experiment ports the **controller** from [mini-swe-agent v2.4.6](https://github.com/SWE-agent/mini-swe-agent/tree/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/agents) under its MIT license. The notice is in `bird_mini165.py`. No H164 code, review callback, history reducer, timeout hint or Bird prompt is active.

The native command starts the original InteractiveAgent. The paired command adds `--agent-class bird_mini165.BirdAgent`. The latter runs the ported loop and interactive layer. Both use the same pinned upstream CLI, mini.yaml, LiteLLM adapter, parser, observation templates, local environment and executable image. This is a parity baseline, not a fully independent reimplementation of the dependency stack. The module is only installed inside the temporary benchmark worker. It is not a production shell.

## Offline differential check

Use an isolated disposable Linux worker with Python 3.12 and no secrets. Install `mini-swe-agent==2.4.6` and `litellm==1.103.5` before isolating the worker. From the repository root run `python -IB bench/mini165/check.py`. The script starts two fresh CLI processes per case. Only synthetic requests and fixed local commands are used. It checks which controller actually ran, all JSON request fields, final events, termination, submission and model accounting. It excludes local per-event bookkeeping from the event comparison. It is not an autonomous score.

## DeepSWE 1.1 comparison

Freeze the eleven first-attempt DeepSWE slots in the existing random20 panel, in order 15, 14, 7, 9, 10, 17, 19, 12, 4, 18, 3. Use a fresh loopback-only worker and a separate verifier for each task. Use the same Qwen4 35B-A3B Pearl Research route, high effort, meter, task instructions, package lock, task deadlines and verifier as the native peer. The CLI has no output cap. The common relay fills the model allowance of 393,216. The verifier alone assigns the reward. A missing verdict stays missing and any mismatch in test counts invalidates the pair. Report solves, calls, output tokens and inference costs only on the intersection. No claim of an official rank or improvement follows from a single trial.

No candidate changes until the control has been measured.

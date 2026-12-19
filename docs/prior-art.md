# Prior art for Bird’s coding loop

The [Harness Leaderboard](https://huggingface.co/spaces/harness-hub/harness-leaderboard) v0.1.19 used Qwen4-35B-A3B-FP8 at high reasoning effort. Claude Code recorded the highest two-benchmark mean (61.86%). Eighteen harnesses shared the top statistical group. Codex led Terminal-Bench 2.1 (68.97%), while mini-swe-agent led the separate performance–cost index (93.08 points). These are different objectives. Bird has no rank in this release. The source observations below concern the exact upstream tags named by the leaderboard. Scores alone cannot identify the contribution of any one mechanism.

| Verified source | Established technique | Experiment for Bird |
|---|---|---|
| [mini-swe-agent v2.4.6, observation and error templates](https://github.com/SWE-agent/mini-swe-agent/blob/a83fcae82d2a08f0ee0c688f9d137b3566c097f8/src/minisweagent/config/mini.yaml#L111-L138) | Long command results retain the exit status, first and last 5,000 characters, and omitted length. The error prompt distinguishes a truncated generation from a malformed call. | Compare equal-sized head-and-tail excerpts against excerpts that also retain a diagnostic from the omitted middle. Measure repeated commands and repair success after the first failure. |
| [OpenCode v2.2.6, session compaction](https://github.com/anomalyco/opencode/blob/dc2ffcf8bf26f9e669b6aa22b95f50e12be15e06/packages/core/src/session/compaction.ts#L1007-L1029) | A message ID marks the recent transcript to retain verbatim. The summarizer receives only the earlier portion. | Keep complete tool-call and result pairs at the cutoff. Evaluate whether the next action after compaction repeats a completed edit or targets the outstanding failure. |
| [Codex rust-v0.162.1, compacted history](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/compact.rs#L686-L748) | A token budget prioritizes recent user messages. Truncation marks retained source metadata as incomplete. | Preserve explicit acceptance criteria and mark stale verification results after a file changes. Count unsupported completion claims and missed constraints. |

## Separating a contribution from a feature list

Bounded output, selective history retention and source metadata already have public precedents. A testable extension would bind each acceptance criterion to an observed check, the file revision checked and the result. A later edit to an input would invalidate its check, including across compaction. Evaluate this mechanism with and without revision tracking on the same model, provider, effort, budget, tasks and seeds. Report resolution, stale claims, repetitions and cost. An improvement under those controls would support a claim about the harness. A claim about adapting model weights requires a separate controlled training comparison.

## Reading the nine-task replay

* [OpenHands v1.62.0, finish hooks](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/impl/local_conversation.py#L2189-L2217) allows a hook to send a failed condition back to the agent. Its [loop detector](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-sdk/openhands/sdk/conversation/stuck_detector.py#L343-L383) also detects alternating cycles. Bird should measure repeated observations on unchanged inputs separately from tests rerun on a new revision.
* [OpenHands file editor](https://github.com/OpenHands/software-agent-sdk/blob/504a88cab0fb48ee5226238ad7b8f1d865fa84a8/openhands-tools/openhands/tools/file_editor/editor.py#L499-L528) safeguards file replacement and line endings. On a CRLF file, Bird 0.1.2 compared raw bytes with normalized text and could reject a legitimate edit.
* [Codex terminal sessions](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/unified_exec/process_manager.rs#L878-L910) provide a way to follow a running check. A new process should not be required for every progress update.
* [DeepSeek Harness v0.2.2-rc.1](https://github.com/deepseek-ai/deepseek-harness/blob/66491b05e3f05ad35bcdd4f6cd7ed26041d9e3db/packages/llm/llm/src/retry-policy.ts#L12-L46) treats empty provider responses as retryable. An empty response after consuming the output allowance needs a distinct recovery decision. The earlier edit may already exist.

These are capabilities observed in source. Their activation during a specific trial is unconfirmed. See the [per-attempt counts](../bench/qwen-actions.csv). The nine tasks are now development tasks. A future generalization claim needs an untouched test set.

## Evidence from the expanded panel

The [20-task panel](../bench/campaign/README.md) suggests three priorities for the next controlled experiment.

1. Four of ten Terminal-Bench misses ended with empty output. Apply the DeepSeek retry distinction to a checkpoint containing the last completed edit and the failing check. Compare a bounded retry with a change of strategy after repeated failure. Count duplicate actions and model calls.
2. Following the OpenHands finish-hook pattern, challenge a proposed completion with an independent test of the requested behavior on a fresh checkout. Bird's [Git checks](../bench/campaign/git/README.md) caught two more branch errors but still accepted two commits with incorrect content.
3. Use the context selection ideas from Codex, OpenCode and mini-swe-agent to preserve a failing assertion, its input revision and the most recent user constraints. Test whether Bird invalidates stale successes across compaction, including after changing a workbook or a slide.

These are prospective comparisons. The public aggregates establish where to investigate, without attributing another agent's score to a particular feature.

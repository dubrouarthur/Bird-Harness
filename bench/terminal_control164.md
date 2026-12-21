# Bird H164 and mini-swe-agent 2.4.6

H163 used the Bird system and task instructions on DeepSWE. H162 used the public mini template with a different model. Comparing those runs cannot isolate the controller.

## Two arms, one Bird entry point

Use `birds.harness.terminal_agent.solve` with `profile="mini-2.4.6"` and `sandbox_platform` set to the Linux worker’s system, release, version and machine. Pass a plain dictionary with those four keys. The profile includes the Linux task text, Bash schema and termination marker from the pinned mini release. It does not import mini. The normal Bird profile remains available and is still the default. Do not mix it into a matched run.

- Set `timeout_guidance=False` for the control. Set it to `True` for the intervention. A reminder follows repeated timeouts on the same command or a cluster of three recent timeouts. Neither arm reruns commands automatically.
- Use the same sandbox, permissions, environment variables, model, route, sampling, output limit and history policy across arms. Execute each task on its own clean checkout. Measure output including any provider reasoning tokens. Record completion truncation separately from command timeouts.
- Only a trusted host can supply a timeout flag. Bird preserves IDs of skipped actions, does not treat an interrupted action as completed evidence and does not infer a benchmark result from a submission.
- Keep host review callbacks identical across arms. A comparison to the native mini executable must disclose extra host checks, transport differences, execution budgets and clipping policies.

## Offline checks

Run in a clean disposable Linux environment with the repository's test dependencies and `mini-swe-agent==2.4.6 litellm==1.103.5`. The mini CLI only receives fixed synthetic commands from a server on loopback. No provider key is needed.

```sh
python -IB bench/terminal_contract.py
python -IB bench/terminal_native164.py
python -m pytest -q tests/test_terminal_control164.py tests/test_terminal_chat164.py
```

The first check compares serialized requests on scripted turns at a shared adapter. The second runs mini's actual CLI and LiteLLM against a local fixture. It checks full JSON requests including absent, null and empty content, continuation, missing actions, one output cut and a nonzero shell exit. It compares field values, not the order of JSON keys. The third injects timeouts, revision changes, skipped commands and small context windows. None is a DeepSWE score.

## Provider-facing loop

Use `birds.harness.terminal_chat.solve_matched` for Bird. The same host can project the native CLI's request with `route.project(request, alias=cli_model)` before sending it. The two requests use the same configured route. The example below deliberately leaves network access, billing and sandbox execution to the existing host.

```python
from birds.harness.terminal_chat import ChatRoute, solve_matched

route = ChatRoute(model_id)
run = solve_matched(task, route=route, send=metered_send, execute=sandbox_execute,
                    sandbox_platform=worker_identity, seconds=task_seconds, max_steps=step_budget,
                    window_chars=history_window, timeout_guidance=False)
```

The previous H163 host set a 32,768-token per-response limit and the comparator relay used a fallback of 393,216. Neither value is a default in this adapter. The default request omits both output-limit fields. The provider still governs its context and generation limits. An explicit host override has to agree across arms. A different limit from a client fails before dispatch. Check this at the final network boundary. A historical relay that rewrites the request invalidates the comparison. A run without an output limit override must be reported separately from a leaderboard with fixed generation settings.

The callable `metered_send(body, seconds_left)` must enforce remaining time and spend, submit the supplied request unchanged, settle its cost and return the full chat response including usage. The host must also enforce the allowed model, the sandbox network policy and tool permissions. The same usage collector can run in the native comparator before any usage details are dropped. The harness stores numerical counts in non-overlapping groups of 20 calls. A block with missing detail is not evidence that the corresponding tokens were zero.

An early model stop is different from a command timeout. The matched recovery prompt follows mini for an empty batch with finish reason `tool_calls`. Only explicit length signals increment the cut counter. Bird preserves strict validation, refuses to run partial batches, keeps its host deadlines, stops sibling commands after an interruption, sanitizes output and requires an exact completion marker. The replay does not test remote model sampling, OS differences, very large outputs or long histories.

## Which limit applies

On the [Qwen4 35B-A3B route](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/models.json#L2211-L2254), the official HF endpoint uses high effort, a 1,048,576-token context and a longest reply of 393,216 tokens. [mini and OpenHands](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/docs/harness-settings.md#L109-L132) leave the native limit unset for this route. The [meter](https://huggingface.co/spaces/harness-hub/harness-leaderboard/blob/b440a1d965b6a02f991521321de96a6c56d5c76d/hlb/data/meter.py#L370-L394) fills it from model settings. An HF Inference Providers route with a similar model name is a separate diagnostic and cannot establish a leaderboard rank.

In the experimental standalone client, ordinary requests omit the output allowance by default. Previously the client sent 8,192 tokens per reply and applied a separate 120,000-token session ceiling. The history planner still reserves space for the next answer. Explicit CLI allowances, internal compression summaries and a smaller retry following a confirmed context refusal are separate. Local deadlines and command permissions are unchanged.

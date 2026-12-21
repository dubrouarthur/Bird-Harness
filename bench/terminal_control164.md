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
python -m pytest -q tests/test_terminal_control164.py
```

The first check compares serialized requests on scripted turns at a shared adapter. The second runs mini's actual CLI and LiteLLM against a local fixture. It checks the CLI's extra empty refusal field before removing that placeholder, then compares messages, tools and effort to Bird's public entry point. This does not establish equivalence of a remote provider or of autonomous trajectories. The third check injects timeouts, revision changes, skipped commands and small context windows. None is a DeepSWE score.

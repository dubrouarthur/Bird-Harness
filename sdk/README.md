# Bird SDK · OpenHands source branch

**Experimental.** Build a complete checkout of [OpenHands Software Agent SDK 1.62.0](https://github.com/OpenHands/software-agent-sdk/tree/504a88cab0fb48ee5226238ad7b8f1d865fa84a8) with Bird's replacement turn controller. The existing Bird CLI and AskBird remain on their released engines. This branch is a source distribution built from an upstream Git submodule plus reviewable replacement files. GitHub does not mark it as a new fork repository.

## What runs

The worker imports the modified `openhands.sdk.Agent` from the derived checkout. It never imports the previous Bird loop or mini-swe-agent. Both sync and async calls now use the same decisions for pending actions, input preparation, context recovery, response handling and action accounting. Security analysis, user confirmation, cancellation, secret masking, context condensation, tool schemas, workspace and terminal implementations remain from the pinned SDK.

| Case | Expected behavior |
| --- | --- |
| A tool follows a valid finish call | Stop before recording the trailing action. Resolve already-persisted trailing calls in a recovered batch with errors, without executing them. |
| Duplicate or blank tool IDs | Reject that response before starting any command. Ask for unique IDs. |
| A result is absent, duplicated or attached to the wrong action | Emit a matched error. No silent retry of a possible write. |
| A command fails or times out in the same response as a finish request | Return the observation for review. A failed operation alone cannot end the run through that finish request. |
| The provider rejects malformed history | Rebuild the event view before requesting condensation when supported. Preserve diagnostics if the error cannot be recovered. |

[Turn and batch handling](overlay/openhands-sdk/openhands/sdk/agent/agent.py) · [Response dispatch](overlay/openhands-sdk/openhands/sdk/agent/response_dispatch.py) · [Action accounting](overlay/openhands-sdk/openhands/sdk/agent/action_ledger.py) · [Regression tests](overlay/tests/sdk/agent/test_bird_turn.py).

## Reproduce in a disposable Linux worker

Use Python 3.12, Git, Bash and uv. Start without credentials. From the Bird-Harness root run

```sh
git submodule update --init --depth 1 -- sdk/upstream
python3 sdk/materialize.py sdk/checkout
git -C sdk/checkout diff --cached --stat
(cd sdk/checkout && python3 -m uv sync --frozen --dev --python 3.12)
sh sdk/check.sh
```

The builder also works without the submodule by fetching the same Git commit directly. It refuses to overwrite an existing destination, checks the upstream license and [replacement hashes](manifest.json), and leaves the changes staged on a local `bird-sdk` branch. Keep the upstream license when redistributing. See [MIT notice](LICENSE.OpenHands).

## Evidence and limits

On Python 3.12 the targeted suite in [check.sh](check.sh) passed **2,390 tests**, with 6 deselected. This includes 22 Bird regression cases. The synthetic [terminal exercise](smoke.py) uses a loopback HTTP server, four scripted replies and five tool actions. A real Bash command fails, the worker continues, writes and reads back a temporary file, and a command after finish never creates its marker. It uses the SDK subprocess terminal because tmux was absent. The worker, builder and changed engine modules passed Pyright and Ruff checks. The test selection excludes live ACP, live Docker and stress tests. This is a targeted suite, not a complete certification of the upstream monorepo.

The [worker API](worker.py) requires a host-supplied confirmation policy and runs **inside an already isolated workspace**. The parent must enforce network policy, filesystem isolation, deadlines, cancellation and credential separation. The relay helper accepts a numeric loopback URL. The self-test's scripted approval policy belongs only to its fixed, disposable test. Browser tools are disabled for the coding profile. The optional action ledger exports event order, coarse tool category, repeated action indices and outcomes. Never publish raw SDK logs or persistence files. The ledger does not establish semantic correctness, guarantee exactly-once execution across crashes, or assign benchmark credit.

No Qwen score or production promotion is attached to these checks. For an autonomous evaluation, freeze the revision and route, keep the same first-attempt panel (11 DeepSWE 1.1 tasks offline with loopback, 9 Terminal-Bench 2.1 tasks online), and require independent verdicts. Compare only verified common tasks, keeping calls, tokens, inference cost and runtime separate. Missing results stay missing. A rollout also requires AskBird integration, permission, resume and deployment checks.

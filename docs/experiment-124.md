# H124 · Check the scope before trusting a test

Experimental candidate on H123. H117 remains stable. No model result is claimed here.

## What changed

- **Go selection.** H123 could accept the first package in a request for two. H124 requires an unambiguous end to the selection, declines conflicting locations or suites and withholds the host signal if implicit Go flags may change what ran. The worker does not read user settings. Even a benign configuration file can suppress this extra confirmation. The checker recognizes a narrow set of commands and cannot establish every intent expressed in prose.
- **Test design.** For a directly observed increase in passing tests, ask once which assertion distinguishes the new behavior and which neighboring input must stay unchanged. Suppress this question when coverage was already raised. More tests alone cannot establish correctness.
- **Delivery.** After four distinct unresolved checks from the same runner on the current files, a filtered observation can trigger one Git status probe. If Git confirms uncommitted changes, ask to review the saved diff, use the requested selection directly where permitted and page the result. No test is retired and no command, commit or retry is authorized by the prompt.
- **Terminal context.** Use the existing index for groups of cleared reads on the external non-Git path. Keep the actual receipts and recent observations. Announce the existing idle pause when it triggers instead of changing the tool menu. No new limit, no change to dispatch permissions.

## Local validation

The full suite passed 3,516 tests with four skips. In a separate scripted matrix with real Go 1.26.12 processes and simulated Git receipts and model, H123 accepted eight of eleven incomplete requests. H124 accepted zero of eleven, retaining the positive control. Cases included a second package, nested module and implicit test selection. The fixture is a regression test built from the reported problem.

On a separate script with 36 file reads and a client programmed to follow the notice, the same 46 actions took 48 requests instead of 52. This is a response to a scripted signal. An agent ignoring the notice can still get stuck. On a threshold fixture three implementations had five green tests, although only one both changed the target and preserved the neighboring case. The new question can request this distinction, but it does not infer a verdict.

```sh
python -m pytest -q tests/test_go_scope124.py tests/test_go_config124.py tests/test_test_progress124.py tests/test_terminal_index124.py tests/test_terminal_notice124.py
```

## Model evaluation

Freeze the first attempts for the same 11 DeepSWE 1.1 and nine Terminal-Bench 2.1 tasks, Qwen4-35B-A3B on Pearl Research at high effort. Keep DeepSWE offline except for loopback and Terminal-Bench online. Collect independent grades, activations, calls and inference spend. Do not mix targeted repetitions with first attempts. Exclude infrastructure incidents without a verdict. Compare H117 and H124 on the same graded tasks before deciding on a release. This is a multi-change experiment, not an attribution study or an official submission.

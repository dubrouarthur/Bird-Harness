# Bird Harness 0.1.9

This release brings H117's recovery and test diagnostics to the standalone runner. It also fixes a difference between the development worker and the isolated command used for community evaluations.

## What changes during a task

- **Recover after a rejected batch.** On an eligible Git task, if a model requests a read and a shell command together, Bird rejects the entire batch. It offers one fresh read on the next turn, then restores the authorized tools. The discarded commands never run. In the isolated evaluation path, the starting revision must match the requested base. Recovery grants no new commit permissions.
- **Find a hidden error.** Bird can now point directly to a saved diagnostic even when a test log contains terminal colors or multibyte text. Opening that page does not run the test again.
- **Check the behavior that changed.** When a passing suite already passed before the edit, Bird can ask for a boundary case. If the suite discovers fewer tests, Bird can flag the drop. A filtered or incomplete report cannot establish that the full suite passed.
- **Preserve evaluation traces.** The community recipe stages ATIF checkpoints in a private folder and publishes the latest complete checkpoint at Harbor’s expected location during cleanup. The parent log directory retains its original permissions. A full worker shutdown before cleanup can leave the trace in the private folder.

## Check the installation

Run `bird --version` and `bird demo` to check the installed version and exercise the offline code and spreadsheet examples. The demo needs no provider credential.

The [experimental results](../README.md#deepswe-11--experimental-results) use the specific revisions listed in each row. Changes to the isolated recovery path in 0.1.9 require a separate evaluation. A local smoke test checks integration and does not establish a leaderboard score.

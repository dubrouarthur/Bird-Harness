# H121 · Recovery without repeating work

Experimental branch from H120. No official score. These are local controller tests with scripted model responses. The public trajectories informed the tests. No benchmark solutions or evaluator instructions are included.

| Failure | Change | Local check |
|---|---|---|
| A batch of independent file reads stopped just before a valid sibling | Finish only an already admitted, clean, read-only group within the available budget. Never prefetch beyond it. | Six order and Git-mode variants now return the valid observation, up from four. All 18 cases pass. |
| Two malformed proposals after a confirmed save could end a task without inspecting that save | Permit one restricted path-only read on the eligible non-Git route. Rejected arguments remain discarded. | 14 tests covering saved and unsaved state, limits and denied operations. |
| Three successive length stops became a successful answer | Preserve the returned fragment, report incomplete status and exit unsuccessfully. Two continuations still work. | Six tests across two provider finish labels. |
| Useful failures in the middle of long, filtered logs were hard to locate | On nonzero exit, suggest a page for four additional diagnostic prefixes only when no stronger marker is available. | 13 tests. An exploratory panel of eight central markers improved from four to eight using the suggested page. The preview itself still contains three. |

The full suite reported 3,283 passes and four skips. The 51 new tests also passed independently. The log panel helped design the change. It is not a held-out benchmark. No task verifier, time limit, inference model or network policy was changed. Repeat the same task draw with an independent grader before considering a rollout. Check false stops, test coverage, preservation of existing behavior, elapsed time and spend separately.

```sh
python -m pytest -q tests/test_checkpoint121.py tests/test_read_batch_stop.py tests/test_diagnostic121.py tests/test_final_text121.py
```

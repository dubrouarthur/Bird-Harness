# H122 · Check the difference before editing

This branch is an isolated change on H121. It does not include the separate interrupted-append experiment.

In 82 mixed-verdict harness and task groups, an early test marker appeared in 17.07% of successful attempts and 9.76% of unsuccessful ones, using equal weights per group. These are exploratory observations. The change below tests whether acting earlier helps Bird discover missed requirements. It cannot infer correctness from the presence of a test.

On a supervised Git task, after fresh native reads of both implementation and tests on the initial revision, Bird can ask once for the smallest example that distinguishes the requested behavior from today's, plus a nearby case that should remain unchanged. No tool runs automatically. The hint is transient, never grants permission and does not displace recovery messages. Only an activation count is reported. File names and execution restrictions are heuristics. Neither proves which behavior has been covered.

A scripted model with real Git initialization and real reads exercises this in 25 cases. The hint appears in four intended cases on H122 and none on H121. All 21 negative controls stay quiet. Commands and edits in the fixture are simulated. The H122 suite passed 3,308 tests with four skips. No new benchmark grade is claimed.

For evaluation, keep provider and verifier fixed and compare both variants on identical tasks. Count activations, complete solutions, new and existing checks, calls and usage. Include trials where the hint never activated. Compare again on untouched tasks before promotion.

```sh
python -m pytest -q tests/test_pre_edit122.py
```

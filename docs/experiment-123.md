# H123 · Separate an execution result from what the model can see

Experimental branch based on H122. H117 remains the release. There is no model score for H123.

## Go checks

The standalone host was masking verbose Go output before the evidence parser saw it. With a scripted model, a real local Go module and an unchanged checkout, one filtered run followed by the same direct verbose suite left one pending check on H122. On H123 the direct run confirms that scope and clears the pending display check. The name stays masked. In a separate stress case with 34 different tail lengths followed by one direct run of the same suite, pending checks fell from 34 to zero. This deliberately repeated selection is a controller test. It does not reconstruct a benchmark failure.

The host recognizes only a bounded, foreground, successful direct result and binds a one-use observation to the live receipt and the exact sanitized output. The selection must match the request. With no explicit Go command it requires the recursive suite from the root. A focused test, a pipeline, a different revision or a printed success marker cannot grant that signal. A local pass cannot establish acceptance by an external verifier or replace a missing commit. No new replay rights are granted. A separate advisory covers simple filtered runs and potential coverage-report changes.

## Repeated reads

When every provider response explicitly reports zero cached tokens, adjacent equivalent complete reads with different end bounds can share one copy in the outgoing prompt. Original receipts are preserved. Missing usage disables this experiment. In one scripted seven-request replay of a 120-line file, the input count fell from 35,635 to 22,915 tokens. The H120 evaluation path does not forward these cache counts. Do not extrapolate this result to its bill.

## Validation

The local suite passed 3,420 tests with four skips. Run the focused cases with

```sh
python -m pytest -q tests/test_go_host_summary.py tests/test_go_notices123.py tests/test_equal_reads123.py
```

Evaluate each mechanism separately with identical model, tasks, network rules and verifier. Check complete task success, regressions, calls and usage. Include trials where these conditions never fired.

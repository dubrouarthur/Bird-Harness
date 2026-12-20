# H120 · Which test actually failed?

This experimental branch starts from H119. It changes neither the task verifier nor the inference model. It has no official rank.

In a controlled reproduction, three Go tests failed with the same package footer. H119 counted them as repetitions 1, 2 and 3. H120 uses case-sensitive test identities from the sanitized stream, including hidden pages of bounded logs. The retry counts are 1, 1 and 1. Two further failures of the first case still count as 2 and 3. Neither raw test names nor hidden output are added to the receipt. An abridged preview cannot certify the suite from its footer.

A separate problem affected a passing focused test. The secret filter masks the Go PASS line. The host now checks an exact, uncached four-line result before filtering. The model still sees the redacted output. A one-use hint invites the agent to test the requested behavior and an adjacent case. It does not certify the suite, erase unresolved failures or authorize a rerun.

The local suite passed 3,232 tests with four skips. A separate scripted session using Go 1.27.5 gave no behavioral reminder on H119 and one on H120. Neither session certified the full suite. This is a mechanism test. The effect on task resolution, model calls and cost requires independently graded trials.

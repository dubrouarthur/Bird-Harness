# Verifying a Git delivery

Run `python -B git_delivery.py` in an isolated environment with Git and Bird Harness installed. This is a scripted controller test against 17 new, local repositories. The original [receipt](report.json) matched 13/17 cases. The [revised receipt](after.json) matches 15/17. It now catches both the use of a pre-existing branch and movement of the starting branch before a new branch is created.

The script returns 1 for the two remaining false acceptances. A commit containing an unrelated file and one containing wrong text can both be clean, attached, and different from the starting revision. Functional oracles must test the contents. A Git receipt alone cannot establish task success. This separate diagnostic uses no model calls.

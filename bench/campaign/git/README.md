# Verifying a Git delivery

Run `python -B git_delivery.py` in an isolated environment with Git and Bird Harness installed. This is a scripted controller test against 17 new, local repositories. The original [receipt](report.json) matched 13/17 cases. The [revised receipt](after.json) matches 15/17. It now catches both the use of a pre-existing branch and movement of the starting branch before a new branch is created.

The script returns 1 for the two remaining false acceptances. A commit containing an unrelated file and one containing wrong text can both be clean, attached, and different from the starting revision. Functional oracles must test the contents. A Git receipt alone cannot establish task success. This separate diagnostic uses no model calls.

## Checking the committed file

With the Python API, pass `git_contract={"path": "src/version.py", "contains": "VERSION", "only": True}` to `birds.standalone.session` alongside a task that explicitly requests a commit. Supply this information only when it is a real requirement. The path is relative to the repository. The optional `contains` field checks a literal UTF-8 byte sequence in the final regular file up to 1 MiB. It cannot verify the rendered text of Office files. The optional `only` flag requires all other paths to be unchanged in the final diff. A host-supplied check does not authorize an action. No staging, branch creation, commit or push is performed by the check.

In a local replay with an explicit target, all 17 scripted outcomes matched the oracle. The standard test still expects two mismatches when this information is absent. Automatically guessing the target falsely rejected five of six selected valid requests involving directories, packages or compressed documents. That rule was removed.

# Does reviewing a diff cost Bird another turn?

After an edit and a successful root pytest run, Bird sometimes asked for another check just because the next action was a read. The fix keeps the test result through a short sequence of reads on that revision. A new edit, a missing summary, a skipped test or a filtered invocation cannot earn this exemption. The guard affects one reminder only. It grants no permissions and cannot close a failed check.

| Scripted CLI sessions | [Before](before.json) | [After](after.json) |
|---|---:|---:|
| Unnecessary reminders in the four clean cases | 4 | 0 |
| Model turns in those four cases | 22 | 18 |
| Model turns in all 22 cases | 118 | 114 |
| Tool calls | 77 | 77 |
| Shell commands, including five automatic reruns | 51 | 51 |

All 18 counterexamples kept their prior behavior. The [39 guard tests](../../../tests/test_inspection_chain.py) include a revision mismatch, an interrupted command and two output formats. The separate web comparison passed 12/18 before the change and 18/18 after it with a real project store, fixed Runner responses and scripted model replies.

## Reproduce the CLI comparison

Use a fresh Linux environment with Git and the test dependencies installed in an active virtual environment. Run this from the checkout containing the change. It creates temporary repositories and runs local pytest commands. Model responses are fixed. No provider, API key or internet connection is needed. The comparison ignores elapsed time. It measures the loop's decisions, without estimating a change in Qwen's task score.

```bash
set -eu
suite="$PWD/bench/campaign/git-review"
scratch=$(mktemp -d)
mkdir "$scratch/before" "$scratch/after" "$scratch/home"
git archive c801abcd5f756702fcfc1cd450194ae34cad1072 birds | tar -xf - -C "$scratch/before"
git archive HEAD birds | tar -xf - -C "$scratch/after"
for variant in before after; do
  env -i HOME="$scratch/home" PATH="$PATH" LC_ALL=C.UTF-8 GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 \
    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH="$scratch/$variant" \
    python -PB "$suite/inspect_cli.py" > "$scratch/$variant.json"
done
python -B "$suite/compare.py" "$scratch/before.json" "$scratch/after.json"
```
